"""Service for importing, parsing, embedding, and tracking DSA sheet URLs."""

from __future__ import annotations

import csv
from datetime import UTC, datetime
import html
import io
import ipaddress
import json
import logging
import re
import socket
from urllib.parse import urljoin, urlparse

import httpx
from sqlalchemy import delete, select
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

    # GitHub repo root (https://github.com/<owner>/<repo>) -> HEAD README.md
    if host == "github.com":
        parts = [p for p in parsed.path.split("/") if p]
        if len(parts) == 2:
            owner, repo = parts
            return f"https://raw.githubusercontent.com/{owner}/{repo}/HEAD/README.md", source_url

    # NeetCode practice/sheets -> structured problem dataset JSON
    if "neetcode.io" in host:
        return (
            "https://raw.githubusercontent.com/neetcode-gh/leetcode/main/.problemSiteData.json",
            source_url,
        )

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


def _prettify_topic(raw: str) -> str:
    cleaned = re.sub(r"[-_]+", " ", raw).strip()
    return cleaned.title() if cleaned else "General"


def _extract_embedded_dsa_items(content: str) -> list[dict[str, str | None]]:
    """Extract problem titles/topics/URLs embedded in Next.js/RSC payloads (e.g. TakeUForward)."""
    unescaped = content.replace('\\"', '"').replace("\\/", "/")
    if "leetcode.com/problems/" not in unescaped and "takeuforward.org/plus/dsa/problems/" not in unescaped:
        return []

    results: list[dict[str, str | None]] = []
    seen: set[str] = set()

    # Pattern matching TakeUForward RSC syllabus items:
    # "item","practice","<Title>",...,"category":"<Topic>",...,"https://leetcode.com/problems/<slug>/"
    tuf_pattern = re.compile(
        r'"item","practice","([^"]{2,180})".{0,900}?"category":"([^"]{1,80})".{0,1200}?"(https://(?:leetcode\.com/problems|takeuforward\.org/plus/dsa/problems|www\.geeksforgeeks\.org/problems|codeforces\.com/problemset/problem)/[^"\\]+)"',
        re.DOTALL,
    )
    for title, category, url in tuf_pattern.findall(unescaped):
        key = f"{title.lower()}|{url}"
        if key in seen:
            continue
        seen.add(key)
        results.append(
            {
                "title": title.strip(),
                "problem_url": url.strip(),
                "topic": _prettify_topic(category),
                "difficulty": _guess_difficulty(title),
                "platform": _detect_platform(url),
            }
        )

    if results:
        return results[:500]

    # Generic fallback for embedded JSON containing leetcode.com/problems/<slug>
    for m in re.finditer(r'https://leetcode\.com/problems/([a-z0-9-]+)/?', unescaped):
        slug = m.group(1)
        url = f"https://leetcode.com/problems/{slug}/"
        if url in seen:
            continue
        seen.add(url)
        results.append(
            {
                "title": _prettify_topic(slug),
                "problem_url": url,
                "topic": "General",
                "difficulty": "unknown",
                "platform": "leetcode",
            }
        )
    return results[:500]


def parse_sheet_content(
    content: str,
    content_type: str,
    base_url: str,
    source_url: str = "",
) -> tuple[str | None, list[dict[str, str | None]]]:
    """Extract (detected_title, items[]) from JSON, CSV, Markdown, or HTML."""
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

    # 0. Structured JSON (e.g. NeetCode .problemSiteData.json)
    if "json" in lowered_ct or base_url.endswith(".json"):
        try:
            payload = json.loads(content)
            if isinstance(payload, list):
                hint = (source_url or base_url).lower()
                only_blind75 = "blind" in hint or "75" in hint
                only_nc150 = "150" in hint or ("neetcode.io" in hint and not only_blind75 and "all" not in hint)
                for row in payload:
                    if not isinstance(row, dict):
                        continue
                    if only_blind75 and not row.get("blind75"):
                        continue
                    if only_nc150 and not row.get("neetcode150"):
                        continue
                    title = str(row.get("problem") or row.get("title") or "").strip()
                    link = str(row.get("link") or "").strip()
                    url = (
                        link
                        if link.startswith(("http://", "https://"))
                        else (f"https://leetcode.com/problems/{link.lstrip('/')}" if link else None)
                    )
                    topic = str(row.get("pattern") or row.get("topic") or "General")
                    diff = _guess_difficulty(str(row.get("difficulty") or ""))
                    _add_item(title, url, topic=topic, difficulty=diff)
                sheet_name = "Blind 75" if only_blind75 else ("NeetCode 150" if only_nc150 else "NeetCode Sheet")
                return sheet_name, items[:500]
        except Exception:  # noqa: BLE001
            pass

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
        return None, items[:500]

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
            return detected_title, items[:500]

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

    embedded = _extract_embedded_dsa_items(content)
    if len(embedded) > len(problem_candidates):
        return detected_title, embedded[:500]

    chosen = problem_candidates if problem_candidates else fallback_candidates[:50]
    for title, url in chosen:
        _add_item(title, url, topic="General", difficulty=_guess_difficulty(title))

    return detected_title, items[:500]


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


