"""Unified upcoming contests calendar service.

Uses clist.by API v4 when credentials are configured, and falls back to
fetching public schedules directly from Codeforces, LeetCode, AtCoder, and CodeChef.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
import html
import logging
import re
from typing import Any

import httpx
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.tables import UpcomingContest

logger = logging.getLogger(__name__)

CLIST_API_URL = "https://clist.by/api/v4/contest/"
CF_CONTEST_LIST_URL = "https://codeforces.com/api/contest.list"
LC_GRAPHQL_URL = "https://leetcode.com/graphql"
CODECHEF_CONTESTS_URL = (
    "https://www.codechef.com/api/list/contests/all"
    "?sort_by=START&sorting_order=asc&offset=0&mode=all"
)
ATCODER_CONTESTS_URL = "https://atcoder.jp/contests/?lang=en"

RESOURCE_TO_PLATFORM = {
    "codeforces.com": "codeforces",
    "leetcode.com": "leetcode",
    "atcoder.jp": "atcoder",
    "codechef.com": "codechef",
}


async def _fetch_from_clist(username: str, api_key: str) -> list[dict[str, Any]]:
    now = datetime.now(tz=UTC)
    params = {
        "upcoming": "true",
        "resource__in": ",".join(RESOURCE_TO_PLATFORM.keys()),
        "start__gte": now.strftime("%Y-%m-%dT%H:%M:%S"),
        "order_by": "start",
        "limit": 40,
    }
    headers = {"Authorization": f"ApiKey {username}:{api_key}"}
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(CLIST_API_URL, params=params, headers=headers)
    if resp.status_code != 200:
        raise RuntimeError(f"clist.by returned HTTP {resp.status_code}")

    objects = resp.json().get("objects") or []
    items: list[dict[str, Any]] = []
    for obj in objects:
        resource = str(obj.get("host") or obj.get("resource") or "").lower()
        platform = RESOURCE_TO_PLATFORM.get(resource, resource.split(".")[0] or "other")
        start_dt = datetime.fromisoformat(str(obj["start"]).replace("Z", "+00:00"))
        if start_dt.tzinfo is None:
            start_dt = start_dt.replace(tzinfo=UTC)
        end_dt = datetime.fromisoformat(str(obj["end"]).replace("Z", "+00:00"))
        if end_dt.tzinfo is None:
            end_dt = end_dt.replace(tzinfo=UTC)
        dur = int(obj.get("duration") or max(60, int((end_dt - start_dt).total_seconds())))
        items.append(
            {
                "external_id": f"clist:{obj['id']}",
                "platform": platform,
                "name": str(obj.get("event") or "Contest"),
                "url": str(obj.get("href") or "https://clist.by"),
                "start_time": start_dt,
                "end_time": end_dt,
                "duration_seconds": dur,
            }
        )
    return items


async def _fetch_codeforces_contests(client: httpx.AsyncClient) -> list[dict[str, Any]]:
    resp = await client.get(CF_CONTEST_LIST_URL, params={"gym": "false"})
    if resp.status_code != 200:
        raise RuntimeError(f"Codeforces contest.list returned HTTP {resp.status_code}")
    payload = resp.json()
    if payload.get("status") != "OK":
        return []

    items: list[dict[str, Any]] = []
    for c in payload.get("result") or []:
        if c.get("phase") != "BEFORE":
            continue
        start_ts = int(c.get("startTimeSeconds") or 0)
        duration = max(60, int(c.get("durationSeconds") or 7200))
        if start_ts <= 0:
            continue
        start_dt = datetime.fromtimestamp(start_ts, tz=UTC)
        end_dt = start_dt + timedelta(seconds=duration)
        cid = int(c["id"])
        items.append(
            {
                "external_id": f"cf:{cid}",
                "platform": "codeforces",
                "name": str(c.get("name") or f"Codeforces Round {cid}"),
                "url": f"https://codeforces.com/contests/{cid}",
                "start_time": start_dt,
                "end_time": end_dt,
                "duration_seconds": duration,
            }
        )
    items.sort(key=lambda i: i["start_time"])
    return items[:15]


async def _fetch_leetcode_contests(client: httpx.AsyncClient) -> list[dict[str, Any]]:
    query = "query { topTwoContests { title titleSlug startTime duration } }"
    resp = await client.post(
        LC_GRAPHQL_URL,
        json={"query": query},
        headers={
            "Content-Type": "application/json",
            "Referer": "https://leetcode.com",
            "User-Agent": "CodeTrack/1.0",
        },
    )
    if resp.status_code != 200:
        raise RuntimeError(f"LeetCode GraphQL returned HTTP {resp.status_code}")

    contests = ((resp.json().get("data") or {}).get("topTwoContests")) or []
    items: list[dict[str, Any]] = []
    for c in contests:
        slug = str(c.get("titleSlug") or "")
        start_ts = int(c.get("startTime") or 0)
        duration = max(60, int(c.get("duration") or 5400))
        if not slug or start_ts <= 0:
            continue
        start_dt = datetime.fromtimestamp(start_ts, tz=UTC)
        end_dt = start_dt + timedelta(seconds=duration)
        items.append(
            {
                "external_id": f"lc:{slug}",
                "platform": "leetcode",
                "name": str(c.get("title") or slug),
                "url": f"https://leetcode.com/contest/{slug}/",
                "start_time": start_dt,
                "end_time": end_dt,
                "duration_seconds": duration,
            }
        )
    return items


async def _fetch_codechef_contests(client: httpx.AsyncClient) -> list[dict[str, Any]]:
    resp = await client.get(
        CODECHEF_CONTESTS_URL,
        headers={"User-Agent": "CodeTrack/1.0"},
    )
    if resp.status_code != 200:
        raise RuntimeError(f"CodeChef contests returned HTTP {resp.status_code}")

    data = resp.json()
    raw_list = (data.get("future_contests") or []) + (data.get("present_contests") or [])
    items: list[dict[str, Any]] = []
    for c in raw_list[:15]:
        code = str(c.get("contest_code") or "")
        if not code:
            continue
        start_iso = str(c.get("contest_start_date_iso") or "")
        end_iso = str(c.get("contest_end_date_iso") or "")
        try:
            start_dt = datetime.fromisoformat(start_iso).astimezone(UTC)
            end_dt = datetime.fromisoformat(end_iso).astimezone(UTC)
        except ValueError:
            continue
        duration = max(60, int((end_dt - start_dt).total_seconds()))
        items.append(
            {
                "external_id": f"cc:{code}",
                "platform": "codechef",
                "name": str(c.get("contest_name") or code),
                "url": f"https://www.codechef.com/{code}",
                "start_time": start_dt,
                "end_time": end_dt,
                "duration_seconds": duration,
            }
        )
    return items


def parse_atcoder_upcoming_html(page_html: str) -> list[dict[str, Any]]:
    """Parse upcoming contests table from AtCoder's /contests/?lang=en HTML."""
    section_match = re.search(
        r'<div id="contest-table-upcoming">([\s\S]*?)</div>\s*</div>\s*</div>',
        page_html,
    )
    if not section_match:
        return []
    section = section_match.group(1)
    row_pattern = re.compile(
        r"<tr[^>]*>[\s\S]*?"
        r"<time[^>]*>([^<]+)</time>[\s\S]*?"
        r'<a href="(/contests/[^"]+)">([^<]+)</a>[\s\S]*?'
        r"<td[^>]*>\s*(\d{1,3}:\d{2})\s*</td>[\s\S]*?</tr>",
        re.IGNORECASE,
    )

    items: list[dict[str, Any]] = []
    for match in row_pattern.finditer(section):
        time_str, rel_url, raw_name, dur_str = match.groups()
        try:
            # Example: "2026-12-12 21:00:00+0900"
            start_dt = datetime.strptime(time_str.strip(), "%Y-%m-%d %H:%M:%S%z").astimezone(UTC)
        except ValueError:
            continue
        hrs_str, mins_str = dur_str.split(":", 1)
        duration = max(60, (int(hrs_str) * 3600) + (int(mins_str) * 60))
        end_dt = start_dt + timedelta(seconds=duration)
        slug = rel_url.rstrip("/").rsplit("/", 1)[-1]
        items.append(
            {
                "external_id": f"ac:{slug}",
                "platform": "atcoder",
                "name": html.unescape(raw_name.strip()),
                "url": f"https://atcoder.jp{rel_url}",
                "start_time": start_dt,
                "end_time": end_dt,
                "duration_seconds": duration,
            }
        )
    return items[:15]


