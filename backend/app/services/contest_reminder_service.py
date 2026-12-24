"""Contest email reminder scheduling, preferences, and dispatch service."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import html
import logging
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tables import (
    ContestReminder,
    ContestReminderPreference,
    UpcomingContest,
    User,
)
from app.services.email_service import (
    cancel_scheduled_email,
    is_email_configured,
    send_email,
    supports_provider_scheduling,
)

logger = logging.getLogger(__name__)

ALLOWED_PLATFORMS = ("codeforces", "leetcode", "atcoder", "codechef")
ALLOWED_LEAD_MINUTES = (30, 60)


def _as_utc(dt: datetime) -> datetime:
    return dt.astimezone(UTC) if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


def _normalize_platforms(platforms: list[str] | None) -> list[str]:
    if not platforms:
        return list(ALLOWED_PLATFORMS)
    cleaned = [p.strip().lower() for p in platforms if p and p.strip().lower() in ALLOWED_PLATFORMS]
    return list(dict.fromkeys(cleaned)) or list(ALLOWED_PLATFORMS)


def _format_contest_email(
    user: User,
    contest_name: str,
    platform: str,
    contest_url: str,
    start_time: datetime,
    lead_minutes: int,
) -> tuple[str, str, str]:
    start_utc = _as_utc(start_time)
    try:
        tz = ZoneInfo(user.timezone or "UTC")
    except Exception:  # noqa: BLE001
        tz = UTC
    local_start = start_utc.astimezone(tz)
    tz_label = local_start.tzname() or user.timezone or "UTC"
    start_str = local_start.strftime(f"%a, %d %b %Y at %I:%M %p {tz_label}")

    subject = f"[CodeTrack] {contest_name} starts in {lead_minutes} min"
    text_body = (
        f"Hi {user.display_name},\n\n"
        f"Heads up! {contest_name} ({platform.title()}) starts in ~{lead_minutes} minutes.\n\n"
        f"Start time: {start_str}\n"
        f"Contest link: {contest_url}\n\n"
        "Good luck & keep your streak going!\n"
        "— CodeTrack"
    )
    safe_name = html.escape(contest_name)
    safe_platform = html.escape(platform.title())
    safe_url = html.escape(contest_url, quote=True)
    safe_start = html.escape(start_str)
    safe_user = html.escape(user.display_name)
    html_body = (
        "<div style=\"font-family:Inter,system-ui,sans-serif;max-width:560px;margin:0 auto;padding:20px;"
        "background:#0f172a;color:#e2e8f0;border-radius:14px;border:1px solid #334155;\">"
        f"<p style=\"margin:0 0 8px;color:#818cf8;font-size:12px;font-weight:700;letter-spacing:0.06em;\">"
        f"CODETRACK CONTEST REMINDER · {safe_platform.upper()}</p>"
        f"<h2 style=\"margin:0 0 12px;color:#ffffff;font-size:20px;\">{safe_name}</h2>"
        f"<p style=\"margin:0 0 14px;font-size:14px;line-height:1.5;\">Hi {safe_user}, your contest starts in about "
        f"<strong>{lead_minutes} minutes</strong>.</p>"
        f"<p style=\"margin:0 0 18px;font-size:13px;color:#cbd5e1;\"><strong>Start:</strong> {safe_start}</p>"
        f"<a href=\"{safe_url}\" style=\"display:inline-block;padding:10px 18px;background:#4f46e5;color:#ffffff;"
        "text-decoration:none;border-radius:10px;font-weight:600;font-size:13px;\">Open Contest</a>"
        "</div>"
    )
    return subject, text_body, html_body


async def get_or_create_preferences(
    db: AsyncSession,
    user: User,
) -> ContestReminderPreference:
    pref = (
        await db.execute(
            select(ContestReminderPreference).where(ContestReminderPreference.user_id == user.id)
        )
    ).scalar_one_or_none()
    if pref is None:
        pref = ContestReminderPreference(
            user_id=user.id,
            enabled=False,
            lead_minutes=30,
            platforms=list(ALLOWED_PLATFORMS),
            auto_remind_all=True,
        )
        db.add(pref)
        await db.commit()
        await db.refresh(pref)
    return pref


async def _schedule_or_send_single_reminder(
    user: User,
    reminder: ContestReminder,
    now: datetime,
) -> None:
    """If provider scheduling (Resend scheduled_at) is available or reminder is due now, act immediately."""
    start_dt = _as_utc(reminder.start_time)
    sched_dt = _as_utc(reminder.scheduled_for)
    if start_dt <= now - timedelta(minutes=5):
        return

    subject, text_body, html_body = _format_contest_email(
        user,
        reminder.contest_name,
        reminder.platform,
        reminder.contest_url,
        start_dt,
        reminder.lead_minutes,
    )

    # Provider-native scheduling (Resend scheduled_at) hits the exact 30m/60m mark up to 30d ahead.
    if supports_provider_scheduling() and sched_dt > now + timedelta(seconds=60):
        if sched_dt <= now + timedelta(days=30):
            ok, msg_id, err = await send_email(
                user.email,
                subject,
                text_body,
                html_body=html_body,
                scheduled_at=sched_dt,
            )
            if ok:
                reminder.status = "scheduled"
                reminder.provider_email_id = msg_id
                reminder.last_error = None
            else:
                reminder.last_error = err
        return

    # Immediate send if already inside the reminder window and email is configured
    if sched_dt <= now and is_email_configured():
        ok, msg_id, err = await send_email(
            user.email,
            subject,
            text_body,
            html_body=html_body,
        )
        if ok:
            reminder.status = "sent"
            reminder.sent_at = now
            reminder.provider_email_id = msg_id
            reminder.last_error = None
        else:
            reminder.status = "failed"
            reminder.last_error = err


async def sync_auto_reminders_for_user(
    db: AsyncSession,
    user: User,
    pref: ContestReminderPreference,
    now: datetime | None = None,
) -> int:
    """Materialize ContestReminder rows for upcoming contests matching user's enabled preference."""
    if not pref.enabled or not pref.auto_remind_all:
        return 0

    cur = now or datetime.now(tz=UTC)
    allowed = set(_normalize_platforms(pref.platforms))
    contests = list(
        (
            await db.execute(
                select(UpcomingContest)
                .where(UpcomingContest.start_time > cur)
                .order_by(UpcomingContest.start_time.asc())
            )
        ).scalars()
    )
    existing_map = {
        r.contest_external_id: r
        for r in (
            await db.execute(select(ContestReminder).where(ContestReminder.user_id == user.id))
        ).scalars()
    }

    touched = 0
    for c in contests:
        if c.platform.lower() not in allowed:
            continue
        start_dt = _as_utc(c.start_time)
        sched_dt = start_dt - timedelta(minutes=pref.lead_minutes)
        row = existing_map.get(c.external_id)
        if row is None:
            row = ContestReminder(
                user_id=user.id,
                contest_external_id=c.external_id,
                contest_name=c.name,
                platform=c.platform,
                contest_url=c.url,
                start_time=start_dt,
                lead_minutes=pref.lead_minutes,
                status="pending",
                source="auto",
                scheduled_for=sched_dt,
            )
            db.add(row)
            existing_map[c.external_id] = row
            await _schedule_or_send_single_reminder(user, row, cur)
            touched += 1
        elif row.status in ("pending", "scheduled") and row.source == "auto" and row.lead_minutes != pref.lead_minutes:
            if row.provider_email_id:
                await cancel_scheduled_email(row.provider_email_id)
                row.provider_email_id = None
            row.lead_minutes = pref.lead_minutes
            row.scheduled_for = sched_dt
            row.status = "pending"
            await _schedule_or_send_single_reminder(user, row, cur)
            touched += 1

    if touched > 0:
        await db.commit()
    return touched


