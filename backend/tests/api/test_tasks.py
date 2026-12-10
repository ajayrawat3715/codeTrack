"""Tests for Daily To-Do API endpoints, timezones, recurring tasks, and auto-tracking."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from fastapi import status
import httpx
import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.adapters.base import (
    DailyActivityPoint,
    DifficultyBreakdown,
    NormalizedSubmission,
    ProfileSnapshotData,
)
from app.core.database import Base, get_db
from app.core.security import create_access_token
from app.main import create_app
from app.models.tables import DailyTask, PlatformAccount, User
from app.schemas.tasks import CreateTaskRequest, UpdateTaskRequest
from app.services.snapshot_service import persist_snapshot
from app.services.task_service import (
    create_daily_task,
    delete_daily_task,
    ensure_recurring_tasks_for_user,
    ensure_system_presets,
    get_daily_tasks,
    update_daily_task,
    user_local_date,
)


def test_user_local_date_handles_timezones() -> None:
    # 2026-12-09 20:00 UTC -> 2026-12-10 01:30 IST (+05:30), 2026-12-09 12:00 PST (-08:00)
    utc_moment = datetime(2026, 12, 9, 20, 0, tzinfo=UTC)
    assert user_local_date("Asia/Kolkata", utc_moment).isoformat() == "2026-12-10"
    assert user_local_date("America/Los_Angeles", utc_moment).isoformat() == "2026-12-09"
    assert user_local_date("Invalid/Zone", utc_moment).isoformat() == "2026-12-09"


@pytest.mark.asyncio
async def test_recurring_tasks_duplicates_and_deletion_scopes() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, expire_on_commit=False)
    async with session_maker() as db:
        await ensure_system_presets(db)
        user = User(
            email="student@codetrack.test",
            password_hash="pbkdf2_sha256$salt$hash",
            display_name="Student",
            timezone="Asia/Kolkata",
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)

        today = user_local_date(user.timezone)

        # Create one-time custom task and verify duplicate rejection
        t1 = await create_daily_task(
            db,
            user,
            CreateTaskRequest(title="Revise Segment Trees"),
        )
        assert t1.task_date == today
        with pytest.raises(ValueError, match="already exists"):
            await create_daily_task(
                db,
                user,
                CreateTaskRequest(title="  revise segment trees "),
            )

        # Create recurring task from preset
        t_rec = await create_daily_task(
            db,
            user,
            CreateTaskRequest(preset_key="upsolve_contest", is_recurring=True),
        )
        assert t_rec.is_recurring is True
        assert t_rec.template_id is not None

        # Delete just today's instance -> recurring generator must NOT recreate it today
        await delete_daily_task(db, user, t_rec.id, scope="instance")
        created_again = await ensure_recurring_tasks_for_user(db, user, today)
        assert created_again == 0

        # Tomorrow, recurring generator creates the task again
        tomorrow = today + timedelta(days=1)
        created_tomorrow = await ensure_recurring_tasks_for_user(db, user, tomorrow)
        assert created_tomorrow == 1

        # Deleting with scope="series" archives the template so day+2 will not generate
        _, tomorrow_tasks, _ = await get_daily_tasks(db, user, tomorrow)
        assert len(tomorrow_tasks) == 1
        await delete_daily_task(db, user, tomorrow_tasks[0].id, scope="series")
        day_after = today + timedelta(days=2)
        assert await ensure_recurring_tasks_for_user(db, user, day_after) == 0

    await engine.dispose()


@pytest.mark.asyncio
async def test_auto_tracking_on_snapshot_and_streak() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, expire_on_commit=False)
    async with session_maker() as db:
        await ensure_system_presets(db)
        user = User(
            email="auto@codetrack.test",
            password_hash="pbkdf2_sha256$salt$hash",
            display_name="Auto",
            timezone="UTC",
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)

        acc = PlatformAccount(
            user_id=user.id,
            platform="codeforces",
            username="coder1",
            verified=True,
        )
        db.add(acc)
        await db.commit()
        await db.refresh(acc)

        now = datetime.now(tz=UTC)
        yesterday = now.date() - timedelta(days=1)

        # Seed a completed task yesterday so streak becomes 2 once today completes
        db.add(
            DailyTask(
                user_id=user.id,
                task_date=yesterday,
                title="Yesterday task",
                completed=True,
                completed_at=now - timedelta(days=1),
            )
        )
        await db.commit()

        # Create "Solve 2 Codeforces Problems" for today
        cf_task = await create_daily_task(
            db,
            user,
            CreateTaskRequest(preset_key="solve_n_codeforces", target_count=2),
        )
        assert cf_task.completed is False

        # Snapshot brings 2 Codeforces solves today
        await persist_snapshot(
            db,
            acc,
            ProfileSnapshotData(
                platform="codeforces",
                username="coder1",
                solved_count=2,
                difficulty_breakdown=DifficultyBreakdown(easy=2),
                rating=1200,
                max_rating=1200,
                submissions=[
                    NormalizedSubmission(
                        problem_id="cf:100A",
                        problem_title="A",
                        problem_url=None,
                        difficulty="easy",
                        platform_rating=800,
                        tags=[],
                        solved_at=now,
                    ),
                    NormalizedSubmission(
                        problem_id="cf:100B",
                        problem_title="B",
                        problem_url=None,
                        difficulty="easy",
                        platform_rating=900,
                        tags=[],
                        solved_at=now,
                    ),
                ],
                daily_activity=[
                    DailyActivityPoint(activity_date=now.date(), submission_count=2, solved_count=2)
                ],
            ),
        )

        _, tasks, streak = await get_daily_tasks(db, user, now.date())
        assert len(tasks) == 1
        assert tasks[0].progress_count == 2
        assert tasks[0].completed is True
        assert tasks[0].auto_completed is True
        assert streak == 2

        # Manual uncheck resets completion cleanly
        unchecked = await update_daily_task(
            db, user, tasks[0].id, UpdateTaskRequest(completed=False)
        )
        assert unchecked.completed is False
        assert unchecked.progress_count == 1

    await engine.dispose()


@pytest.mark.asyncio
async def test_tasks_http_endpoints_and_auth() -> None:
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
        await ensure_system_presets(db)
        user = User(
            email="http@codetrack.test",
            password_hash="pbkdf2_sha256$salt$hash",
            display_name="HTTP User",
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
        token = create_access_token(user.id, user.email)

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://testserver",
    ) as client:
        # Unauthenticated requests rejected
        unauth = await client.get("/api/v1/tasks")
        assert unauth.status_code == status.HTTP_401_UNAUTHORIZED

        headers = {"Authorization": f"Bearer {token}"}

        # GET /task-templates returns 8 seeded presets
        tmpl_res = await client.get("/api/v1/task-templates", headers=headers)
        assert tmpl_res.status_code == 200
        assert len(tmpl_res.json()) == 8

        # POST /tasks creates a task
        create_res = await client.post(
            "/api/v1/tasks",
            headers=headers,
            json={"preset_key": "daily_leetcode", "is_recurring": True},
        )
        assert create_res.status_code == 201
        task_id = create_res.json()["id"]

        # PATCH /tasks/{id} marks complete
        patch_res = await client.patch(
            f"/api/v1/tasks/{task_id}",
            headers=headers,
            json={"completed": True},
        )
        assert patch_res.status_code == 200
        assert patch_res.json()["completed"] is True

        # GET /tasks returns progress & streak=1
        list_res = await client.get("/api/v1/tasks", headers=headers)
        assert list_res.status_code == 200
        body = list_res.json()
        assert body["completed_count"] == 1
        assert body["total_count"] == 1
        assert body["daily_streak"] == 1

        # DELETE /tasks/{id}
        del_res = await client.delete(f"/api/v1/tasks/{task_id}?scope=series", headers=headers)
        assert del_res.status_code == 204

    await engine.dispose()
