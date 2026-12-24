"""LeetCode public GraphQL adapter (isolated).

LeetCode does not offer a versioned public REST API; all GraphQL queries and
response parsing live strictly inside this module so upstream schema changes
cannot leak into the rest of the application.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
import json
import logging
import re
from typing import Any

import httpx

from app.adapters.base import (
    DailyActivityPoint,
    DifficultyBreakdown,
    NormalizedContest,
    NormalizedSubmission,
    PlatformAdapter,
    ProfileNotFoundError,
    ProfileSnapshotData,
    RateLimitError,
    UpstreamUnavailableError,
)

logger = logging.getLogger(__name__)

LEETCODE_GRAPHQL_URL = "https://leetcode.com/graphql"

PROFILE_AND_CONTEST_QUERY = """
query getUserProfileAndContests($username: String!) {
  matchedUser(username: $username) {
    username
    profile {
      realName
      aboutMe
    }
    submitStatsGlobal {
      acSubmissionNum {
        difficulty
        count
      }
    }
    userCalendar {
      submissionCalendar
    }
  }
  userContestRanking(username: $username) {
    rating
    attendedContestsCount
  }
  userContestRankingHistory(username: $username) {
    attended
    rating
    ranking
    contest {
      title
      startTime
    }
  }
  recentAcSubmissionList(username: $username, limit: 20) {
    id
    title
    titleSlug
    timestamp
  }
}
"""


class LeetCodeAdapter(PlatformAdapter):
    """Isolated adapter for LeetCode's public GraphQL endpoint."""

    platform = "leetcode"

    def __init__(
        self,
        client: httpx.AsyncClient | None = None,
        max_retries: int = 3,
    ) -> None:
        self._external_client = client
        self._max_retries = max_retries

    async def _with_client(self) -> tuple[httpx.AsyncClient, bool]:
        if self._external_client is not None:
            return self._external_client, False
        headers = {
            "Content-Type": "application/json",
            "Referer": "https://leetcode.com",
            "Origin": "https://leetcode.com",
            "User-Agent": "CodeTrack/1.0 (+https://codetrack.local)",
        }
        return httpx.AsyncClient(headers=headers), True

    async def _post_graphql(
        self,
        client: httpx.AsyncClient,
        query: str,
        variables: dict[str, Any],
    ) -> dict[str, Any]:
        """Execute a GraphQL POST with retries and exponential backoff."""
        last_exc: Exception | None = None
        for attempt in range(self._max_retries):
            try:
                response = await client.post(
                    LEETCODE_GRAPHQL_URL,
                    json={"query": query, "variables": variables},
                    timeout=15.0,
                )
            except httpx.HTTPError as exc:
                last_exc = exc
                await asyncio.sleep(0.6 * (2**attempt))
                continue

            if response.status_code in (429, 403):
                retry_after = response.headers.get("Retry-After")
                delay = float(retry_after) if retry_after and retry_after.isdigit() else 1.5 * (2**attempt)
                if attempt == self._max_retries - 1:
                    raise RateLimitError(
                        f"LeetCode rate-limited or blocked request (HTTP {response.status_code})",
                        retry_after=delay,
                    )
                await asyncio.sleep(delay)
                continue

            if response.status_code >= 500:
                last_exc = UpstreamUnavailableError(f"LeetCode HTTP {response.status_code}")
                await asyncio.sleep(0.6 * (2**attempt))
                continue

            if response.status_code != 200:
                raise UpstreamUnavailableError(f"LeetCode returned unexpected HTTP {response.status_code}")

            try:
                payload = response.json()
            except ValueError as exc:
                raise UpstreamUnavailableError("Invalid JSON from LeetCode GraphQL") from exc

            data = payload.get("data")
            if not isinstance(data, dict):
                errors = payload.get("errors") or []
                raise UpstreamUnavailableError(f"Malformed LeetCode GraphQL payload: {errors}")

            return data

        raise UpstreamUnavailableError(f"LeetCode GraphQL failed after retries: {last_exc}")

    async def verify_ownership(self, username: str, verification_code: str) -> bool:
        """Check whether verification_code appears in LeetCode realName or aboutMe."""
        handle = username.strip()
        if not handle or not verification_code:
            return False

        client, should_close = await self._with_client()
        try:
            data = await self._post_graphql(
                client,
                PROFILE_AND_CONTEST_QUERY,
                {"username": handle},
            )
        finally:
            if should_close:
                await client.aclose()

        matched = data.get("matchedUser")
        if matched is None:
            raise ProfileNotFoundError(f"LeetCode user '{handle}' not found")

        profile = matched.get("profile") or {}
        searchable = f"{profile.get('realName') or ''} {profile.get('aboutMe') or ''}"
        return verification_code in searchable

    async def _fetch_question_metadata(
        self,
        client: httpx.AsyncClient,
        slugs: list[str],
    ) -> dict[str, tuple[str, list[str]]]:
        """Fetch difficulty and topic tags for up to 20 recent slugs in one aliased query."""
        valid_slugs = [s for s in dict.fromkeys(slugs) if re.fullmatch(r"[a-z0-9-]+", s)][:20]
        if not valid_slugs:
            return {}

        aliases = " ".join(
            f'q{idx}: question(titleSlug: "{slug}") {{ difficulty topicTags {{ name }} }}'
            for idx, slug in enumerate(valid_slugs)
        )
        query = f"query {{ {aliases} }}"
        try:
            response = await client.post(
                LEETCODE_GRAPHQL_URL,
                json={"query": query, "variables": {}},
                headers={
                    "Content-Type": "application/json",
                    "Referer": "https://leetcode.com",
                    "User-Agent": "CodeTrack/1.0 (+https://codetrack.local)",
                },
                timeout=6.0,
            )
            if response.status_code != 200:
                return {}
            data = (response.json() or {}).get("data") or {}
        except Exception:  # noqa: BLE001
            return {}

        meta: dict[str, tuple[str, list[str]]] = {}
        for idx, slug in enumerate(valid_slugs):
            node = data.get(f"q{idx}")
            if not isinstance(node, dict):
                continue
            raw_diff = str(node.get("difficulty") or "").strip().lower()
            diff = raw_diff if raw_diff in ("easy", "medium", "hard") else "unknown"
            tags = [
                str(t.get("name")).strip()
                for t in (node.get("topicTags") or [])
                if isinstance(t, dict) and t.get("name")
            ]
            meta[slug] = (diff, tags)
        return meta

    async def fetch_profile(self, username: str) -> ProfileSnapshotData:
        """Fetch LeetCode solved counts, contest history, and 12-month submission calendar."""
        handle = username.strip()
        if not handle:
            raise ProfileNotFoundError("LeetCode username cannot be empty")

        client, should_close = await self._with_client()
        try:
            data = await self._post_graphql(
                client,
                PROFILE_AND_CONTEST_QUERY,
                {"username": handle},
            )
            recent_raw = data.get("recentAcSubmissionList") or []
            recent_slugs = [
                str(sub.get("titleSlug") or sub.get("id") or "")
                for sub in recent_raw
                if sub.get("titleSlug") or sub.get("id")
            ]
            question_meta = await self._fetch_question_metadata(client, recent_slugs)
        finally:
            if should_close:
                await client.aclose()

        matched = data.get("matchedUser")
        if matched is None:
            raise ProfileNotFoundError(f"LeetCode user '{handle}' not found")

        # 1. Difficulty breakdown
        ac_stats = ((matched.get("submitStatsGlobal") or {}).get("acSubmissionNum")) or []
        breakdown = DifficultyBreakdown()
        total_all: int | None = None
        for row in ac_stats:
            diff = str(row.get("difficulty") or "").lower()
            count = int(row.get("count") or 0)
            if diff == "easy":
                breakdown.easy = count
            elif diff == "medium":
                breakdown.medium = count
            elif diff == "hard":
                breakdown.hard = count
            elif diff == "all":
                total_all = count

        solved_count = total_all if total_all is not None else breakdown.total

        # 2. Contest rating & history
        contest_ranking = data.get("userContestRanking") or {}
        current_rating = (
            round(float(contest_ranking["rating"]))
            if contest_ranking.get("rating") is not None
            else None
        )

        contests: list[NormalizedContest] = []
        max_rating: int | None = current_rating
        prev_rating: int | None = 1500
        for item in data.get("userContestRankingHistory") or []:
            if not item.get("attended"):
                continue
            contest_meta = item.get("contest") or {}
            title = str(contest_meta.get("title") or "LeetCode Contest")
            start_ts = int(contest_meta.get("startTime") or 0)
            rating_after = round(float(item["rating"])) if item.get("rating") is not None else None
            rating_before = prev_rating
            change = (rating_after - rating_before) if (rating_after is not None and rating_before is not None) else 0
            if rating_after is not None:
                prev_rating = rating_after
                if max_rating is None or rating_after > max_rating:
                    max_rating = rating_after

            slug = title.lower().replace(" ", "-")
            contests.append(
                NormalizedContest(
                    external_contest_id=f"lc:{slug}:{start_ts}",
                    contest_name=title,
                    rank=int(item["ranking"]) if item.get("ranking") else None,
                    rating_before=rating_before,
                    rating_after=rating_after,
                    rating_change=change,
                    date=datetime.fromtimestamp(start_ts, tz=UTC),
                )
            )

        # 3. 12-month submission calendar (JSON map of unix day timestamp -> count)
        raw_calendar = ((matched.get("userCalendar") or {}).get("submissionCalendar")) or "{}"
        try:
            calendar_dict = json.loads(raw_calendar) if isinstance(raw_calendar, str) else raw_calendar
        except ValueError:
            calendar_dict = {}

        daily_activity: list[DailyActivityPoint] = []
        if isinstance(calendar_dict, dict):
            for ts_str, count in calendar_dict.items():
                try:
                    day = datetime.fromtimestamp(int(ts_str), tz=UTC).date()
                    daily_activity.append(
                        DailyActivityPoint(
                            activity_date=day,
                            submission_count=int(count),
                            solved_count=int(count),
                        )
                    )
                except (TypeError, ValueError):
                    continue
        daily_activity.sort(key=lambda d: d.activity_date)

        # 4. Recent accepted submissions (LeetCode public GraphQL returns last ~20)
        submissions: list[NormalizedSubmission] = []
        for sub in recent_raw:
            slug = str(sub.get("titleSlug") or sub.get("id") or "")
            if not slug:
                continue
            ts = int(sub.get("timestamp") or 0)
            diff, tags = question_meta.get(slug, ("unknown", []))
            submissions.append(
                NormalizedSubmission(
                    problem_id=f"lc:{slug}",
                    problem_title=str(sub.get("title") or slug),
                    problem_url=f"https://leetcode.com/problems/{slug}/",
                    difficulty=diff,
                    platform_rating=None,
                    tags=tags,
                    solved_at=datetime.fromtimestamp(ts, tz=UTC),
                )
            )

        profile = matched.get("profile") or {}
        bio_text = f"{profile.get('realName') or ''} {profile.get('aboutMe') or ''}".strip() or None

        return ProfileSnapshotData(
            platform=self.platform,
            username=str(matched.get("username") or handle),
            solved_count=solved_count,
            difficulty_breakdown=breakdown,
            rating=current_rating,
            max_rating=max_rating,
            contest_history=contests,
            submissions=submissions,
            daily_activity=daily_activity,
            bio_text=bio_text,
            raw_payload=data,
            fetched_at=datetime.now(tz=UTC),
        )
