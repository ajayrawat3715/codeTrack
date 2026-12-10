"""Service for importing, parsing, embedding, and tracking DSA sheet URLs."""

from __future__ import annotations

import csv
from datetime import UTC, datetime
import html
import io
import ipaddress
import logging
import re
import socket
from urllib.parse import urljoin, urlparse

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tables import DsaSheet, DsaSheetItem, PlatformAccount, Submission, User

logger = logging.getLogger(__name__)

PROBLEM_HOST_PATTERNS: dict[str, str] = {
    "leetcode.com": "leetcode",
    "codeforces.com": "codeforces",
    "atcoder.jp": "atcoder",
    "codechef.com": "codechef",
    "geeksforgeeks.org": "gfg",
    "cses.fi": "cses",
    "interviewbit.com": "interviewbit",
    "naukri.com": "codingninjas",
    "codingninjas.com": "codingninjas",
    "hackerrank.com": "hackerrank",
    "spoj.com": "spoj",
}


def validate_public_http_url(raw_url: str) -> str:
    """Validate URL scheme and block loopback/private SSRF targets."""
    cleaned = raw_url.strip()
    parsed = urlparse(cleaned)
    if parsed.scheme not in ("http", "https") or not parsed.netloc or not parsed.hostname:
        raise ValueError("Please enter a valid http:// or https:// URL.")

    hostname = parsed.hostname.lower()
    if hostname in ("localhost", "127.0.0.1", "::1", "0.0.0.0"):
        raise ValueError("Localhost and internal URLs are not allowed.")

    try:
        ip_obj = ipaddress.ip_address(hostname)
        if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_reserved:
            raise ValueError("Private network IP URLs are not allowed.")
    except ValueError as exc:
        if "not allowed" in str(exc):
            raise
        # Hostname rather than raw IP: verify DNS doesn't resolve to private/loopback
        try:
            infos = socket.getaddrinfo(hostname, None)
            for info in infos:
                addr = info[4][0]
                ip_res = ipaddress.ip_address(addr)
                if ip_res.is_private or ip_res.is_loopback or ip_res.is_link_local or ip_res.is_reserved:
                    raise ValueError("URL resolves to a private network address.")
        except socket.gaierror:
            pass

    return cleaned


def build_urls_for_sheet(source_url: str) -> tuple[str, str]:
    """Return (fetch_url, embed_url) normalized for Google Sheets and GitHub."""
    parsed = urlparse(source_url)
    host = (parsed.hostname or "").lower()

    # Google Sheets: /edit -> /preview for embed, /export?format=csv for parsing
    if "docs.google.com" in host and "/spreadsheets/d/" in parsed.path:
        match = re.search(r"/spreadsheets/d/([a-zA-Z0-9_-]+)", parsed.path)
        if match:
            sheet_id = match.group(1)
            gid_match = re.search(r"gid=(\d+)", source_url)
            gid_q = f"?gid={gid_match.group(1)}" if gid_match else ""
            fetch_url = (
                f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv"
                + (f"&gid={gid_match.group(1)}" if gid_match else "")
            )
            embed_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/preview{gid_q}"
            return fetch_url, embed_url

    # GitHub blob -> raw.githubusercontent.com for clean Markdown extraction
    if host == "github.com" and "/blob/" in parsed.path:
        raw_path = parsed.path.replace("/blob/", "/", 1)
        return f"https://raw.githubusercontent.com{raw_path}", source_url

    return source_url, source_url


def _detect_platform(url: str | None) -> str | None:
    if not url:
        return None
    host = (urlparse(url).hostname or "").lower()
    for domain, plat in PROBLEM_HOST_PATTERNS.items():
        if domain in host:
            return plat
    return None


def _guess_difficulty(text: str) -> str:
    lowered = text.lower()
    if "easy" in lowered:
        return "easy"
    if "medium" in lowered:
        return "medium"
    if "hard" in lowered:
        return "hard"
    return "unknown"