async def update_preferences(
    db: AsyncSession,
    user: User,
    *,
    enabled: bool,
    lead_minutes: int,
    platforms: list[str] | None,
    auto_remind_all: bool,
) -> ContestReminderPreference:
    if lead_minutes not in ALLOWED_LEAD_MINUTES:
        raise ValueError("lead_minutes must be 30 or 60")

    pref = await get_or_create_preferences(db, user)
    pref.enabled = enabled
    pref.lead_minutes = lead_minutes
    pref.platforms = _normalize_platforms(platforms)
    pref.auto_remind_all = auto_remind_all

    if not enabled:
        active_auto = list(
            (
                await db.execute(
                    select(ContestReminder).where(
                        ContestReminder.user_id == user.id,
                        ContestReminder.source == "auto",
                        ContestReminder.status.in_(["pending", "scheduled"]),
                    )
                )
            ).scalars()
        )
        for row in active_auto:
            await cancel_scheduled_email(row.provider_email_id)
            row.provider_email_id = None
            row.status = "cancelled"

    await db.commit()
    await db.refresh(pref)

    if enabled and auto_remind_all:
        await sync_auto_reminders_for_user(db, user, pref)

    return pref


async def toggle_contest_reminder(
    db: AsyncSession,
    user: User,
    external_id: str,
    *,
    subscribe: bool,
    lead_minutes: int | None = None,
) -> ContestReminder | None:
    contest = (
        await db.execute(select(UpcomingContest).where(UpcomingContest.external_id == external_id))
    ).scalar_one_or_none()
    if contest is None:
        raise ValueError("Upcoming contest not found")

    now = datetime.now(tz=UTC)
    existing = (
        await db.execute(
            select(ContestReminder).where(
                ContestReminder.user_id == user.id,
                ContestReminder.contest_external_id == external_id,
            )
        )
    ).scalar_one_or_none()

    if not subscribe:
        if existing is not None:
            await cancel_scheduled_email(existing.provider_email_id)
            existing.provider_email_id = None
            existing.status = "cancelled"
            await db.commit()
            await db.refresh(existing)
        return existing

    pref = await get_or_create_preferences(db, user)
    lead = lead_minutes if lead_minutes in ALLOWED_LEAD_MINUTES else pref.lead_minutes
    start_dt = _as_utc(contest.start_time)
    sched_dt = start_dt - timedelta(minutes=lead)

    if existing is None:
        existing = ContestReminder(
            user_id=user.id,
            contest_external_id=contest.external_id,
            contest_name=contest.name,
            platform=contest.platform,
            contest_url=contest.url,
            start_time=start_dt,
            lead_minutes=lead,
            status="pending",
            source="manual",
            scheduled_for=sched_dt,
        )
        db.add(existing)
    else:
        if existing.provider_email_id:
            await cancel_scheduled_email(existing.provider_email_id)
            existing.provider_email_id = None
        existing.contest_name = contest.name
        existing.platform = contest.platform
        existing.contest_url = contest.url
        existing.start_time = start_dt
        existing.lead_minutes = lead
        existing.scheduled_for = sched_dt
        existing.source = "manual"
        existing.status = "pending"
        existing.last_error = None

    await _schedule_or_send_single_reminder(user, existing, now)
    await db.commit()
    await db.refresh(existing)
    return existing


