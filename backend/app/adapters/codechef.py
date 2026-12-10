"""CodeChef public profile adapter (isolated).

Fetches public profile HTML from `https://www.codechef.com/users/{username}`
without authentication or private scraping, extracting:
  - Current & max rating
  - Total problems solved count
  - Embedded contest rating history (`all_rating`)
  - Daily submission heatmap counts when present (`userDailySubmissionsStats` / `heatMap`)
  - Public profile text (About / Name / Institution) for bio-code verification

If CodeChef returns an anti-bot or rate-limit challenge (403/429/503), this adapter
raises RateLimitError or UpstreamUnavailableError cleanly without bypassing gates.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
import html
import json
import logging
import re

import httpx

from app.adapters.base import (
    DailyActivityPoint,
    DifficultyBreakdown,
    NormalizedContest,
    PlatformAdapter,
    ProfileNotFoundError,
    ProfileSnapshotData,
    RateLimitError,
    UpstreamUnavailableError,
)

logger = logging.getLogger(__name__)

CODECHEF_BASE = "https://www.codechef.com"


class CodeChefAdapter(PlatformAdapter):
    """Isolated adapter for public CodeChef user profiles."""

    platform = "codechef"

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
                    "Accept": "text/html,application/xhtml+xml",
                },
                follow_redirects=True,
            ),
            True,
        )

    async def _fetch_profile_html(self, handle: str) -> str:
        client, should_close = await self._with_client()
        url = f"{CODECHEF_BASE}/users/{handle}"
        last_exc: Exception | None = None

        try:
            for attempt in range(self._max_retries):
                try:
                    resp = await client.get(url, timeout=15.0)
                except httpx.HTTPError as exc:
                    last_exc = exc
                    await asyncio.sleep(0.8 * (2**attempt))
                    continue

                if resp.status_code == 404:
                    raise ProfileNotFoundError(f"CodeChef user '{handle}' not found")
                if resp.status_code in (403, 429, 503):
                    if attempt == self._max_retries - 1:
                        raise RateLimitError(
                            f"CodeChef rate-limited or gated request (HTTP {resp.status_code})"
                        )
                    await asyncio.sleep(1.5 * (2**attempt))
                    continue
                if resp.status_code >= 500:
                    last_exc = UpstreamUnavailableError(f"CodeChef HTTP {resp.status_code}")
                    await asyncio.sleep(0.8 * (2**attempt))
                    continue
                if resp.status_code != 200:
                    raise UpstreamUnavailableError(f"CodeChef returned HTTP {resp.status_code}")

                body = resp.text
                if "The username entered doesn't exist" in body or "Could not find user" in body:
                    raise ProfileNotFoundError(f"CodeChef user '{handle}' not found")
                return body
        finally:
            if should_close:
                await client.aclose()

        raise UpstreamUnavailableError(f"CodeChef request failed: {last_exc}")

    async def verify_ownership(self, username: str, verification_code: str) -> bool:
        """Check whether verification_code appears on the public CodeChef profile."""
        handle = username.strip()
        if not handle or not verification_code:
            return False

        body = await self._fetch_profile_html(handle)
        plain_text = html.unescape(re.sub(r"<[^>]+>", " ", body))
        return verification_code in plain_text

    async def fetch_profile(self, username: str) -> ProfileSnapshotData:
        """Parse public CodeChef profile stats, contest history, and activity heatmap."""
        handle = username.strip()
        if not handle:
            raise ProfileNotFoundError("CodeChef username cannot be empty")

        body = await self._fetch_profile_html(handle)

        # 1. Rating & Highest Rating
        rating_match = re.search(r'class="rating-number"[^>]*>\s*(\d+)', body)
        rating = int(rating_match.group(1)) if rating_match else None

        max_match = re.search(r"Highest Rating\s*(\d+)", body, re.IGNORECASE)
        max_rating = int(max_match.group(1)) if max_match else rating

        # 2. Total problems solved
        solved_match = re.search(r"Total Problems Solved:\s*(\d+)", body, re.IGNORECASE)
        if not solved_match:
            solved_match = re.search(r"Fully Solved\s*\((\d+)\)", body, re.IGNORECASE)
        solved_count = int(solved_match.group(1)) if solved_match else 0

        # 3. Contest rating history embedded as JS array `var all_rating = [...]`
        contests: list[NormalizedContest] = []
        rating_arr_match = re.search(r"var\s+all_rating\s*=\s*(\[[\s\S]*?\]);", body)
        if rating_arr_match:
            try:
                entries = json.loads(rating_arr_match.group(1))
                prev_rating: int | None = None
                for entry in entries:
                    new_r = int(entry["rating"]) if entry.get("rating") is not None else None
                    code = str(entry.get("code") or entry.get("name") or "contest")
                    name = str(entry.get("name") or code)
                    rank_val = int(entry["rank"]) if entry.get("rank") else None
                    end_date = str(entry.get("end_date") or "")
                    try:
                        dt = datetime.strptime(end_date[:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=UTC)
                    except ValueError:
                        dt = datetime.now(tz=UTC)

                    change = (new_r - prev_rating) if (new_r is not None and prev_rating is not None) else 0
                    contests.append(
                        NormalizedContest(
                            external_contest_id=f"cc:{code}",
                            contest_name=name,
                            rank=rank_val,
                            rating_before=prev_rating,
                            rating_after=new_r,
                            rating_change=change,
                            date=dt,
                        )
                    )
                    if new_r is not None:
                        prev_rating = new_r
            except (ValueError, TypeError, KeyError):
                logger.debug("Could not parse CodeChef all_rating array for %s", handle)

        # 4. Daily activity heatmap if present in embedded JS
        daily_activity: list[DailyActivityPoint] = []
        heatmap_match = re.search(
            r"userDailySubmissionsStats\s*=\s*(\[[\s\S]*?\]);",
            body,
        )
        if heatmap_match:
            try:
                raw_days = json.loads(heatmap_match.group(1))
                for row in raw_days:
                    day_str = str(row.get("date") or "")
                    val = int(row.get("value") or 0)
                    if day_str and val >= 0:
                        day = datetime.strptime(day_str[:10], "%Y-%m-%d").date()
                        daily_activity.append(
                            DailyActivityPoint(
                                activity_date=day,
                                submission_count=val,
                                solved_count=val,
                            )
                        )
            except (ValueError, TypeError):
                logger.debug("Could not parse CodeChef heatmap for %s", handle)

        # CodeChef's public page reports total solved count without per-difficulty split
        breakdown = DifficultyBreakdown(unknown=solved_count)

        return ProfileSnapshotData(
            platform=self.platform,
            username=handle,
            solved_count=solved_count,
            difficulty_breakdown=breakdown,
            rating=rating,
            max_rating=max_rating,
            contest_history=contests,
            submissions=[],
            daily_activity=daily_activity,
            bio_text=None,
            raw_payload={
                "rating": rating,
                "max_rating": max_rating,
                "solved_count": solved_count,
                "contest_count": len(contests),
            },
            fetched_at=datetime.now(tz=UTC),
        )
