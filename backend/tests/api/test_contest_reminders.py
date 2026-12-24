"""Tests for contest email reminder preferences, per-contest toggle, and dispatch."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.core.database import Base, get_db
from app.core.security import create_access_token
from app.main import create_app
from app.models.tables import ContestReminder, UpcomingContest, User
from app.services import contest_reminder_service


@pytest.mark.asyncio
async def test_contest_reminders_preferences_toggle_and_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, expire_on_commit=False)
    now = datetime.now(tz=UTC)

    async with session_maker() as db:
        user = User(
            email="contestfan@codetrack.test",
            password_hash="pbkdf2_sha256$salt$hash",
            display_name="ContestFan",
            timezone="Asia/Kolkata",
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)

        # Contest 1: starts in 25 minutes (inside 30m window -> due immediately)
        c1 = UpcomingContest(
            external_id="cf:2100",
            platform="codeforces",
            name="Codeforces Round 2100",
            url="https://codeforces.com/contests/2100",
            start_time=now + timedelta(minutes=25),
            end_time=now + timedelta(minutes=145),
            duration_seconds=7200,
        )
        # Contest 2: starts in 4 hours (not due yet, unless provider supports scheduled_at)
        c2 = UpcomingContest(
            external_id="lc:weekly-500",
            platform="leetcode",
            name="Weekly Contest 500",
            url="https://leetcode.com/contest/weekly-contest-500",
            start_time=now + timedelta(hours=4),
            end_time=now + timedelta(hours=5, minutes=30),
            duration_seconds=5400,
        )
        db.add_all([c1, c2])
        await db.commit()

    sent_emails: list[dict[str, object]] = []

    async def fake_send_email(
        to_email: str,
        subject: str,
        text_body: str,
        *,
        html_body: str | None = None,
        scheduled_at: datetime | None = None,
    ) -> tuple[bool, str | None, str | None]:
        sent_emails.append(
            {
                "to": to_email,
                "subject": subject,
                "text": text_body,
                "scheduled_at": scheduled_at,
            }
        )
        return True, f"msg-{len(sent_emails)}", None

    monkeypatch.setattr(contest_reminder_service, "is_email_configured", lambda: True)
    monkeypatch.setattr(contest_reminder_service, "supports_provider_scheduling", lambda: False)
    monkeypatch.setattr(contest_reminder_service, "send_email", fake_send_email)
    monkeypatch.setenv("CRON_SECRET", "super-secret-cron-token-16chars")
    get_settings.cache_clear()

    app = create_app()

    async def override_get_db():
        async with session_maker() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    token = create_access_token(user.id, user.email)
    headers = {"Authorization": f"Bearer {token}"}

    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            # 1. Manual toggle on LeetCode contest for 60 min lead
            toggle_resp = await client.post(
                "/api/v1/contests/lc:weekly-500/remind",
                headers=headers,
                json={"subscribe": True, "lead_minutes": 60},
            )
            assert toggle_resp.status_code == 200
            assert toggle_resp.json()["reminder_active"] is True
            assert toggle_resp.json()["lead_minutes"] == 60

            # 2. Verify upcoming contests reflects reminder_active
            upcoming = await client.get("/api/v1/contests/upcoming", headers=headers)
            assert upcoming.status_code == 200
            by_ext = {c["external_id"]: c for c in upcoming.json()}
            assert by_ext["lc:weekly-500"]["reminder_active"] is True
            assert by_ext["lc:weekly-500"]["reminder_lead_minutes"] == 60
            assert by_ext["cf:2100"]["reminder_active"] is False

            # 3. Enable global auto-reminders at 30 min lead for codeforces only
            pref_resp = await client.put(
                "/api/v1/contests/reminders/preferences",
                headers=headers,
                json={
                    "enabled": True,
                    "lead_minutes": 30,
                    "platforms": ["codeforces"],
                    "auto_remind_all": True,
                },
            )
            assert pref_resp.status_code == 200
            assert pref_resp.json()["enabled"] is True
            assert pref_resp.json()["registered_email"] == "contestfan@codetrack.test"

            # cf:2100 started in 25m <= 30m lead, so immediate send already ran on enable
            assert len(sent_emails) == 1
            assert sent_emails[0]["to"] == "contestfan@codetrack.test"
            assert "Codeforces Round 2100" in str(sent_emails[0]["subject"])

            # 4. Cron dispatch requires valid CRON_SECRET
            unauth = await client.post("/api/v1/contests/reminders/dispatch")
            assert unauth.status_code == 401

            # Valid dispatch runs cleanly and does NOT re-send cf:2100
            disp1 = await client.post(
                "/api/v1/contests/reminders/dispatch",
                headers={"Authorization": "Bearer super-secret-cron-token-16chars"},
            )
            assert disp1.status_code == 200
            assert disp1.json()["sent"] == 0
            assert len(sent_emails) == 1

            # 5. Send test email works
            test_resp = await client.post("/api/v1/contests/reminders/test", headers=headers)
            assert test_resp.status_code == 200
            assert test_resp.json()["sent"] is True
            assert len(sent_emails) == 2

            # 6. Cancel manual reminder
            cancel_resp = await client.post(
                "/api/v1/contests/lc:weekly-500/remind",
                headers=headers,
                json={"subscribe": False},
            )
            assert cancel_resp.status_code == 200
            assert cancel_resp.json()["reminder_active"] is False

        async with session_maker() as db:
            rows = list((await db.execute(select(ContestReminder))).scalars())
            statuses = {r.contest_external_id: r.status for r in rows}
            assert statuses["cf:2100"] == "sent"
            assert statuses["lc:weekly-500"] == "cancelled"
    finally:
        get_settings.cache_clear()
        await engine.dispose()
