"""Tests for snapshot persistence, graceful failure, and dashboard aggregation."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.adapters.base import (
    DailyActivityPoint,
    DifficultyBreakdown,
    NormalizedContest,
    NormalizedSubmission,
    ProfileSnapshotData,
)
from app.core.config import normalize_async_database_url
from app.core.database import Base
from app.main import create_app
from app.models.tables import PlatformAccount, User
from app.services.dashboard_service import build_dashboard, compute_streaks
from app.services.snapshot_service import persist_snapshot, record_sync_failure
from app.services.verification_service import normalize_platform_username


def test_normalize_platform_username_extracts_handle_from_urls() -> None:
    assert normalize_platform_username("leetcode", "https://leetcode.com/u/ajayrawat3715/") == "ajayrawat3715"
    assert normalize_platform_username("leetcode", "@ajayrawat3715") == "ajayrawat3715"
    assert normalize_platform_username("codeforces", "https://codeforces.com/profile/tourist") == "tourist"
    assert normalize_platform_username("atcoder", "https://atcoder.jp/users/rng_58") == "rng_58"
    assert normalize_platform_username("codechef", "https://www.codechef.com/users/gennady.korotkevich") == "gennady.korotkevich"


def test_normalize_supabase_pooler_url_disables_prepared_statement_collisions() -> None:
    clean_url, connect_args = normalize_async_database_url(
        "postgres://postgres.ref:pass@aws-0-us-east-1.pooler.supabase.com:6543/postgres?sslmode=require&supa=base-pooler.x"
    )
    assert clean_url == "postgresql+asyncpg://postgres.ref:pass@aws-0-us-east-1.pooler.supabase.com:6543/postgres"
    assert connect_args["statement_cache_size"] == 0
    assert connect_args["prepared_statement_cache_size"] == 0
    assert connect_args["ssl"] == "require"
    name_fn = connect_args["prepared_statement_name_func"]
    assert callable(name_fn)
    assert name_fn() != name_fn()


def test_fastapi_app_mounts_routes() -> None:
    app = create_app()
    paths = {route.path for route in app.routes}
    assert "/api/v1/health" in paths
    assert "/api/v1/auth/register" in paths
    assert "/api/v1/accounts/link" in paths
    assert "/api/v1/dashboard" in paths


def test_compute_streaks_current_and_longest() -> None:
    today = date(2026, 12, 9)
    counts = {
        date(2026, 12, 1): 2,
        date(2026, 12, 2): 1,
        date(2026, 12, 3): 3,
        date(2026, 12, 4): 1,  # 4-day longest streak
        date(2026, 12, 8): 2,
        date(2026, 12, 9): 5,  # 2-day current streak
    }
    streaks = compute_streaks(counts, today)
    assert streaks.longest_streak == 4
    assert streaks.current_streak == 2


@pytest.mark.asyncio
async def test_dashboard_graceful_failure_keeps_last_known_data() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, expire_on_commit=False)
    async with session_maker() as db:
        user = User(
            email="dev@codetrack.test",
            password_hash="pbkdf2_sha256$salt$hash",
            display_name="Dev",
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)

        acc = PlatformAccount(
            user_id=user.id,
            platform="codeforces",
            username="tourist",
            verified=True,
        )
        db.add(acc)
        await db.commit()
        await db.refresh(acc)

        now = datetime.now(tz=UTC)
        snap_data = ProfileSnapshotData(
            platform="codeforces",
            username="tourist",
            solved_count=42,
            difficulty_breakdown=DifficultyBreakdown(easy=10, medium=20, hard=12),
            rating=2100,
            max_rating=2150,
            contest_history=[
                NormalizedContest(
                    external_contest_id="1950",
                    contest_name="CF Round 937",
                    rank=10,
                    rating_before=2020,
                    rating_after=2100,
                    rating_change=80,
                    date=now - timedelta(days=5),
                )
            ],
            submissions=[
                NormalizedSubmission(
                    problem_id="cf:1950A",
                    problem_title="Test Problem",
                    problem_url="https://codeforces.com/problemset/problem/1950/A",
                    difficulty="easy",
                    platform_rating=800,
                    tags=["greedy"],
                    solved_at=now - timedelta(days=1),
                )
            ],
            daily_activity=[
                DailyActivityPoint(activity_date=now.date(), submission_count=3, solved_count=1)
            ],
        )
        await persist_snapshot(db, acc, snap_data)

        # Simulate upstream outage on the next day's sync
        await record_sync_failure(db, acc, "Codeforces HTTP 503")

        dashboard = await build_dashboard(db, user.id)
        assert dashboard.total_solved == 42
        assert dashboard.difficulty_breakdown.easy == 10
        assert dashboard.difficulty_breakdown.medium == 20
        assert dashboard.difficulty_breakdown.hard == 12
        assert len(dashboard.platforms) == 1
        card = dashboard.platforms[0]
        assert card.sync_status == "stale"
        assert card.is_stale is True
        assert card.last_error == "Codeforces HTTP 503"
        assert card.last_synced_at is not None
        assert card.rating == 2100

        # Duplicate problem_id / contest / daily_activity within the same batch
        dup_snap = ProfileSnapshotData(
            platform="leetcode",
            username="dupuser",
            solved_count=499,
            difficulty_breakdown=DifficultyBreakdown(easy=248, medium=233, hard=18),
            rating=None,
            max_rating=None,
            contest_history=[
                NormalizedContest(
                    external_contest_id="lc:weekly-1:100",
                    contest_name="Weekly 1",
                    rank=50,
                    rating_before=1500,
                    rating_after=1520,
                    rating_change=20,
                    date=now - timedelta(days=2),
                ),
                NormalizedContest(
                    external_contest_id="lc:weekly-1:100",
                    contest_name="Weekly 1",
                    rank=50,
                    rating_before=1500,
                    rating_after=1520,
                    rating_change=20,
                    date=now - timedelta(days=2),
                ),
            ],
            submissions=[
                NormalizedSubmission(
                    problem_id="lc:min-cost-to-connect-all-points",
                    problem_title="Min Cost to Connect All Points",
                    problem_url="https://leetcode.com/problems/min-cost-to-connect-all-points/",
                    difficulty="unknown",
                    platform_rating=None,
                    tags=[],
                    solved_at=now,
                ),
                NormalizedSubmission(
                    problem_id="lc:min-cost-to-connect-all-points",
                    problem_title="Min Cost to Connect All Points",
                    problem_url="https://leetcode.com/problems/min-cost-to-connect-all-points/",
                    difficulty="unknown",
                    platform_rating=None,
                    tags=[],
                    solved_at=now - timedelta(days=1),
                ),
            ],
            daily_activity=[
                DailyActivityPoint(activity_date=now.date(), submission_count=2, solved_count=2),
                DailyActivityPoint(activity_date=now.date(), submission_count=5, solved_count=3),
            ],
        )
        lc_acc = PlatformAccount(
            user_id=user.id,
            platform="leetcode",
            username="dupuser",
            verified=True,
        )
        db.add(lc_acc)
        await db.commit()
        await db.refresh(lc_acc)

        await persist_snapshot(db, lc_acc, dup_snap)
        # Re-syncing against existing SQLite naive/aware rows also succeeds idempotently
        await persist_snapshot(db, lc_acc, dup_snap)

        dashboard_after = await build_dashboard(db, user.id)
        assert dashboard_after.total_solved == 42 + 499
        assert any(s.problem_id == "lc:min-cost-to-connect-all-points" for s in dashboard_after.recent_submissions)

    await engine.dispose()
