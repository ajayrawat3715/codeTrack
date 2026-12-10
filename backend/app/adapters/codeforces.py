"""Codeforces official public API adapter.

Uses:
  - user.info   (profile metadata, rating, maxRating, name/org for bio verification)
  - user.rating (full rated contest history)
  - user.status (submissions for solved counts, difficulty buckets, tags, heatmap)

Difficulty normalization:
  Codeforces assigns numeric problem ratings (typically 800..3500).
  CodeTrack maps them as:
    - < 1200      -> easy
    - 1200..1799  -> medium
    - >= 1800     -> hard
    - unrated     -> unknown
"""

from __future__ import annotations

import asyncio
from collections import defaultdict
from datetime import UTC, date, datetime
import logging
from typing import Any

import httpx

from app.adapters.base import (
    DailyActivityPoint,
    DifficultyBreakdown,
    DifficultyLiteral,
    NormalizedContest,
    NormalizedSubmission,
    PlatformAdapter,
    ProfileNotFoundError,
    ProfileSnapshotData,
    RateLimitError,
    UpstreamUnavailableError,
)

logger = logging.getLogger(__name__)

CODEFORCES_API_BASE = "https://codeforces.com/api"


def normalize_cf_difficulty(problem_rating: int | None) -> DifficultyLiteral:
    """Map Codeforces numeric problem rating into Easy / Medium / Hard buckets."""
    if problem_rating is None:
        return "unknown"
    if problem_rating < 1200:
        return "easy"
    if problem_rating < 1800:
        return "medium"
    return "hard"