def _sanitize_html_for_reader(raw_html: str, base_url: str) -> str:
    """Strip scripts/frames/inline handlers and add a target=_blank base for safe srcDoc reading."""
    cleaned = re.sub(r"<script\b[^>]*>[\s\S]*?</script>", "", raw_html, flags=re.IGNORECASE)
    cleaned = re.sub(r"<(iframe|object|embed|noscript)\b[^>]*>[\s\S]*?</\1>", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"<meta\b[^>]*http-equiv=[\"']?Content-Security-Policy[\"']?[^>]*>", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+on[a-z]+\s*=\s*(?:\"[^\"]*\"|'[^']*'|[^\s>]+)", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"(href|src)\s*=\s*([\"'])\s*javascript:[^\"']*\2", r'\1="#"', cleaned, flags=re.IGNORECASE)
    head_inject = (
        f'<base href="{html.escape(base_url, quote=True)}" target="_blank" />'
        "<style>body{font-family:system-ui,-apple-system,sans-serif;line-height:1.6;padding:20px;max-width:1040px;margin:0 auto;}</style>"
    )
    if re.search(r"<head[^>]*>", cleaned, flags=re.IGNORECASE):
        return re.sub(r"(<head[^>]*>)", rf"\1{head_inject}", cleaned, count=1, flags=re.IGNORECASE)
    return f"<!doctype html><html><head>{head_inject}</head><body>{cleaned}</body></html>"


def _render_items_reader_html(title: str, source_url: str, items: list[DsaSheetItem]) -> str:
    """Render an interactive-style clean HTML table for sheets whose origin blocks iframes or renders via JS."""
    rows_html = []
    for idx, item in enumerate(items, start=1):
        safe_title = html.escape(item.title)
        safe_topic = html.escape(item.topic or "General")
        safe_diff = html.escape(item.difficulty or "unknown")
        status_pill = "Solved" if item.completed else "Pending"
        status_cls = "done" if item.completed else "todo"
        if item.problem_url:
            safe_href = html.escape(item.problem_url, quote=True)
            title_cell = f'<a href="{safe_href}" target="_blank" rel="noreferrer">{safe_title} &#8599;</a>'
        else:
            title_cell = safe_title
        rows_html.append(
            f"<tr><td>{idx}</td><td>{title_cell}</td><td><span class='pill'>{safe_topic}</span></td>"
            f"<td>{safe_diff}</td><td><span class='status {status_cls}'>{status_pill}</span></td></tr>"
        )
    safe_sheet_title = html.escape(title)
    safe_src = html.escape(source_url, quote=True)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<style>"
        "body{margin:0;padding:20px;background:#090d1a;color:#e2e8f0;font-family:system-ui,-apple-system,sans-serif;}"
        "h1{font-size:18px;margin:0 0 6px;color:#fff;}p{margin:0 0 16px;font-size:12px;color:#94a3b8;}"
        "a{color:#93c5fd;text-decoration:none;font-weight:500;}a:hover{text-decoration:underline;}"
        "table{width:100%;border-collapse:collapse;font-size:13px;background:#0f172a;border-radius:10px;overflow:hidden;}"
        "th,td{padding:10px 12px;text-align:left;border-bottom:1px solid rgba(148,163,184,.14);}"
        "th{font-size:11px;text-transform:uppercase;letter-spacing:.05em;color:#94a3b8;background:#111b33;}"
        ".pill{background:rgba(99,102,241,.18);color:#c7d2fe;padding:2px 8px;border-radius:999px;font-size:11px;}"
        ".status{padding:2px 8px;border-radius:999px;font-size:11px;font-weight:600;}"
        ".done{background:rgba(16,185,129,.18);color:#6ee7b7;}.todo{background:rgba(148,163,184,.14);color:#cbd5e1;}"
        "</style></head><body>"
        f"<h1>{safe_sheet_title}</h1>"
        f"<p>Rendered directly inside CodeTrack from <a href='{safe_src}' target='_blank' rel='noreferrer'>{safe_src}</a></p>"
        "<table><thead><tr><th>#</th><th>Problem</th><th>Topic</th><th>Difficulty</th><th>Status</th></tr></thead>"
        f"<tbody>{''.join(rows_html)}</tbody></table></body></html>"
    )


