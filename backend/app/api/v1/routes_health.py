"""Healthcheck and serverless daily cron endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.services.contest_calendar_service import refresh_upcoming_contests
from app.services.goal_service import dispatch_goal_reminders
from app.services.task_service import materialize_recurring_tasks_all_users
from app.workers.tasks import _get_verified_account_ids, run_account_sync

router = APIRouter(tags=["health"])


@router.get("/health")
async def healthcheck(db: AsyncSession = Depends(get_db)) -> dict[str, str]:
    settings = get_settings()
    await db.execute(text("SELECT 1"))
    db_mode = "sqlite" if settings.DATABASE_URL.startswith("sqlite") else "postgres"
    return {"status": "ok", "database": db_mode}


@router.get("/cron/daily")
async def run_daily_cron(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> dict[str, int]:
    """Scheduled daily job entrypoint for Vercel Schedules / external cron."""
    settings = get_settings()
    if settings.CRON_SECRET and authorization != f"Bearer {settings.CRON_SECRET}":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid cron secret")

    recurring_created = await materialize_recurring_tasks_all_users(db)
    contests_synced = await refresh_upcoming_contests(db)
    reminders_sent = await dispatch_goal_reminders(db)

    due_ids = await _get_verified_account_ids(only_stale=True)
    synced_accounts = 0
    for acc_id in due_ids[:10]:
        try:
            if await run_account_sync(acc_id, force=True):
                synced_accounts += 1
        except Exception:  # noqa: BLE001
            continue

    return {
        "recurring_created": recurring_created,
        "contests_synced": contests_synced,
        "reminders_sent": reminders_sent,
        "accounts_synced": synced_accounts,
    }
