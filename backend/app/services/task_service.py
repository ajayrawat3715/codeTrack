"""Service layer for Daily To-Do templates, recurring generation, streaks, and auto-tracking."""

from __future__ import annotations

from collections import defaultdict
from datetime import UTC, date, datetime, timedelta
import logging
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tables import (
    DailyActivity,
    DailyTask,
    PlatformAccount,
    Snapshot,
    Submission,
    TaskTemplate,
    User,
)
from app.schemas.tasks import CreateTaskRequest, UpdateTaskRequest

logger = logging.getLogger(__name__)

SYSTEM_PRESETS: list[dict[str, object]] = [
    {
        "preset_key": "daily_leetcode",
        "title": "Solve Daily LeetCode Problem",
        "description": "Complete at least 1 LeetCode problem today (auto-tracked on sync).",
        "category": "solve",
        "platform": "leetcode",
        "auto_track_rule": "leetcode_daily_solve",
        "target_count": 1,
    },
    {
        "preset_key": "solve_n_codeforces",
        "title": "Solve 2 Codeforces Problems",
        "description": "Solve N Codeforces problems today (auto-tracked on sync).",
        "category": "solve",
        "platform": "codeforces",
        "auto_track_rule": "codeforces_daily_solve",
        "target_count": 2,
    },
    {
        "preset_key": "daily_atcoder",
        "title": "Solve 1 AtCoder Problem",
        "description": "Solve at least 1 AtCoder problem today (auto-tracked on sync).",
        "category": "solve",
        "platform": "atcoder",
        "auto_track_rule": "atcoder_daily_solve",
        "target_count": 1,
    },
    {
        "preset_key": "daily_codechef",
        "title": "Solve 1 CodeChef Problem",
        "description": "Solve or submit on CodeChef today (auto-tracked on sync).",
        "category": "solve",
        "platform": "codechef",
        "auto_track_rule": "codechef_daily_solve",
        "target_count": 1,
    },
    {
        "preset_key": "upsolve_contest",
        "title": "Upsolve 1 Contest Problem",
        "description": "Revisit a problem you could not solve during a recent contest.",
        "category": "upsolve",
        "platform": None,
        "auto_track_rule": "manual",
        "target_count": 1,
    },
    {
        "preset_key": "revise_topic",
        "title": "Revise a DSA Topic",
        "description": "Review patterns, templates, or notes for a weak algorithm topic.",
        "category": "revise",
        "platform": None,
        "auto_track_rule": "manual",
        "target_count": 1,
    },
    {
        "preset_key": "read_editorial",
        "title": "Read an Editorial",
        "description": "Study the official editorial and complexity analysis of a tough problem.",
        "category": "editorial",
        "platform": None,
        "auto_track_rule": "manual",
        "target_count": 1,
    },
    {
        "preset_key": "join_contest",
        "title": "Join an Upcoming Contest",
        "description": "Participate live in a scheduled Codeforces or LeetCode contest.",
        "category": "contest",
        "platform": None,
        "auto_track_rule": "manual",
        "target_count": 1,
    },
]


def get_zoneinfo(tz_name: str | None) -> ZoneInfo:
    """Resolve an IANA timezone string safely, falling back to UTC."""
    if not tz_name:
        return ZoneInfo("UTC")
    try:
        return ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        return ZoneInfo("UTC")


def user_local_date(tz_name: str | None, now_utc: datetime | None = None) -> date:
    """Return the current calendar date in the user's configured timezone."""
    ref = now_utc or datetime.now(tz=UTC)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=UTC)
    return ref.astimezone(get_zoneinfo(tz_name)).date()


async def ensure_system_presets(db: AsyncSession) -> None:
    """Idempotently seed the 6 built-in task presets."""
    existing_keys = set(
        (
            await db.execute(
                select(TaskTemplate.preset_key).where(TaskTemplate.is_system_preset.is_(True))
            )
        ).scalars()
    )
    created = False
    for preset in SYSTEM_PRESETS:
        if preset["preset_key"] in existing_keys:
            continue
        db.add(
            TaskTemplate(
                user_id=None,
                preset_key=str(preset["preset_key"]),
                title=str(preset["title"]),
                description=str(preset["description"]),
                category=str(preset["category"]),
                platform=preset["platform"],  # type: ignore[arg-type]
                auto_track_rule=str(preset["auto_track_rule"]),
                target_count=int(preset["target_count"]),  # type: ignore[arg-type]
                is_system_preset=True,
                is_active=True,
            )
        )
        created = True
    if created:
        await db.commit()


