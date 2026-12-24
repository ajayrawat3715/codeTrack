"""Service for persisting normalized platform snapshots idempotently."""

from __future__ import annotations

from datetime import UTC, datetime
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.base import (
    AdapterError,
    ProfileNotFoundError,
    ProfileSnapshotData,
)
from app.adapters.registry import get_adapter
from app.core.config import get_settings
from app.core.redis import cache_get, cache_set
from app.models.tables import (
    Contest,
    DailyActivity,
    PlatformAccount,
    Snapshot,
    Submission,
    User,
)
from app.services.task_service import apply_auto_tracking_for_user

logger = logging.getLogger(__name__)


def _as_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


async def persist_snapshot(
    db: AsyncSession,
    account: PlatformAccount,
    data: ProfileSnapshotData,
) -> Snapshot:
    """Persist a fetched ProfileSnapshotData idempotently for today's date."""
    now = datetime.now(tz=UTC)
    today = now.date()

    # 1. Upsert daily snapshot
    snap_stmt = select(Snapshot).where(
        Snapshot.account_id == account.id,
        Snapshot.date == today,
    )
    snapshot = (await db.execute(snap_stmt)).scalar_one_or_none()
    if snapshot is None:
        snapshot = Snapshot(account_id=account.id, date=today)
        db.add(snapshot)

    snapshot.solved_count = data.solved_count
    snapshot.easy_count = data.difficulty_breakdown.easy
    snapshot.medium_count = data.difficulty_breakdown.medium
    snapshot.hard_count = data.difficulty_breakdown.hard
    snapshot.rating = data.rating
    snapshot.max_rating = data.max_rating
    snapshot.raw_json = data.raw_payload

    # 2. Upsert contests by external_contest_id
    existing_contests = {
        c.external_contest_id: c
        for c in (
            await db.execute(select(Contest).where(Contest.account_id == account.id))
        ).scalars()
    }
    for item in data.contest_history:
        row = existing_contests.get(item.external_contest_id)
        if row is None:
            row = Contest(
                account_id=account.id,
                external_contest_id=item.external_contest_id,
                contest_name=item.contest_name,
                date=item.date,
            )
            db.add(row)
            existing_contests[item.external_contest_id] = row
        row.contest_name = item.contest_name
        row.rank = item.rank
        row.rating_before = item.rating_before
        row.rating_after = item.rating_after
        row.rating_change = item.rating_change
        row.date = item.date

    # 3. Upsert solved submissions by problem_id
    existing_subs = {
        s.problem_id: s
        for s in (
            await db.execute(select(Submission).where(Submission.account_id == account.id))
        ).scalars()
    }
    for sub in data.submissions:
        row = existing_subs.get(sub.problem_id)
        if row is None:
            row = Submission(
                account_id=account.id,
                problem_id=sub.problem_id,
                problem_title=sub.problem_title,
                problem_url=sub.problem_url,
                difficulty=sub.difficulty,
                platform_rating=sub.platform_rating,
                tags=sub.tags,
                solved_at=sub.solved_at,
            )
            db.add(row)
            existing_subs[sub.problem_id] = row
        else:
            row.problem_title = sub.problem_title or row.problem_title
            row.problem_url = sub.problem_url or row.problem_url
            if row.difficulty == "unknown" and sub.difficulty != "unknown":
                row.difficulty = sub.difficulty
            if row.platform_rating is None and sub.platform_rating is not None:
                row.platform_rating = sub.platform_rating
            if not row.tags and sub.tags:
                row.tags = sub.tags
            if _as_utc(sub.solved_at) < _as_utc(row.solved_at):
                row.solved_at = sub.solved_at

    # 4. Upsert daily activity points
    existing_days = {
        d.activity_date: d
        for d in (
            await db.execute(select(DailyActivity).where(DailyActivity.account_id == account.id))
        ).scalars()
    }
    for point in data.daily_activity:
        day_row = existing_days.get(point.activity_date)
        if day_row is None:
            day_row = DailyActivity(
                account_id=account.id,
                activity_date=point.activity_date,
                submission_count=point.submission_count,
                solved_count=point.solved_count,
            )
            db.add(day_row)
            existing_days[point.activity_date] = day_row
        else:
            day_row.submission_count = max(day_row.submission_count, point.submission_count)
            day_row.solved_count = max(day_row.solved_count, point.solved_count)

    # 5. Update sync health
    account.sync_status = "ok"
    account.last_synced_at = now
    account.last_attempted_at = now
    account.last_error = None
    account.consecutive_failures = 0

    await db.commit()
    await db.refresh(account)

    owner = (
        await db.execute(select(User).where(User.id == account.user_id))
    ).scalar_one_or_none()
    if owner is not None:
        await apply_auto_tracking_for_user(db, owner, account.platform)

    return snapshot


async def record_sync_failure(
    db: AsyncSession,
    account: PlatformAccount,
    error_message: str,
) -> None:
    """Record a failed sync while preserving previously stored snapshots/data."""
    account_id = account.id
    if not db.is_active:
        await db.rollback()
    target = (
        await db.execute(select(PlatformAccount).where(PlatformAccount.id == account_id))
    ).scalar_one_or_none() or account
    now = datetime.now(tz=UTC)
    target.last_attempted_at = now
    target.last_error = error_message[:500]
    target.consecutive_failures += 1
    target.sync_status = "stale" if target.last_synced_at is not None else "error"
    await db.commit()
    await db.refresh(target)


async def sync_platform_account(
    db: AsyncSession,
    account: PlatformAccount,
    *,
    force: bool = False,
) -> bool:
    """Fetch and persist data for a single verified PlatformAccount.

    Respects cache TTL unless force=True, and gracefully records failures.
    """
    settings = get_settings()
    cache_key = f"codetrack:sync_cache:{account.id}"
    if not force:
        cached = await cache_get(cache_key)
        if cached is not None:
            logger.info("Skipping sync for account %s (cached)", account.id)
            return True

    adapter = get_adapter(account.platform)
    try:
        snapshot_data = await adapter.fetch_profile(account.username)
        await persist_snapshot(db, account, snapshot_data)
        await cache_set(cache_key, "1", ex=settings.SYNC_CACHE_TTL_SECONDS)
        return True
    except ProfileNotFoundError as exc:
        logger.warning("Profile not found during sync for %s/%s: %s", account.platform, account.username, exc)
        await record_sync_failure(db, account, str(exc))
        return False
    except AdapterError as exc:
        logger.warning("Adapter error syncing %s/%s: %s", account.platform, account.username, exc)
        await record_sync_failure(db, account, str(exc))
        raise
    except Exception as exc:  # noqa: BLE001
        logger.exception("Unexpected error syncing %s/%s", account.platform, account.username)
        account_id = account.id
        await db.rollback()
        fresh = (
            await db.execute(select(PlatformAccount).where(PlatformAccount.id == account_id))
        ).scalar_one_or_none() or account
        await record_sync_failure(db, fresh, f"Unexpected sync error: {exc}")
        return False
