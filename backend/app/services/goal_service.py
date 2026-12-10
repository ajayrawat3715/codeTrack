"""Goals progress calculation and Phase 2 email/push reminder service."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from email.message import EmailMessage
import logging
import smtplib

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.tables import (
    DailyActivity,
    Goal,
    PlatformAccount,
    PushSubscription,
    Snapshot,
    User,
)
from app.services.dashboard_service import compute_streaks
from app.services.task_service import user_local_date

logger = logging.getLogger(__name__)


def _period_bounds(goal: Goal, today: date) -> tuple[date, date]:
    start = goal.period_start
    if goal.period_end:
        return start, goal.period_end
    if goal.period == "daily":
        return today, today
    if goal.period == "weekly":
        week_start = today - timedelta(days=today.weekday())
        return max(start, week_start), week_start + timedelta(days=6)
    if goal.period == "monthly":
        month_start = today.replace(day=1)
        return max(start, month_start), today
    return start, today


async def recompute_goals_for_user(db: AsyncSession, user: User) -> list[Goal]:
    """Recalculate progress for active goals from synced snapshots & activity."""
    goals = list(
        (
            await db.execute(
                select(Goal)
                .where(Goal.user_id == user.id)
                .order_by(Goal.created_at.desc())
            )
        ).scalars()
    )
    if not goals:
        return []

    accounts = list(
        (
            await db.execute(
                select(PlatformAccount).where(PlatformAccount.user_id == user.id)
            )
        ).scalars()
    )
    today = user_local_date(user.timezone)

    changed = False
    for goal in goals:
        if goal.status == "archived":
            continue
        matching_accounts = [
            a for a in accounts if goal.platform is None or a.platform == goal.platform
        ]
        account_ids = [a.id for a in matching_accounts]

        new_progress = 0
        if goal.goal_type == "problems_solved" and account_ids:
            p_start, p_end = _period_bounds(goal, today)
            rows = (
                await db.execute(
                    select(DailyActivity.solved_count).where(
                        DailyActivity.account_id.in_(account_ids),
                        DailyActivity.activity_date >= p_start,
                        DailyActivity.activity_date <= p_end,
                    )
                )
            ).scalars()
            new_progress = sum(int(c) for c in rows)

        elif goal.goal_type == "rating_target" and account_ids:
            ratings: list[int] = []
            for acc_id in account_ids:
                snap = (
                    await db.execute(
                        select(Snapshot)
                        .where(Snapshot.account_id == acc_id)
                        .order_by(desc(Snapshot.date))
                        .limit(1)
                    )
                ).scalar_one_or_none()
                if snap and snap.rating is not None:
                    ratings.append(snap.rating)
            new_progress = max(ratings) if ratings else 0

        elif goal.goal_type == "streak_days" and account_ids:
            activity_map: dict[date, int] = {}
            rows = (
                await db.execute(
                    select(DailyActivity).where(DailyActivity.account_id.in_(account_ids))
                )
            ).scalars()
            for r in rows:
                activity_map[r.activity_date] = (
                    activity_map.get(r.activity_date, 0) + r.submission_count
                )
            new_progress = compute_streaks(activity_map, today).current_streak

        new_status = "completed" if new_progress >= goal.target else "active"
        if goal.progress != new_progress or goal.status != new_status:
            goal.progress = new_progress
            goal.status = new_status
            changed = True

    if changed:
        await db.commit()
        for g in goals:
            await db.refresh(g)
    return goals


def _send_smtp_email(to_email: str, subject: str, body: str) -> bool:
    settings = get_settings()
    if not settings.SMTP_HOST:
        return False
    msg = EmailMessage()
    msg["From"] = settings.SMTP_FROM
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)
    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as smtp:
        smtp.starttls()
        if settings.SMTP_USER and settings.SMTP_PASSWORD:
            smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        smtp.send_message(msg)
    return True


async def dispatch_goal_reminders(db: AsyncSession) -> int:
    """Send or log reminders for incomplete active goals with reminder_enabled=True."""
    users = list((await db.execute(select(User))).scalars())
    sent_count = 0

    for user in users:
        goals = await recompute_goals_for_user(db, user)
        due = [
            g
            for g in goals
            if g.status == "active" and g.reminder_enabled and g.progress < g.target
        ]
        if not due:
            continue

        summary_lines = [
            f"- {g.title}: {g.progress}/{g.target} ({g.period})" for g in due
        ]
        body = (
            f"Hi {user.display_name},\n\n"
            "Here is your CodeTrack goal reminder:\n"
            + "\n".join(summary_lines)
            + "\n\nKeep the streak alive!"
        )

        for goal in due:
            channel = goal.reminder_channel or "email"
            if channel in ("email", "both"):
                try:
                    delivered = _send_smtp_email(
                        user.email, "CodeTrack Goal Reminder", body
                    )
                    if not delivered:
                        logger.info(
                            "[Dry-run email reminder] to=%s goal=%s (%d/%d)",
                            user.email,
                            goal.title,
                            goal.progress,
                            goal.target,
                        )
                    sent_count += 1
                except Exception:  # noqa: BLE001
                    logger.exception("Failed sending SMTP reminder to %s", user.email)

            if channel in ("push", "both"):
                subs = list(
                    (
                        await db.execute(
                            select(PushSubscription).where(
                                PushSubscription.user_id == user.id
                            )
                        )
                    ).scalars()
                )
                if subs:
                    logger.info(
                        "Queued %d web push reminder(s) for user %s goal=%s",
                        len(subs),
                        user.id,
                        goal.title,
                    )
                    sent_count += len(subs)
    return sent_count