async def list_user_reminder_map(
    db: AsyncSession,
    user_id: str,
) -> dict[str, ContestReminder]:
    rows = (
        await db.execute(
            select(ContestReminder).where(
                ContestReminder.user_id == user_id,
                ContestReminder.status.in_(["pending", "scheduled", "sent"]),
            )
        )
    ).scalars()
    return {r.contest_external_id: r for r in rows}


async def dispatch_due_contest_reminders(
    db: AsyncSession,
    now: datetime | None = None,
) -> dict[str, int]:
    """Create missing auto-reminders and send all due contest reminder emails."""
    cur = now or datetime.now(tz=UTC)

    # 1. Ensure auto-reminders exist for users with auto_remind_all enabled
    prefs = list(
        (
            await db.execute(
                select(ContestReminderPreference).where(
                    ContestReminderPreference.enabled.is_(True),
                    ContestReminderPreference.auto_remind_all.is_(True),
                )
            )
        ).scalars()
    )
    if prefs:
        user_ids = [p.user_id for p in prefs]
        users_by_id = {
            u.id: u
            for u in (await db.execute(select(User).where(User.id.in_(user_ids)))).scalars()
        }
        for pref in prefs:
            u = users_by_id.get(pref.user_id)
            if u is not None:
                await sync_auto_reminders_for_user(db, u, pref, now=cur)

    # 2. Send all due pending reminders (scheduled_for <= cur and contest not long past)
    due_rows = list(
        (
            await db.execute(
                select(ContestReminder).where(
                    ContestReminder.status == "pending",
                    ContestReminder.scheduled_for <= cur,
                    ContestReminder.start_time > cur - timedelta(minutes=5),
                )
            )
        ).scalars()
    )

    stats = {"processed": len(due_rows), "sent": 0, "dry_run": 0, "failed": 0}
    if not due_rows:
        return stats

    due_user_ids = list({r.user_id for r in due_rows})
    due_users = {
        u.id: u
        for u in (await db.execute(select(User).where(User.id.in_(due_user_ids)))).scalars()
    }

    configured = is_email_configured()
    for row in due_rows:
        user = due_users.get(row.user_id)
        if user is None:
            row.status = "cancelled"
            continue

        subject, text_body, html_body = _format_contest_email(
            user,
            row.contest_name,
            row.platform,
            row.contest_url,
            _as_utc(row.start_time),
            row.lead_minutes,
        )
        ok, msg_id, err = await send_email(
            user.email,
            subject,
            text_body,
            html_body=html_body,
        )
        if ok:
            row.status = "sent"
            row.sent_at = cur
            row.provider_email_id = msg_id
            row.last_error = None
            stats["sent"] += 1
        elif not configured:
            row.last_error = err
            stats["dry_run"] += 1
        else:
            row.status = "failed"
            row.last_error = err
            stats["failed"] += 1

    await db.commit()
    return stats


async def send_test_contest_reminder(db: AsyncSession, user: User) -> tuple[bool, str]:
    """Send an immediate sample contest reminder email to `user.email`."""
    pref = await get_or_create_preferences(db, user)
    sample_start = datetime.now(tz=UTC) + timedelta(minutes=pref.lead_minutes)
    subject, text_body, html_body = _format_contest_email(
        user,
        "CodeTrack Test Contest Reminder",
        "leetcode",
        "https://code-track-zeta.vercel.app/contests",
        sample_start,
        pref.lead_minutes,
    )
    ok, _, err = await send_email(
        user.email,
        subject,
        text_body,
        html_body=html_body,
    )
    if ok:
        return True, f"Test reminder email sent to {user.email}."
    return False, err or "Could not send test email."