async def list_templates_for_user(db: AsyncSession, user: User) -> list[TaskTemplate]:
    """Return system presets followed by the user's active recurring templates."""
    await ensure_system_presets(db)
    stmt = (
        select(TaskTemplate)
        .where(
            TaskTemplate.is_active.is_(True),
            (TaskTemplate.is_system_preset.is_(True)) | (TaskTemplate.user_id == user.id),
        )
        .order_by(TaskTemplate.is_system_preset.desc(), TaskTemplate.created_at.asc())
    )
    return list((await db.execute(stmt)).scalars())


async def count_platform_solves_for_local_date(
    db: AsyncSession,
    user: User,
    platform: str,
    target_date: date,
) -> int:
    """Count distinct problems solved on `platform` on `target_date` in `user.timezone`."""
    account = (
        await db.execute(
            select(PlatformAccount).where(
                PlatformAccount.user_id == user.id,
                PlatformAccount.platform == platform,
            )
        )
    ).scalar_one_or_none()
    if account is None:
        return 0

    tz = get_zoneinfo(user.timezone)
    subs = list(
        (
            await db.execute(
                select(Submission).where(Submission.account_id == account.id)
            )
        ).scalars()
    )
    distinct_today: set[str] = set()
    for sub in subs:
        solved_at = sub.solved_at
        if solved_at.tzinfo is None:
            solved_at = solved_at.replace(tzinfo=UTC)
        if solved_at.astimezone(tz).date() == target_date:
            distinct_today.add(sub.problem_id)

    solves = len(distinct_today)

    # Fallback delta for platforms without full per-problem timestamps (LeetCode >20 or CodeChef)
    if platform in ("leetcode", "codechef"):
        snaps = list(
            (
                await db.execute(
                    select(Snapshot)
                    .where(
                        Snapshot.account_id == account.id,
                        Snapshot.date <= target_date,
                    )
                    .order_by(Snapshot.date.desc())
                    .limit(2)
                )
            ).scalars()
        )
        if len(snaps) == 2 and snaps[0].date == target_date:
            delta = max(0, snaps[0].solved_count - snaps[1].solved_count)
            solves = max(solves, delta)

    if platform == "codechef" and solves == 0:
        day_row = (
            await db.execute(
                select(DailyActivity).where(
                    DailyActivity.account_id == account.id,
                    DailyActivity.activity_date == target_date,
                )
            )
        ).scalar_one_or_none()
        if day_row is not None:
            solves = max(solves, day_row.solved_count)

    return solves


async def apply_auto_tracking_for_user(
    db: AsyncSession,
    user: User,
    platform: str,
    target_date: date | None = None,
) -> int:
    """Update progress and auto-complete matching daily tasks when new solves are found."""
    local_day = target_date or user_local_date(user.timezone)
    rule = f"{platform}_daily_solve"

    tasks = list(
        (
            await db.execute(
                select(DailyTask).where(
                    DailyTask.user_id == user.id,
                    DailyTask.task_date == local_day,
                    DailyTask.deleted_at.is_(None),
                    DailyTask.auto_track_rule == rule,
                )
            )
        ).scalars()
    )
    if not tasks:
        return 0

    today_solves = await count_platform_solves_for_local_date(db, user, platform, local_day)
    if today_solves <= 0:
        return 0

    updated_count = 0
    now = datetime.now(tz=UTC)
    for task in tasks:
        new_progress = max(task.progress_count, today_solves)
        changed = False
        if new_progress != task.progress_count:
            task.progress_count = new_progress
            changed = True
        if task.progress_count >= task.target_count and not task.completed:
            task.completed = True
            task.completed_at = now
            task.auto_completed = True
            changed = True
        if changed:
            updated_count += 1

    if updated_count > 0:
        await db.commit()
    return updated_count


async def ensure_recurring_tasks_for_user(
    db: AsyncSession,
    user: User,
    target_date: date | None = None,
) -> int:
    """Materialize active recurring templates for `target_date` idempotently.

    Respects soft-deleted rows: if a user deleted today's instance (`deleted_at IS NOT NULL`),
    the existing `(user_id, template_id, task_date)` row prevents recreation today.
    """
    local_day = target_date or user_local_date(user.timezone)
    templates = list(
        (
            await db.execute(
                select(TaskTemplate).where(
                    TaskTemplate.user_id == user.id,
                    TaskTemplate.is_system_preset.is_(False),
                    TaskTemplate.is_active.is_(True),
                )
            )
        ).scalars()
    )
    if not templates:
        return 0

    existing_template_ids = set(
        (
            await db.execute(
                select(DailyTask.template_id).where(
                    DailyTask.user_id == user.id,
                    DailyTask.task_date == local_day,
                    DailyTask.template_id.is_not(None),
                )
            )
        ).scalars()
    )

    created_tasks: list[DailyTask] = []
    for tmpl in templates:
        if tmpl.id in existing_template_ids:
            continue
        task = DailyTask(
            user_id=user.id,
            template_id=tmpl.id,
            task_date=local_day,
            title=tmpl.title,
            category=tmpl.category,
            platform=tmpl.platform,
            auto_track_rule=tmpl.auto_track_rule,
            target_count=tmpl.target_count,
            progress_count=0,
            is_recurring=True,
            completed=False,
        )
        db.add(task)
        created_tasks.append(task)

    if not created_tasks:
        return 0

    await db.commit()

    # Apply any solves already recorded today (e.g. if user solved earlier before midnight sync)
    for platform in ("leetcode", "codeforces", "atcoder", "codechef"):
        await apply_auto_tracking_for_user(db, user, platform, local_day)

    return len(created_tasks)


