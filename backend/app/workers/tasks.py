"""Celery background tasks + local async fallback for refreshing linked accounts."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
import logging

from fastapi import BackgroundTasks
from sqlalchemy import select

from app.adapters.base import RateLimitError, UpstreamUnavailableError
from app.core.config import get_settings
from app.core.database import AsyncSessionLocal
from app.models.tables import PlatformAccount
from app.services.contest_calendar_service import refresh_upcoming_contests
from app.services.contest_reminder_service import dispatch_due_contest_reminders
from app.services.goal_service import dispatch_goal_reminders
from app.services.snapshot_service import sync_platform_account
from app.services.task_service import materialize_recurring_tasks_all_users
from app.workers.celery_app import celery_app
from app.workers.rate_limiter import acquire_platform_slot

logger = logging.getLogger(__name__)


async def run_account_sync(account_id: str, *, force: bool = False) -> bool:
    """Async execution unit shared by Celery workers and local BackgroundTasks."""
    async with AsyncSessionLocal() as db:
        account = (
            await db.execute(select(PlatformAccount).where(PlatformAccount.id == account_id))
        ).scalar_one_or_none()
        if account is None or not account.verified:
            return False

        await acquire_platform_slot(account.platform)
        return await sync_platform_account(db, account, force=force)


async def _get_verified_account_ids(*, only_stale: bool = False) -> list[str]:
    settings = get_settings()
    stale_cutoff = datetime.now(tz=UTC) - timedelta(hours=settings.STALE_AFTER_HOURS)
    async with AsyncSessionLocal() as db:
        stmt = select(PlatformAccount).where(PlatformAccount.verified.is_(True))
        accounts = list((await db.execute(stmt)).scalars())
        if not only_stale:
            return [a.id for a in accounts]
        due_ids: list[str] = []
        for acc in accounts:
            last = acc.last_synced_at
            if last is None:
                due_ids.append(acc.id)
                continue
            if last.tzinfo is None:
                last = last.replace(tzinfo=UTC)
            if last < stale_cutoff:
                due_ids.append(acc.id)
        return due_ids


@celery_app.task(
    name="codetrack.sync_account",
    bind=True,
    autoretry_for=(RateLimitError, UpstreamUnavailableError),
    retry_backoff=True,
    retry_backoff_max=600,
    retry_jitter=True,
    max_retries=4,
)
def sync_account_task(self, account_id: str, force: bool = False) -> bool:
    """Sync one verified platform account with exponential backoff on transient failures."""
    return asyncio.run(run_account_sync(account_id, force=force))


@celery_app.task(name="codetrack.sync_all_verified_accounts")
def sync_all_verified_accounts_task() -> int:
    """Fan out daily snapshots with staggered countdowns to avoid bursting upstream APIs."""
    account_ids = asyncio.run(_get_verified_account_ids(only_stale=False))
    for idx, acc_id in enumerate(account_ids):
        sync_account_task.apply_async(args=[acc_id, True], countdown=idx * 3)
    logger.info("Scheduled daily sync for %d verified accounts", len(account_ids))
    return len(account_ids)


async def _run_midnight_recurring_generation() -> int:
    async with AsyncSessionLocal() as db:
        created = await materialize_recurring_tasks_all_users(db)
        logger.info("Generated %d recurring daily tasks across user timezones", created)
        return created


@celery_app.task(name="codetrack.generate_recurring_daily_tasks")
def generate_recurring_daily_tasks_task() -> int:
    """Hourly job that creates today's recurring tasks when users cross local midnight."""
    return asyncio.run(_run_midnight_recurring_generation())


@celery_app.task(name="codetrack.refresh_upcoming_contests")
def refresh_upcoming_contests_task() -> int:
    async def _run() -> int:
        async with AsyncSessionLocal() as db:
            return await refresh_upcoming_contests(db)

    return asyncio.run(_run())


@celery_app.task(name="codetrack.send_goal_reminders")
def send_goal_reminders_task() -> int:
    async def _run() -> int:
        async with AsyncSessionLocal() as db:
            return await dispatch_goal_reminders(db)

    return asyncio.run(_run())


@celery_app.task(name="codetrack.dispatch_contest_reminders")
def dispatch_contest_reminders_task() -> dict[str, int]:
    async def _run() -> dict[str, int]:
        async with AsyncSessionLocal() as db:
            return await dispatch_due_contest_reminders(db)

    return asyncio.run(_run())


def dispatch_account_sync(
    account_id: str,
    background_tasks: BackgroundTasks | None = None,
    *,
    force: bool = False,
) -> None:
    """Dispatch a sync to Celery if Redis is configured, else run in FastAPI BackgroundTasks."""
    settings = get_settings()
    if settings.REDIS_URL:
        sync_account_task.delay(account_id, force)
        return

    if background_tasks is not None:
        background_tasks.add_task(run_account_sync, account_id, force=force)
    else:
        asyncio.create_task(run_account_sync(account_id, force=force))


async def local_daily_scheduler_loop() -> None:
    """Fallback daily scheduler loop when running locally without Celery Beat + Redis."""
    logger.info("Local fallback daily scheduler started")
    while True:
        try:
            await _run_midnight_recurring_generation()
            due_ids = await _get_verified_account_ids(only_stale=True)
            for acc_id in due_ids:
                try:
                    await run_account_sync(acc_id, force=True)
                except Exception:  # noqa: BLE001
                    logger.warning("Local scheduler failed syncing account %s", acc_id)
                await asyncio.sleep(3.0)
        except asyncio.CancelledError:
            logger.info("Local fallback daily scheduler stopped")
            raise
        except Exception:  # noqa: BLE001
            logger.exception("Error in local daily scheduler loop")

        # Check hourly for stale accounts (>26h since last sync)
        await asyncio.sleep(3600)
