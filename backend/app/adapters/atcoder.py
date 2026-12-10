"""AtCoder public adapter (isolated).

Uses:
  - Official public profile page (`https://atcoder.jp/users/{username}`) for bio/affiliation verification
  - Official contest history JSON (`https://atcoder.jp/users/{username}/history/json`)
  - Community AtCoder Problems API (`https://kenkoooo.com/atcoder/atcoder-api/v3/user/submissions`)
    for accepted submissions, problem difficulties, and daily activity heatmap.

Difficulty normalization:
  AtCoder problem difficulties (from Kenkoooo problem-models) use the same Elo scale:
    - < 1200      -> easy
    - 1200..1799  -> medium
    - >= 1800     -> hard
  If numeric difficulty is unavailable for a problem, falls back to task index:
    - A, B        -> easy
    - C, D        -> medium
    - E+          -> hard
"""

from __future__ import annotations

import asyncio
from collections import defaultdict
from datetime import UTC, date, datetime
import html
import logging
import re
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

ATCODER_BASE = "https://atcoder.jp"
KENKOOOO_SUBMISSIONS_URL = "https://kenkoooo.com/atcoder/atcoder-api/v3/user/submissions"
KENKOOOO_MODELS_URL = "https://kenkoooo.com/atcoder/resources/problem-models.json"

# Lightweight process cache for problem difficulty models (refreshed once per 12h)
_problem_models_cache: dict[str, int] = {}
_problem_models_loaded_at: float = 0.0


def normalize_atcoder_difficulty(
    problem_rating: int | None,
    problem_id: str = "",
) -> DifficultyLiteral:
    """Normalize AtCoder problem difficulty into Easy / Medium / Hard."""
    if problem_rating is not None:
        if problem_rating < 1200:
            return "easy"
        if problem_rating < 1800:
            return "medium"
        return "hard"

    suffix = problem_id.rsplit("_", 1)[-1].lower() if "_" in problem_id else ""
    if suffix in ("a", "b", "1", "2"):
        return "easy"
    if suffix in ("c", "d", "3", "4"):
        return "medium"
    if suffix in ("e", "f", "g", "h", "5", "6", "7", "8"):
        return "hard"
    return "unknown"


