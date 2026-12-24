"""Upcoming contests calendar endpoints."""

from __future__ import annotations

import hmac

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.models.tables import User
from app.schemas.dashboard import (
    ContestRemindToggleRequest,
    ContestRemindToggleResponse,
    ContestReminderPreferenceResponse,
    ContestReminderPreferenceUpdateRequest,
    ContestReminderTestResponse,
    UpcomingContestResponse,
)
from app.services.contest_calendar_service import (
    list_upcoming_contests,
    refresh_upcoming_contests,
)
from app.services.contest_reminder_service import (
    dispatch_due_contest_reminders,
    get_or_create_preferences,
    list_user_reminder_map,
    send_test_contest_reminder,
    toggle_contest_reminder,
    update_preferences,
)
from app.services.email_service import is_email_configured, supports_provider_scheduling

router = APIRouter(prefix="/contests", tags=["contests"])


@router.get("/upcoming", response_model=list[UpcomingContestResponse])
async def get_upcoming_contests(
    platform: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[UpcomingContestResponse]:
    """Return cached upcoming contests; refreshes automatically if cache lacks multi-platform data."""
    contests = await list_upcoming_contests(db, platform=platform)
    all_contests = contests if platform is None else await list_upcoming_contests(db, platform=None)
    cached_platforms = {c.platform for c in all_contests}
    if not all_contests or (len(cached_platforms) == 1 and "codeforces" in cached_platforms):
        await refresh_upcoming_contests(db)
        contests = await list_upcoming_contests(db, platform=platform)

    rem_map = await list_user_reminder_map(db, current_user.id)
    results: list[UpcomingContestResponse] = []
    for c in contests:
        item = UpcomingContestResponse.model_validate(c)
        rem = rem_map.get(c.external_id)
        if rem is not None:
            item.reminder_active = True
            item.reminder_status = rem.status
            item.reminder_lead_minutes = rem.lead_minutes
        results.append(item)
    return results


@router.post("/upcoming/refresh")
async def trigger_contests_refresh(
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, int]:
    count = await refresh_upcoming_contests(db)
    return {"synced": count}


@router.get("/reminders/preferences", response_model=ContestReminderPreferenceResponse)
async def get_contest_reminder_preferences(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ContestReminderPreferenceResponse:
    pref = await get_or_create_preferences(db, current_user)
    return ContestReminderPreferenceResponse(
        enabled=pref.enabled,
        lead_minutes=pref.lead_minutes,
        platforms=list(pref.platforms),
        auto_remind_all=pref.auto_remind_all,
        registered_email=current_user.email,
        email_configured=is_email_configured(),
        supports_exact_scheduling=supports_provider_scheduling(),
    )


@router.put("/reminders/preferences", response_model=ContestReminderPreferenceResponse)
async def put_contest_reminder_preferences(
    payload: ContestReminderPreferenceUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ContestReminderPreferenceResponse:
    try:
        pref = await update_preferences(
            db,
            current_user,
            enabled=payload.enabled,
            lead_minutes=payload.lead_minutes,
            platforms=list(payload.platforms),
            auto_remind_all=payload.auto_remind_all,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return ContestReminderPreferenceResponse(
        enabled=pref.enabled,
        lead_minutes=pref.lead_minutes,
        platforms=list(pref.platforms),
        auto_remind_all=pref.auto_remind_all,
        registered_email=current_user.email,
        email_configured=is_email_configured(),
        supports_exact_scheduling=supports_provider_scheduling(),
    )


@router.post("/{external_id}/remind", response_model=ContestRemindToggleResponse)
async def toggle_single_contest_reminder(
    external_id: str,
    payload: ContestRemindToggleRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ContestRemindToggleResponse:
    try:
        rem = await toggle_contest_reminder(
            db,
            current_user,
            external_id,
            subscribe=payload.subscribe,
            lead_minutes=payload.lead_minutes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    if rem is None or rem.status == "cancelled":
        return ContestRemindToggleResponse(
            external_id=external_id,
            reminder_active=False,
            status=rem.status if rem else "cancelled",
        )
    return ContestRemindToggleResponse(
        external_id=external_id,
        reminder_active=True,
        status=rem.status,
        lead_minutes=rem.lead_minutes,
        scheduled_for=rem.scheduled_for,
    )


@router.post("/reminders/test", response_model=ContestReminderTestResponse)
async def test_contest_reminder_email(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ContestReminderTestResponse:
    sent, message = await send_test_contest_reminder(db, current_user)
    return ContestReminderTestResponse(
        sent=sent,
        email=current_user.email,
        message=message,
    )


@router.post("/reminders/dispatch")
async def dispatch_contest_reminders_cron(
    authorization: str | None = Header(default=None),
    x_cron_secret: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> dict[str, int]:
    """Trigger due contest reminder emails (protected by CRON_SECRET)."""
    secret = (get_settings().CRON_SECRET or "").strip()
    if not secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="CRON_SECRET is not configured on the server",
        )
    bearer = ""
    if authorization and authorization.lower().startswith("bearer "):
        bearer = authorization[7:].strip()
    provided = x_cron_secret.strip() if x_cron_secret else bearer
    if not provided or not hmac.compare_digest(provided, secret):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid cron secret")

    return await dispatch_due_contest_reminders(db)
