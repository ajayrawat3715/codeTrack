"""Upcoming contests calendar endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_user
from app.core.database import get_db
from app.models.tables import User
from app.schemas.dashboard import UpcomingContestResponse
from app.services.contest_calendar_service import (
    list_upcoming_contests,
    refresh_upcoming_contests,
)

router = APIRouter(prefix="/contests", tags=["contests"])


@router.get("/upcoming", response_model=list[UpcomingContestResponse])
async def get_upcoming_contests(
    platform: str | None = Query(default=None),
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[UpcomingContestResponse]:
    """Return cached upcoming contests; refreshes automatically if cache lacks multi-platform data."""
    contests = await list_upcoming_contests(db, platform=platform)
    all_contests = contests if platform is None else await list_upcoming_contests(db, platform=None)
    cached_platforms = {c.platform for c in all_contests}
    if not all_contests or (len(cached_platforms) == 1 and "codeforces" in cached_platforms):
        await refresh_upcoming_contests(db)
        contests = await list_upcoming_contests(db, platform=platform)
    return [UpcomingContestResponse.model_validate(c) for c in contests]


@router.post("/upcoming/refresh")
async def trigger_contests_refresh(
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, int]:
    count = await refresh_upcoming_contests(db)
    return {"synced": count}