async def materialize_recurring_tasks_all_users(db: AsyncSession) -> int:
    """Run across all users to create recurring tasks for each user's current local date."""
    users = list((await db.execute(select(User))).scalars())
    total_created = 0
    for user in users:
        total_created += await ensure_recurring_tasks_for_user(db, user)
    return total_created


async def compute_daily_task_streak(db: AsyncSession, user: User) -> int:
    """Compute consecutive days where all active tasks for that day were completed."""
    today_local = user_local_date(user.timezone)
    rows = (
        await db.execute(
            select(DailyTask.task_date, DailyTask.completed).where(
                DailyTask.user_id == user.id,
                DailyTask.deleted_at.is_(None),
                DailyTask.task_date <= today_local,
            )
        )
    ).all()

    if not rows:
        return 0

    day_totals: dict[date, list[int]] = defaultdict(lambda: [0, 0])
    for task_day, completed in rows:
        day_totals[task_day][0] += 1
        if completed:
            day_totals[task_day][1] += 1

    fully_done_days = {
        day for day, (total, done) in day_totals.items() if total > 0 and done == total
    }

    cursor = today_local if today_local in fully_done_days else (today_local - timedelta(days=1))
    streak = 0
    while cursor in fully_done_days:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


async def get_daily_tasks(
    db: AsyncSession,
    user: User,
    requested_date: date | None = None,
) -> tuple[date, list[DailyTask], int]:
    """Return (resolved_local_date, active_tasks, daily_streak)."""
    today_local = user_local_date(user.timezone)
    target_date = requested_date or today_local

    # Only auto-materialize recurring tasks for today or future dates (never backfill deleted past days)
    if target_date >= today_local:
        await ensure_recurring_tasks_for_user(db, user, target_date)

    tasks = list(
        (
            await db.execute(
                select(DailyTask)
                .where(
                    DailyTask.user_id == user.id,
                    DailyTask.task_date == target_date,
                    DailyTask.deleted_at.is_(None),
                )
                .order_by(DailyTask.completed.asc(), DailyTask.created_at.asc())
            )
        ).scalars()
    )
    streak = await compute_daily_task_streak(db, user)
    return target_date, tasks, streak