async def build_sheet_reader_payload(
    db: AsyncSession,
    sheet: DsaSheet,
) -> dict[str, object]:
    """Check whether a sheet supports iframe embedding or serve a safe in-app reader HTML."""
    items = list(
        (
            await db.execute(
                select(DsaSheetItem)
                .where(DsaSheetItem.sheet_id == sheet.id)
                .order_by(DsaSheetItem.position.asc(), DsaSheetItem.created_at.asc())
            )
        ).scalars()
    )
    fetch_url, embed_url = build_urls_for_sheet(sheet.source_url)
    parsed_embed = urlparse(embed_url)
    if "docs.google.com" in (parsed_embed.hostname or "").lower() and "/preview" in parsed_embed.path:
        return {
            "sheet_id": sheet.id,
            "title": sheet.title,
            "source_url": sheet.source_url,
            "embed_url": embed_url,
            "can_iframe": True,
            "content_kind": "iframe",
            "reader_html": None,
        }

    # If we already extracted structured items (e.g. NeetCode, Striver A2Z, GitHub README),
    # render a clean, fast CodeTrack in-app reader table directly when external sites block iframes.
    if items:
        return {
            "sheet_id": sheet.id,
            "title": sheet.title,
            "source_url": sheet.source_url,
            "embed_url": embed_url,
            "can_iframe": False,
            "content_kind": "reader",
            "reader_html": _render_items_reader_html(sheet.title, sheet.source_url, items),
        }

    try:
        async with httpx.AsyncClient(
            timeout=12.0,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (compatible; CodeTrack/1.0)"},
        ) as client:
            resp = await client.get(fetch_url)
    except Exception:  # noqa: BLE001
        return {
            "sheet_id": sheet.id,
            "title": sheet.title,
            "source_url": sheet.source_url,
            "embed_url": embed_url,
            "can_iframe": False,
            "content_kind": "unavailable",
            "reader_html": None,
        }

    xfo = (resp.headers.get("x-frame-options") or "").lower()
    csp = (resp.headers.get("content-security-policy") or "").lower()
    blocks_iframe = bool(xfo) or ("frame-ancestors" in csp)
    ct = (resp.headers.get("content-type") or "").lower()

    if not blocks_iframe and "html" in ct and not fetch_url.endswith((".md", ".json", ".csv")):
        return {
            "sheet_id": sheet.id,
            "title": sheet.title,
            "source_url": sheet.source_url,
            "embed_url": embed_url,
            "can_iframe": True,
            "content_kind": "iframe",
            "reader_html": None,
        }

    if "html" in ct:
        return {
            "sheet_id": sheet.id,
            "title": sheet.title,
            "source_url": sheet.source_url,
            "embed_url": embed_url,
            "can_iframe": False,
            "content_kind": "reader",
            "reader_html": _sanitize_html_for_reader(resp.text[:1_500_000], sheet.source_url),
        }

    escaped = html.escape(resp.text[:200_000])
    pre_html = (
        "<!doctype html><html><body style='margin:0;padding:20px;background:#090d1a;color:#e2e8f0;"
        f"font-family:ui-monospace,monospace;font-size:12px;white-space:pre-wrap;'>{escaped}</body></html>"
    )
    return {
        "sheet_id": sheet.id,
        "title": sheet.title,
        "source_url": sheet.source_url,
        "embed_url": embed_url,
        "can_iframe": False,
        "content_kind": "markdown",
        "reader_html": pre_html,
    }


async def create_dsa_sheet_from_url(
    db: AsyncSession,
    user: User,
    raw_url: str,
    custom_title: str | None = None,
) -> DsaSheet:
    source_url = validate_public_http_url(raw_url)
    fetch_url, embed_url = build_urls_for_sheet(source_url)

    existing_sheet = (
        await db.execute(
            select(DsaSheet)
            .where(DsaSheet.user_id == user.id, DsaSheet.source_url == source_url)
            .order_by(DsaSheet.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()

    if existing_sheet is not None:
        existing_items = list(
            (
                await db.execute(
                    select(DsaSheetItem).where(DsaSheetItem.sheet_id == existing_sheet.id)
                )
            ).scalars()
        )
        if existing_items:
            await auto_match_sheet_solved_items(db, user, existing_sheet)
            await db.refresh(existing_sheet)
            return existing_sheet

    import_status = "parsed"
    last_error: str | None = None
    parsed_title: str | None = None
    parsed_items: list[dict[str, str | None]] = []

    try:
        async with httpx.AsyncClient(
            timeout=12.0,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (compatible; CodeTrack/1.0)"},
        ) as client:
            resp = await client.get(fetch_url)
        if resp.status_code == 200:
            body = resp.text[:2_000_000]
            ct = resp.headers.get("Content-Type", "")
            parsed_title, parsed_items = parse_sheet_content(body, ct, fetch_url, source_url=source_url)
            if not parsed_items:
                import_status = "embed_only"
                last_error = "Could not extract problem links automatically; opened in CodeTrack In-App Reader."
        else:
            import_status = "embed_only"
            last_error = f"Source returned HTTP {resp.status_code}; opened in CodeTrack In-App Reader."
    except Exception as exc:  # noqa: BLE001
        import_status = "embed_only"
        last_error = f"Could not fetch sheet directly ({exc}); opened in CodeTrack In-App Reader."

    host_fallback = urlparse(source_url).hostname or "DSA Sheet"
    final_title = (custom_title or "").strip() or parsed_title or host_fallback

    if existing_sheet is not None:
        existing_sheet.title = final_title[:200]
        existing_sheet.embed_url = embed_url
        existing_sheet.import_status = import_status
        existing_sheet.last_error = last_error
        sheet = existing_sheet
        await db.execute(delete(DsaSheetItem).where(DsaSheetItem.sheet_id == sheet.id))
    else:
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