def parse_sheet_content(
    content: str,
    content_type: str,
    base_url: str,
) -> tuple[str | None, list[dict[str, str | None]]]:
    """Extract (detected_title, items[]) from CSV, Markdown, or HTML."""
    items: list[dict[str, str | None]] = []
    seen_keys: set[str] = set()
    detected_title: str | None = None

    def _add_item(
        title: str,
        url: str | None,
        topic: str = "General",
        difficulty: str = "unknown",
    ) -> None:
        clean_title = re.sub(r"\s+", " ", html.unescape(title)).strip(" |-\t\r\n")
        if not clean_title or len(clean_title) < 2 or len(clean_title) > 280:
            return
        key = f"{clean_title.lower()}|{url or ''}"
        if key in seen_keys:
            return
        seen_keys.add(key)
        items.append(
            {
                "title": clean_title,
                "problem_url": url,
                "topic": topic[:120] or "General",
                "difficulty": difficulty if difficulty in ("easy", "medium", "hard") else "unknown",
                "platform": _detect_platform(url),
            }
        )

    lowered_ct = content_type.lower()

    # 1. CSV (e.g., public Google Sheet export)
    if "csv" in lowered_ct:
        reader = csv.reader(io.StringIO(content))
        for row_idx, row in enumerate(reader):
            if row_idx == 0 and any("problem" in c.lower() or "title" in c.lower() for c in row):
                continue
            url_in_row = next((c.strip() for c in row if c.strip().startswith(("http://", "https://"))), None)
            text_cells = [c.strip() for c in row if c.strip() and not c.strip().startswith(("http://", "https://"))]
            if not text_cells and not url_in_row:
                continue
            title = max(text_cells, key=len) if text_cells else (url_in_row or "")
            topic = text_cells[0] if len(text_cells) >= 2 and text_cells[0] != title else "General"
            diff = _guess_difficulty(" ".join(text_cells))
            _add_item(title, url_in_row, topic=topic, difficulty=diff)
        return None, items[:300]

    # 2. Markdown (e.g., GitHub README / sheet .md)
    if "markdown" in lowered_ct or base_url.endswith(".md") or "raw.githubusercontent.com" in base_url:
        current_topic = "General"
        for line in content.splitlines():
            heading = re.match(r"^#{1,4}\s+(.+)$", line.strip())
            if heading:
                h_text = heading.group(1).strip()
                if not detected_title:
                    detected_title = h_text
                else:
                    current_topic = h_text
                continue
            for m in re.finditer(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", line):
                link_title, link_url = m.groups()
                diff = _guess_difficulty(line)
                _add_item(link_title, link_url, topic=current_topic, difficulty=diff)
        if items:
            return detected_title, items[:300]

    # 3. HTML page
    title_match = re.search(r"<title[^>]*>([\s\S]*?)</title>", content, re.IGNORECASE)
    if title_match:
        detected_title = re.sub(r"\s+", " ", html.unescape(title_match.group(1))).strip()[:180]

    anchor_re = re.compile(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>([\s\S]*?)</a>', re.IGNORECASE)
    problem_candidates: list[tuple[str, str]] = []
    fallback_candidates: list[tuple[str, str]] = []

    for href, raw_inner in anchor_re.findall(content):
        if href.startswith(("#", "javascript:", "mailto:")):
            continue
        abs_url = urljoin(base_url, href.strip())
        if not abs_url.startswith(("http://", "https://")):
            continue
        inner_text = re.sub(r"<[^>]+>", " ", raw_inner)
        inner_text = re.sub(r"\s+", " ", html.unescape(inner_text)).strip()
        if not inner_text or len(inner_text) < 2:
            continue
        if _detect_platform(abs_url) is not None:
            problem_candidates.append((inner_text, abs_url))
        else:
            fallback_candidates.append((inner_text, abs_url))

    chosen = problem_candidates if problem_candidates else fallback_candidates[:50]
    for title, url in chosen:
        _add_item(title, url, topic="General", difficulty=_guess_difficulty(title))

    return detected_title, items[:300]


def _normalize_url_key(url: str | None) -> str | None:
    if not url:
        return None
    parsed = urlparse(url.strip().lower())
    path = parsed.path.rstrip("/")
    return f"{parsed.netloc}{path}" if parsed.netloc else None


async def auto_match_sheet_solved_items(
    db: AsyncSession,
    user: User,
    sheet: DsaSheet,
) -> int:
    """Mark sheet items as completed if their URL or title matches synced user submissions."""
    account_ids = list(
        (
            await db.execute(
                select(PlatformAccount.id).where(PlatformAccount.user_id == user.id)
            )
        ).scalars()
    )
    if not account_ids:
        return 0

    subs = list(
        (
            await db.execute(
                select(Submission).where(Submission.account_id.in_(account_ids))
            )
        ).scalars()
    )
    solved_urls = {k for s in subs if (k := _normalize_url_key(s.problem_url)) is not None}
    solved_titles = {
        s.problem_title.strip().lower()
        for s in subs
        if s.problem_title and s.problem_title.strip()
    }

    items = list(
        (
            await db.execute(
                select(DsaSheetItem).where(DsaSheetItem.sheet_id == sheet.id)
            )
        ).scalars()
    )
    now = datetime.now(tz=UTC)
    matched = 0
    for item in items:
        if item.completed:
            continue
        url_key = _normalize_url_key(item.problem_url)
        title_key = item.title.strip().lower()
        if (url_key and url_key in solved_urls) or title_key in solved_titles:
            item.completed = True
            item.completed_at = now
            matched += 1

    if matched > 0:
        await db.commit()
    return matched


async def create_dsa_sheet_from_url(
    db: AsyncSession,
    user: User,
    raw_url: str,
    custom_title: str | None = None,
) -> DsaSheet:
    source_url = validate_public_http_url(raw_url)
    fetch_url, embed_url = build_urls_for_sheet(source_url)

    import_status = "parsed"
    last_error: str | None = None
    parsed_title: str | None = None
    parsed_items: list[dict[str, str | None]] = []

    try:
        async with httpx.AsyncClient(
            timeout=12.0,
            follow_redirects=True,
            headers={"User-Agent": "CodeTrack/1.0 (+https://codetrack.local)"},
        ) as client:
            resp = await client.get(fetch_url)
        if resp.status_code == 200:
            body = resp.text[:2_000_000]
            ct = resp.headers.get("Content-Type", "")
            parsed_title, parsed_items = parse_sheet_content(body, ct, fetch_url)
            if not parsed_items:
                import_status = "embed_only"
                last_error = "Could not extract problem links automatically; opened in Web Embed view."
        else:
            import_status = "embed_only"
            last_error = f"Source returned HTTP {resp.status_code}; saved for Web Embed / manual tracking."
    except Exception as exc:  # noqa: BLE001
        import_status = "embed_only"
        last_error = f"Could not fetch sheet directly ({exc}); saved for Web Embed / manual tracking."

    host_fallback = urlparse(source_url).hostname or "DSA Sheet"
    final_title = (custom_title or "").strip() or parsed_title or host_fallback

    sheet = DsaSheet(
        user_id=user.id,
        title=final_title[:200],
        source_url=source_url,
        embed_url=embed_url,
        import_status=import_status,
        last_error=last_error,
    )
    db.add(sheet)
    await db.flush()

    for idx, item_data in enumerate(parsed_items):
        db.add(
            DsaSheetItem(
                sheet_id=sheet.id,
                title=str(item_data["title"]),
                problem_url=item_data["problem_url"],
                topic=str(item_data["topic"] or "General"),
                difficulty=str(item_data["difficulty"] or "unknown"),
                platform=item_data["platform"],
                position=idx,
            )
        )

    await db.commit()
    await db.refresh(sheet)
    await auto_match_sheet_solved_items(db, user, sheet)
    await db.refresh(sheet)
    return sheet