async def create_daily_task(
    db: AsyncSession,
    user: User,
    payload: CreateTaskRequest,
) -> DailyTask:
    """Create a one-time or recurring daily task from a preset or custom title."""
    await ensure_system_presets(db)
    target_date = payload.task_date or user_local_date(user.timezone)

    preset: TaskTemplate | None = None
    if payload.template_id:
        preset = (
            await db.execute(
                select(TaskTemplate).where(
                    TaskTemplate.id == payload.template_id,
                    (TaskTemplate.is_system_preset.is_(True)) | (TaskTemplate.user_id == user.id),
                )
            )
        ).scalar_one_or_none()
        if preset is None:
            raise LookupError("Task template not found")
    elif payload.preset_key:
        preset = (
            await db.execute(
                select(TaskTemplate).where(
                    TaskTemplate.preset_key == payload.preset_key,
                    TaskTemplate.is_system_preset.is_(True),
                )
            )
        ).scalar_one_or_none()
        if preset is None:
            raise LookupError("Preset template not found")

    title = payload.title or (preset.title if preset else None)
    if not title:
        raise ValueError("Task title is required when no template is selected")

    category = payload.category or (preset.category if preset else "custom")
    platform = payload.platform if payload.platform is not None else (preset.platform if preset else None)
    auto_track_rule = payload.auto_track_rule or (
        preset.auto_track_rule if preset else "manual"
    )
    target_count = payload.target_count if payload.target_count else (
        preset.target_count if preset else 1
    )
    if (
        preset
        and preset.preset_key == "solve_n_codeforces"
        and payload.title is None
    ):
        title = f"Solve {target_count} Codeforces Problem{'s' if target_count > 1 else ''}"

    template_id: str | None = None
    if payload.is_recurring:
        # Prevent duplicate active recurring template for the same user
        dup_tmpl = (
            await db.execute(
                select(TaskTemplate).where(
                    TaskTemplate.user_id == user.id,
                    TaskTemplate.is_system_preset.is_(False),
                    TaskTemplate.is_active.is_(True),
                    func.lower(TaskTemplate.title) == title.lower(),
                )
            )
        ).scalar_one_or_none()
        if dup_tmpl is not None:
            raise ValueError(f"A recurring task named '{title}' already exists.")

        user_tmpl = TaskTemplate(
            user_id=user.id,
            preset_key=preset.preset_key if preset else None,
            title=title,
            category=category,
            platform=platform,
            auto_track_rule=auto_track_rule,
            target_count=target_count,
            is_system_preset=False,
            is_active=True,
        )
        db.add(user_tmpl)
        await db.flush()
        template_id = user_tmpl.id
    else:
        # Prevent duplicate active one-time task with same title on target_date
        dup_task = (
            await db.execute(
                select(DailyTask).where(
                    DailyTask.user_id == user.id,
                    DailyTask.task_date == target_date,
                    DailyTask.template_id.is_(None),
                    DailyTask.deleted_at.is_(None),
                    func.lower(DailyTask.title) == title.lower(),
                )
            )
        ).scalar_one_or_none()
        if dup_task is not None:
            raise ValueError(f"Task '{title}' already exists for {target_date}.")

    task = DailyTask(
        user_id=user.id,
        template_id=template_id,
        task_date=target_date,
        title=title,
        category=category,
        platform=platform,
        auto_track_rule=auto_track_rule,
        target_count=target_count,
        progress_count=0,
        is_recurring=payload.is_recurring,
        completed=False,
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)

    # Immediately reflect today's already-synced solves if this task is auto-tracked
    rule_to_platform = {
        "leetcode_daily_solve": "leetcode",
        "codeforces_daily_solve": "codeforces",
        "atcoder_daily_solve": "atcoder",
        "codechef_daily_solve": "codechef",
    }
    if auto_track_rule in rule_to_platform:
        await apply_auto_tracking_for_user(db, user, rule_to_platform[auto_track_rule], target_date)
        await db.refresh(task)

    return task


async def update_daily_task(
    db: AsyncSession,
    user: User,
    task_id: str,
    payload: UpdateTaskRequest,
) -> DailyTask:
    task = (
        await db.execute(
            select(DailyTask).where(
                DailyTask.id == task_id,
                DailyTask.user_id == user.id,
                DailyTask.deleted_at.is_(None),
            )
        )
    ).scalar_one_or_none()
    if task is None:
        raise LookupError("Task not found")

    if payload.title is not None:
        task.title = payload.title
    if payload.target_count is not None:
        task.target_count = payload.target_count
    if payload.progress_count is not None:
        task.progress_count = payload.progress_count

    now = datetime.now(tz=UTC)
    if payload.completed is True:
        task.completed = True
        task.completed_at = now
        task.auto_completed = False
        if task.progress_count < task.target_count:
            task.progress_count = task.target_count
    elif payload.completed is False:
        task.completed = False
        task.completed_at = None
        task.auto_completed = False
        if payload.progress_count is None and task.progress_count >= task.target_count:
            task.progress_count = max(0, task.target_count - 1)
    elif payload.progress_count is not None or payload.target_count is not None:
        if task.progress_count >= task.target_count:
            task.completed = True
            task.completed_at = task.completed_at or now
        else:
            task.completed = False
            task.completed_at = None

    await db.commit()
    await db.refresh(task)
    return task


async def delete_daily_task(
    db: AsyncSession,
    user: User,
    task_id: str,
    scope: str = "instance",
) -> None:
    """Soft-delete a task instance, and optionally archive its recurring template series."""
    task = (
        await db.execute(
            select(DailyTask).where(
                DailyTask.id == task_id,
                DailyTask.user_id == user.id,
                DailyTask.deleted_at.is_(None),
            )
        )
    ).scalar_one_or_none()
    if task is None:
        raise LookupError("Task not found")

    now = datetime.now(tz=UTC)
    task.deleted_at = now

    if scope == "series" and task.template_id:
        tmpl = (
            await db.execute(
                select(TaskTemplate).where(
                    TaskTemplate.id == task.template_id,
                    TaskTemplate.user_id == user.id,
                )
            )
        ).scalar_one_or_none()
        if tmpl is not None:
            tmpl.is_active = False
            tmpl.archived_at = now

    await db.commit()
