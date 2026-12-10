"""Tests for Phase 2 features: topic analytics, goals progress, contests cache, public profile."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.database import Base, get_db
from app.main import create_app
from app.models.tables import (
    DailyActivity,
    Goal,
    PlatformAccount,
    Submission,
    UpcomingContest,
    User,
)
from app.services.contest_calendar_service import (
    list_upcoming_contests,
    parse_atcoder_upcoming_html,
)
from app.services.dashboard_service import build_dashboard
from app.services.goal_service import dispatch_goal_reminders, recompute_goals_for_user


@pytest.mark.asyncio
async def test_topic_analytics_and_goals_progress() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, expire_on_commit=False)
    async with session_maker() as db:
        user = User(
            email="p2@codetrack.test",
            password_hash="pbkdf2_sha256$salt$hash",
            display_name="Phase2",
            public_username="phase2coder",
            is_public=True,
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)

        acc = PlatformAccount(
            user_id=user.id,
            platform="codeforces",
            username="p2_cf",
            verified=True,
        )
        db.add(acc)
        await db.commit()
        await db.refresh(acc)

        now = datetime.now(tz=UTC)
        # 5 medium/hard 'dp' solves -> strong; 2 'graphs' solves -> weak
        for i in range(5):
            db.add(
                Submission(
                    account_id=acc.id,
                    problem_id=f"cf:200{i}",
                    problem_title=f"DP {i}",
                    difficulty="medium",
                    platform_rating=1500,
                    tags=["dp"],
                    solved_at=now - timedelta(hours=i),
                )
            )
        for i in range(2):
            db.add(
                Submission(
                    account_id=acc.id,
                    problem_id=f"cf:300{i}",
                    problem_title=f"Graph {i}",
                    difficulty="easy",
                    platform_rating=900,
                    tags=["graphs"],
                    solved_at=now - timedelta(hours=i),
                )
            )
        db.add(
            DailyActivity(
                account_id=acc.id,
                activity_date=now.date(),
                submission_count=7,
                solved_count=7,
            )
        )
        goal = Goal(
            user_id=user.id,
            title="Solve 5 problems this week",
            goal_type="problems_solved",
            target=5,
            period="weekly",
            period_start=now.date() - timedelta(days=1),
            reminder_enabled=True,
            reminder_channel="email",
        )
        db.add(goal)
        await db.commit()

        dash = await build_dashboard(db, user.id)
        topics = {t.tag: t for t in dash.topic_analytics}
        assert topics["dp"].solved_count == 5
        assert topics["dp"].strength == "strong"
        assert topics["graphs"].solved_count == 2
        assert topics["graphs"].strength == "weak"

        updated_goals = await recompute_goals_for_user(db, user)
        assert updated_goals[0].progress == 7
        assert updated_goals[0].status == "completed"

        # Incomplete goal triggers reminder dispatch
        incomplete_goal = Goal(
            user_id=user.id,
            title="Solve 20 problems",
            goal_type="problems_solved",
            target=20,
            period="weekly",
            period_start=now.date(),
            reminder_enabled=True,
            reminder_channel="email",
        )
        db.add(incomplete_goal)
        await db.commit()
        sent = await dispatch_goal_reminders(db)
        assert sent == 1

    await engine.dispose()


def test_parse_atcoder_upcoming_html() -> None:
    sample = """
    <div id="contest-table-upcoming">
      <div class="panel"><div class="table-responsive">
      <table><tbody>
        <tr>
          <td><time class='fixtime fixtime-full'>2026-12-12 21:00:00+0900</time></td>
          <td><a href="/contests/abc488">AtCoder Beginner Contest 488</a></td>
          <td class="text-center">01:40</td>
        </tr>
      </tbody></table>
      </div></div>
    </div>
    """
    parsed = parse_atcoder_upcoming_html(sample)
    assert len(parsed) == 1
    assert parsed[0]["platform"] == "atcoder"
    assert parsed[0]["name"] == "AtCoder Beginner Contest 488"
    assert parsed[0]["duration_seconds"] == 6000


@pytest.mark.asyncio
async def test_upcoming_contests_and_public_profile_endpoint() -> None:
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
        now = datetime.now(tz=UTC)
        db.add(
            UpcomingContest(
                external_id="cf:9999",
                platform="codeforces",
                name="Codeforces Round 999",
                url="https://codeforces.com/contests/9999",
                start_time=now + timedelta(days=1),
                end_time=now + timedelta(days=1, hours=2),
                duration_seconds=7200,
            )
        )
        db.add(
            User(
                email="pub@codetrack.test",
                password_hash="pbkdf2_sha256$salt$hash",
                display_name="Public Coder",
                public_username="alice_cp",
                is_public=True,
            )
        )
        await db.commit()

        contests = await list_upcoming_contests(db)
        assert len(contests) == 1
        assert contests[0].name == "Codeforces Round 999"

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://testserver",
    ) as client:
        res_ok = await client.get("/api/v1/public/alice_cp")
        assert res_ok.status_code == 200
        res_404 = await client.get("/api/v1/public/nonexistent_user")
        assert res_404.status_code == 404

    await engine.dispose()


def test_parse_atcoder_upcoming_html() -> None:
    sample = """
    <div id="contest-table-upcoming">
      <div class="panel"><div class="table-responsive">
      <table><tbody>
        <tr>
          <td><time class='fixtime fixtime-full'>2026-12-12 21:00:00+0900</time></td>
          <td><a href="/contests/abc488">AtCoder Beginner Contest 488</a></td>
          <td class="text-center">01:40</td>
        </tr>
      </tbody></table>
      </div></div>
    </div>
    """
    parsed = parse_atcoder_upcoming_html(sample)
    assert len(parsed) == 1
    assert parsed[0]["platform"] == "atcoder"
    assert parsed[0]["name"] == "AtCoder Beginner Contest 488"
    assert parsed[0]["duration_seconds"] == 6000