class CodeforcesAdapter(PlatformAdapter):
    """Adapter for the official Codeforces REST API."""

    platform = "codeforces"

    def __init__(
        self,
        client: httpx.AsyncClient | None = None,
        min_request_interval: float = 0.45,
        max_retries: int = 3,
    ) -> None:
        self._external_client = client
        self._min_request_interval = min_request_interval
        self._max_retries = max_retries

    async def _get_json(
        self,
        client: httpx.AsyncClient,
        endpoint: str,
        params: dict[str, Any],
    ) -> Any:
        """Execute a Codeforces API GET with retries and exponential backoff."""
        url = f"{CODEFORCES_API_BASE}/{endpoint}"
        last_exc: Exception | None = None

        for attempt in range(self._max_retries):
            try:
                response = await client.get(url, params=params, timeout=15.0)
            except httpx.HTTPError as exc:
                last_exc = exc
                await asyncio.sleep(0.5 * (2**attempt))
                continue

            if response.status_code == 429 or response.status_code == 503:
                retry_after = response.headers.get("Retry-After")
                delay = float(retry_after) if retry_after and retry_after.isdigit() else 1.0 * (2**attempt)
                if attempt == self._max_retries - 1:
                    raise RateLimitError("Codeforces API rate limit exceeded", retry_after=delay)
                await asyncio.sleep(delay)
                continue

            if response.status_code >= 500:
                last_exc = UpstreamUnavailableError(f"Codeforces returned HTTP {response.status_code}")
                await asyncio.sleep(0.5 * (2**attempt))
                continue

            try:
                payload = response.json()
            except ValueError as exc:
                raise UpstreamUnavailableError("Invalid JSON from Codeforces API") from exc

            status = payload.get("status")
            if status == "OK":
                return payload.get("result")

            comment = str(payload.get("comment") or "Unknown Codeforces API error")
            lowered = comment.lower()
            if "not found" in lowered or "handles: user with handle" in lowered:
                raise ProfileNotFoundError(f"Codeforces user '{params.get('handle') or params.get('handles')}' not found")
            if "call limit exceeded" in lowered:
                if attempt == self._max_retries - 1:
                    raise RateLimitError(comment)
                await asyncio.sleep(1.5 * (2**attempt))
                continue

            raise UpstreamUnavailableError(f"Codeforces API error: {comment}")

        raise UpstreamUnavailableError(f"Codeforces API failed after retries: {last_exc}")

    async def _with_client(self) -> tuple[httpx.AsyncClient, bool]:
        if self._external_client is not None:
            return self._external_client, False
        return httpx.AsyncClient(headers={"User-Agent": "CodeTrack/1.0"}), True

    async def verify_ownership(self, username: str, verification_code: str) -> bool:
        """Check whether verification_code appears in Codeforces firstName, lastName, or organization."""
        handle = username.strip()
        if not handle or not verification_code:
            return False

        client, should_close = await self._with_client()
        try:
            users = await self._get_json(client, "user.info", {"handles": handle})
        finally:
            if should_close:
                await client.aclose()

        if not users:
            raise ProfileNotFoundError(f"Codeforces user '{handle}' not found")

        user = users[0]
        searchable = " ".join(
            str(user.get(field) or "")
            for field in ("firstName", "lastName", "organization", "city")
        )
        return verification_code in searchable

    async def fetch_profile(self, username: str) -> ProfileSnapshotData:
        """Fetch user.info, user.rating, and user.status and normalize into ProfileSnapshotData."""
        handle = username.strip()
        if not handle:
            raise ProfileNotFoundError("Codeforces handle cannot be empty")

        client, should_close = await self._with_client()
        try:
            users = await self._get_json(client, "user.info", {"handles": handle})
            if not users:
                raise ProfileNotFoundError(f"Codeforces user '{handle}' not found")
            user_info = users[0]

            await asyncio.sleep(self._min_request_interval)
            raw_ratings = await self._get_json(client, "user.rating", {"handle": handle})

            await asyncio.sleep(self._min_request_interval)
            raw_submissions = await self._get_json(
                client,
                "user.status",
                {"handle": handle, "from": 1, "count": 10000},
            )
        finally:
            if should_close:
                await client.aclose()

        # Normalize contest history
        contests: list[NormalizedContest] = []
        for entry in raw_ratings or []:
            old_r = entry.get("oldRating")
            new_r = entry.get("newRating")
            ts = entry.get("ratingUpdateTimeSeconds", 0)
            contests.append(
                NormalizedContest(
                    external_contest_id=str(entry.get("contestId")),
                    contest_name=str(entry.get("contestName") or "Codeforces Contest"),
                    rank=entry.get("rank"),
                    rating_before=old_r,
                    rating_after=new_r,
                    rating_change=(new_r - old_r) if (new_r is not None and old_r is not None) else 0,
                    date=datetime.fromtimestamp(ts, tz=UTC),
                )
            )

        # Deduplicate accepted problems and build daily activity heatmap
        solved_map: dict[str, NormalizedSubmission] = {}
        daily_subs: dict[date, int] = defaultdict(int)
        daily_solved_sets: dict[date, set[str]] = defaultdict(set)

        for sub in raw_submissions or []:
            ts = sub.get("creationTimeSeconds")
            if ts is None:
                continue
            dt = datetime.fromtimestamp(ts, tz=UTC)
            sub_day = dt.date()
            daily_subs[sub_day] += 1

            if sub.get("verdict") != "OK":
                continue

            problem = sub.get("problem") or {}
            contest_id = problem.get("contestId")
            index = problem.get("index") or ""
            name = str(problem.get("name") or "Unknown Problem")
            if contest_id is not None:
                problem_id = f"cf:{contest_id}{index}"
                problem_url = f"https://codeforces.com/problemset/problem/{contest_id}/{index}"
            else:
                problem_id = f"cf:custom:{name}"
                problem_url = None

            daily_solved_sets[sub_day].add(problem_id)

            rating_val = problem.get("rating")
            difficulty = normalize_cf_difficulty(rating_val)
            tags = [str(t) for t in (problem.get("tags") or [])]

            existing = solved_map.get(problem_id)
            if existing is None or dt < existing.solved_at:
                solved_map[problem_id] = NormalizedSubmission(
                    problem_id=problem_id,
                    problem_title=name,
                    problem_url=problem_url,
                    difficulty=difficulty,
                    platform_rating=rating_val,
                    tags=tags,
                    solved_at=dt,
                )

        breakdown = DifficultyBreakdown()
        for item in solved_map.values():
            if item.difficulty == "easy":
                breakdown.easy += 1
            elif item.difficulty == "medium":
                breakdown.medium += 1
            elif item.difficulty == "hard":
                breakdown.hard += 1
            else:
                breakdown.unknown += 1

        daily_activity = [
            DailyActivityPoint(
                activity_date=day,
                submission_count=count,
                solved_count=len(daily_solved_sets.get(day, set())),
            )
            for day, count in sorted(daily_subs.items())
        ]

        bio_text = " ".join(
            str(user_info.get(field) or "")
            for field in ("firstName", "lastName", "organization")
        ).strip() or None

        return ProfileSnapshotData(
            platform=self.platform,
            username=str(user_info.get("handle") or handle),
            solved_count=len(solved_map),
            difficulty_breakdown=breakdown,
            rating=user_info.get("rating"),
            max_rating=user_info.get("maxRating"),
            contest_history=contests,
            submissions=sorted(solved_map.values(), key=lambda s: s.solved_at, reverse=True),
            daily_activity=daily_activity,
            bio_text=bio_text,
            raw_payload={
                "user": user_info,
                "rating_count": len(contests),
                "total_submissions": len(raw_submissions or []),
            },
            fetched_at=datetime.now(tz=UTC),
        )
