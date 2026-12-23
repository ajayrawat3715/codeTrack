"""Tests for DSA Sheets URL validation, parser, auto-matching, and API routes."""

from __future__ import annotations

from datetime import UTC, datetime

import httpx
import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.database import Base, get_db
from app.core.security import create_access_token
from app.main import create_app
from app.models.tables import DsaSheet, DsaSheetItem, PlatformAccount, Submission, User
from app.services.sheet_service import (
    auto_match_sheet_solved_items,
    build_urls_for_sheet,
    parse_sheet_content,
    validate_public_http_url,
)


def test_ssrf_guard_blocks_private_and_local_urls() -> None:
    with pytest.raises(ValueError):
        validate_public_http_url("http://localhost:8000/secret")
    with pytest.raises(ValueError):
        validate_public_http_url("http://127.0.0.1/admin")
    with pytest.raises(ValueError):
        validate_public_http_url("http://192.168.1.10/sheet")
    with pytest.raises(ValueError):
        validate_public_http_url("ftp://example.com/sheet.csv")
    assert validate_public_http_url("https://docs.google.com/spreadsheets/d/abc123/edit")


def test_google_sheets_and_github_url_transforms() -> None:
    fetch_url, embed_url = build_urls_for_sheet(
        "https://docs.google.com/spreadsheets/d/SHEET_XYZ/edit#gid=42"
    )
    assert fetch_url == "https://docs.google.com/spreadsheets/d/SHEET_XYZ/export?format=csv&gid=42"
    assert embed_url == "https://docs.google.com/spreadsheets/d/SHEET_XYZ/preview?gid=42"

    gh_fetch, gh_embed = build_urls_for_sheet(
        "https://github.com/example/dsa/blob/main/README.md"
    )
    assert gh_fetch == "https://raw.githubusercontent.com/example/dsa/main/README.md"
    assert gh_embed == "https://github.com/example/dsa/blob/main/README.md"

    gh_root_fetch, _ = build_urls_for_sheet("https://github.com/example/dsa")
    assert gh_root_fetch == "https://raw.githubusercontent.com/example/dsa/HEAD/README.md"

    nc_fetch, _ = build_urls_for_sheet("https://neetcode.io/practice?tab=blind75")
    assert nc_fetch.endswith(".problemSiteData.json")

    nc_json = '[{"blind75": true, "neetcode150": true, "problem": "Two Sum", "pattern": "Arrays", "link": "two-sum/", "difficulty": "Easy"}, {"blind75": false, "neetcode150": true, "problem": "3Sum", "pattern": "Two Pointers", "link": "3sum/", "difficulty": "Medium"}]'
    title_b75, items_b75 = parse_sheet_content(
        nc_json,
        "application/json",
        nc_fetch,
        source_url="https://neetcode.io/practice?tab=blind75",
    )
    assert title_b75 == "Blind 75"
    assert len(items_b75) == 1
    assert items_b75[0]["title"] == "Two Sum"

    tuf_html = r'<html><script>self.__next_f.push([1,"[\"item\",\"practice\",\"Palindrome Number\",\"x\",\"category\":\"basic-maths\",\"https://leetcode.com/problems/palindrome-number/\"]"])</script></html>'
    _, tuf_items = parse_sheet_content(tuf_html, "text/html", "https://takeuforward.org/strivers-a2z")
    assert any(i["problem_url"] == "https://leetcode.com/problems/palindrome-number/" for i in tuf_items)


def test_parse_markdown_and_csv_sheets() -> None:
    md = """# Blind 75
## Arrays & Hashing
- [Two Sum](https://leetcode.com/problems/two-sum/) - Easy
- [Valid Anagram](https://leetcode.com/problems/valid-anagram/) - Easy
## Graphs
- [Number of Islands](https://leetcode.com/problems/number-of-islands/) - Medium
"""
    title, items = parse_sheet_content(md, "text/markdown", "https://raw.githubusercontent.com/x/y/README.md")
    assert title == "Blind 75"
    assert len(items) == 3
    assert items[0]["topic"] == "Arrays & Hashing"
    assert items[0]["difficulty"] == "easy"
    assert items[2]["topic"] == "Graphs"
    assert items[2]["platform"] == "leetcode"

    csv_text = "Topic,Problem,Link,Difficulty\nDP,Climbing Stairs,https://leetcode.com/problems/climbing-stairs/,Easy\n"
    _, csv_items = parse_sheet_content(csv_text, "text/csv", "https://docs.google.com/export")
    assert len(csv_items) == 1
    assert csv_items[0]["title"] == "Climbing Stairs"
    assert csv_items[0]["topic"] == "DP"


@pytest.mark.asyncio
async def test_sheet_routes_and_auto_match() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, expire_on_commit=False)

    async def override_get_db():
        async with session_maker() as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_db] = override_get_db

    async with session_maker() as db:
        user = User(
            email="sheet@codetrack.test",
            password_hash="pbkdf2_sha256$salt$hash",
            display_name="Sheet User",
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)

        acc = PlatformAccount(
            user_id=user.id,
            platform="leetcode",
            username="sheet_lc",
            verified=True,
        )
        db.add(acc)
        await db.commit()
        await db.refresh(acc)

        db.add(
            Submission(
                account_id=acc.id,
                problem_id="lc:two-sum",
                problem_title="Two Sum",
                problem_url="https://leetcode.com/problems/two-sum/",
                difficulty="easy",
                tags=[],
                solved_at=datetime.now(tz=UTC),
            )
        )
        sheet = DsaSheet(
            user_id=user.id,
            title="My Blind 75",
            source_url="https://example.com/blind75",
            embed_url="https://example.com/blind75",
            import_status="parsed",
        )
        db.add(sheet)
        await db.commit()
        await db.refresh(sheet)

        item = DsaSheetItem(
            sheet_id=sheet.id,
            title="Two Sum",
            problem_url="https://leetcode.com/problems/two-sum/",
            topic="Arrays",
            difficulty="easy",
            platform="leetcode",
            position=0,
        )
        db.add(item)
        await db.commit()
        await db.refresh(item)

        matched = await auto_match_sheet_solved_items(db, user, sheet)
        assert matched == 1
        token = create_access_token(user.id, user.email)
        sheet_id = sheet.id
        item_id = item.id

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://testserver",
    ) as client:
        headers = {"Authorization": f"Bearer {token}"}
        list_res = await client.get("/api/v1/sheets", headers=headers)
        assert list_res.status_code == 200
        assert list_res.json()[0]["completed_count"] == 1

        # Add manual item
        add_res = await client.post(
            f"/api/v1/sheets/{sheet_id}/items",
            headers=headers,
            json={
                "title": "3Sum",
                "problem_url": "https://leetcode.com/problems/3sum/",
                "topic": "Two Pointers",
                "difficulty": "medium",
            },
        )
        assert add_res.status_code == 201

        # Toggle first item off
        patch_res = await client.patch(
            f"/api/v1/sheets/{sheet_id}/items/{item_id}",
            headers=headers,
            json={"completed": False},
        )
        assert patch_res.status_code == 200
        assert patch_res.json()["completed"] is False

        # In-app reader returns safe rendered HTML for parsed sheet
        reader_res = await client.get(f"/api/v1/sheets/{sheet_id}/reader", headers=headers)
        assert reader_res.status_code == 200
        reader_payload = reader_res.json()
        assert reader_payload["content_kind"] == "reader"
        assert "Two Sum" in (reader_payload["reader_html"] or "")

        del_res = await client.delete(f"/api/v1/sheets/{sheet_id}", headers=headers)
        assert del_res.status_code == 204

    await engine.dispose()