class AtCoderAdapter(PlatformAdapter):
    """Adapter for AtCoder public profile, contest history, and Kenkoooo submissions API."""

    platform = "atcoder"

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
        return (
            httpx.AsyncClient(
                headers={
                    "User-Agent": "CodeTrack/1.0 (+https://codetrack.local)",
                    "Accept-Encoding": "gzip, deflate",
                },
                follow_redirects=True,
            ),
            True,
        )

    async def _get_with_retry(self, client: httpx.AsyncClient, url: str, params: dict[str, Any] | None = None) -> httpx.Response:
        last_exc: Exception | None = None
        for attempt in range(self._max_retries):
            try:
                resp = await client.get(url, params=params, timeout=15.0)
            except httpx.HTTPError as exc:
                last_exc = exc
                await asyncio.sleep(0.6 * (2**attempt))
                continue

            if resp.status_code == 404:
                return resp
            if resp.status_code in (429, 503):
                if attempt == self._max_retries - 1:
                    raise RateLimitError(f"AtCoder rate limit (HTTP {resp.status_code})")
                await asyncio.sleep(1.2 * (2**attempt))
                continue
            if resp.status_code >= 500:
                last_exc = UpstreamUnavailableError(f"AtCoder HTTP {resp.status_code}")
                await asyncio.sleep(0.6 * (2**attempt))
                continue
            return resp

        raise UpstreamUnavailableError(f"AtCoder request failed: {last_exc}")

    async def _get_problem_models(self, client: httpx.AsyncClient) -> dict[str, int]:
        global _problem_models_cache, _problem_models_loaded_at
        now_ts = datetime.now(tz=UTC).timestamp()
        if _problem_models_cache and (now_ts - _problem_models_loaded_at) < 43200:
            return _problem_models_cache
        try:
            resp = await self._get_with_retry(client, KENKOOOO_MODELS_URL)
            if resp.status_code == 200:
                raw = resp.json()
                parsed: dict[str, int] = {}
                if isinstance(raw, dict):
                    for pid, meta in raw.items():
                        if isinstance(meta, dict) and meta.get("difficulty") is not None:
                            parsed[str(pid)] = int(meta["difficulty"])
                _problem_models_cache = parsed
                _problem_models_loaded_at = now_ts
        except Exception:  # noqa: BLE001
            logger.debug("Could not fetch AtCoder problem models; using fallback index buckets")
        return _problem_models_cache

    async def verify_ownership(self, username: str, verification_code: str) -> bool:
        """Check whether verification_code appears in the user's public AtCoder profile page."""
        handle = username.strip()
        if not handle or not verification_code:
            return False

        client, should_close = await self._with_client()
        try:
            resp = await self._get_with_retry(client, f"{ATCODER_BASE}/users/{handle}")
        finally:
            if should_close:
                await client.aclose()

        if resp.status_code == 404:
            raise ProfileNotFoundError(f"AtCoder user '{handle}' not found")
        if resp.status_code != 200:
            raise UpstreamUnavailableError(f"AtCoder profile returned HTTP {resp.status_code}")

        plain_text = html.unescape(re.sub(r"<[^>]+>", " ", resp.text))
        return verification_code in plain_text

    async def fetch_profile(self, username: str) -> ProfileSnapshotData:
        """Fetch AtCoder profile, contest rating history, and submissions."""
        handle = username.strip()
        if not handle:
            raise ProfileNotFoundError("AtCoder username cannot be empty")

        client, should_close = await self._with_client()
        try:
            profile_resp = await self._get_with_retry(client, f"{ATCODER_BASE}/users/{handle}")
            if profile_resp.status_code == 404:
                raise ProfileNotFoundError(f"AtCoder user '{handle}' not found")
            if profile_resp.status_code != 200:
                raise UpstreamUnavailableError(
                    f"AtCoder profile returned HTTP {profile_resp.status_code}"
                )

            history_resp = await self._get_with_retry(
                client, f"{ATCODER_BASE}/users/{handle}/history/json"
            )
            raw_history = history_resp.json() if history_resp.status_code == 200 else []

            await asyncio.sleep(1.0)
            subs_resp = await self._get_with_retry(
                client,
                KENKOOOO_SUBMISSIONS_URL,
                params={"user": handle, "from_second": 0},
            )
            raw_subs = subs_resp.json() if subs_resp.status_code == 200 else []
            models = await self._get_problem_models(client)
        finally:
            if should_close:
                await client.aclose()

        # 1. Contest rating history
        contests: list[NormalizedContest] = []
        current_rating: int | None = None
        max_rating: int | None = None
        for entry in raw_history or []:
            if not entry.get("IsRated"):
                continue
            new_r = entry.get("NewRating")
            old_r = entry.get("OldRating")
            if new_r is not None:
                current_rating = int(new_r)
                if max_rating is None or current_rating > max_rating:
                    max_rating = current_rating
            end_str = str(entry.get("EndTime") or "")
            try:
                dt = datetime.fromisoformat(end_str)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=UTC)
            except ValueError:
                dt = datetime.now(tz=UTC)

            screen_name = str(entry.get("ContestScreenName") or entry.get("ContestName") or "")
            contests.append(
                NormalizedContest(
                    external_contest_id=f"ac:{screen_name}",
                    contest_name=str(entry.get("ContestName") or screen_name or "AtCoder Contest"),
                    rank=int(entry["Place"]) if entry.get("Place") else None,
                    rating_before=int(old_r) if old_r is not None else None,
                    rating_after=int(new_r) if new_r is not None else None,
                    rating_change=(int(new_r) - int(old_r))
                    if (new_r is not None and old_r is not None)
                    else 0,
                    date=dt,
                )
            )

        # 2. Submissions & daily activity
        solved_map: dict[str, NormalizedSubmission] = {}
        daily_subs: dict[date, int] = defaultdict(int)
        daily_solved_sets: dict[date, set[str]] = defaultdict(set)

        for sub in raw_subs or []:
            epoch = sub.get("epoch_second")
            if epoch is None:
                continue
            dt = datetime.fromtimestamp(int(epoch), tz=UTC)
            sub_day = dt.date()
            daily_subs[sub_day] += 1

            if sub.get("result") != "AC":
                continue

            raw_pid = str(sub.get("problem_id") or "")
            contest_id = str(sub.get("contest_id") or "")
            if not raw_pid:
                continue
            canonical_id = f"ac:{raw_pid}"
            daily_solved_sets[sub_day].add(canonical_id)

            rating_val = models.get(raw_pid)
            difficulty = normalize_atcoder_difficulty(rating_val, raw_pid)
            problem_url = (
                f"https://atcoder.jp/contests/{contest_id}/tasks/{raw_pid}"
                if contest_id
                else None
            )

            existing = solved_map.get(canonical_id)
            if existing is None or dt < existing.solved_at:
                solved_map[canonical_id] = NormalizedSubmission(
                    problem_id=canonical_id,
                    problem_title=raw_pid,
                    problem_url=problem_url,
                    difficulty=difficulty,
                    platform_rating=rating_val,
                    tags=[],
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

        return ProfileSnapshotData(
            platform=self.platform,
            username=handle,
            solved_count=len(solved_map),
            difficulty_breakdown=breakdown,
            rating=current_rating,
            max_rating=max_rating,
            contest_history=contests,
            submissions=sorted(solved_map.values(), key=lambda s: s.solved_at, reverse=True),
            daily_activity=daily_activity,
            bio_text=None,
            raw_payload={
                "rated_contests": len(contests),
                "total_submissions": len(raw_subs or []),
            },
            fetched_at=datetime.now(tz=UTC),
        )