async def _fetch_atcoder_contests(client: httpx.AsyncClient) -> list[dict[str, Any]]:
    resp = await client.get(
        ATCODER_CONTESTS_URL,
        headers={"User-Agent": "CodeTrack/1.0"},
        follow_redirects=True,
    )
    if resp.status_code != 200:
        raise RuntimeError(f"AtCoder contests returned HTTP {resp.status_code}")
    return parse_atcoder_upcoming_html(resp.text)


async def _fetch_all_public_contests() -> list[dict[str, Any]]:
    async with httpx.AsyncClient(timeout=15.0) as client:
        results = await asyncio.gather(
            _fetch_codeforces_contests(client),
            _fetch_leetcode_contests(client),
            _fetch_atcoder_contests(client),
            _fetch_codechef_contests(client),
            return_exceptions=True,
        )

    combined: list[dict[str, Any]] = []
    platform_names = ("codeforces", "leetcode", "atcoder", "codechef")
    for pname, res in zip(platform_names, results, strict=True):
        if isinstance(res, Exception):
            logger.warning("Failed fetching %s upcoming contests: %s", pname, res)
        else:
            combined.extend(res)
    return combined


async def refresh_upcoming_contests(db: AsyncSession) -> int:
    """Refresh cached upcoming contests from clist.by (if configured) or public platform endpoints."""
    settings = get_settings()
    try:
        if settings.CLIST_API_USERNAME and settings.CLIST_API_KEY:
            rows = await _fetch_from_clist(settings.CLIST_API_USERNAME, settings.CLIST_API_KEY)
        else:
            rows = await _fetch_all_public_contests()
    except Exception as exc:  # noqa: BLE001
        logger.warning("Could not refresh upcoming contests: %s", exc)
        return 0

    if not rows:
        return 0

    now = datetime.now(tz=UTC)
    existing_map = {
        c.external_id: c
        for c in (await db.execute(select(UpcomingContest))).scalars()
    }
    for row in rows:
        item = existing_map.get(row["external_id"])
        if item is None:
            item = UpcomingContest(external_id=row["external_id"])
            db.add(item)
        item.platform = row["platform"]
        item.name = row["name"]
        item.url = row["url"]
        item.start_time = row["start_time"]
        item.end_time = row["end_time"]
        item.duration_seconds = row["duration_seconds"]
        item.fetched_at = now

    # Prune contests that finished > 6h ago
    await db.execute(
        delete(UpcomingContest).where(UpcomingContest.end_time < (now - timedelta(hours=6)))
    )
    await db.commit()
    return len(rows)


async def list_upcoming_contests(
    db: AsyncSession,
    platform: str | None = None,
) -> list[UpcomingContest]:
    now = datetime.now(tz=UTC)
    stmt = (
        select(UpcomingContest)
        .where(UpcomingContest.end_time >= now)
        .order_by(UpcomingContest.start_time.asc())
    )
    if platform:
        stmt = stmt.where(UpcomingContest.platform == platform.lower())
    return list((await db.execute(stmt)).scalars())
