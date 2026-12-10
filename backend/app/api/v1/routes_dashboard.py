"""Dashboard and Phase 2 public profile endpoints (DB-only reads)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_user
from app.core.database import get_db
from app.models.tables import User
from app.schemas.dashboard import DashboardResponse
from app.services.dashboard_service import build_dashboard
from app.services.profile_service import get_student_profile

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard", response_model=DashboardResponse)
async def get_dashboard(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DashboardResponse:
    """Serve aggregated dashboard metrics strictly from database snapshots."""
    return await build_dashboard(db, current_user.id)


@router.get("/public/{public_username}", response_model=DashboardResponse)
async def get_public_profile(
    public_username: str,
    db: AsyncSession = Depends(get_db),
) -> DashboardResponse:
    """Phase 2 public shareable profile endpoint."""
    user = (
        await db.execute(
            select(User).where(
                User.public_username == public_username,
                User.is_public.is_(True),
            )
        )
    ).scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Public profile not found",
        )
    dashboard = await build_dashboard(db, user.id)
    profile = await get_student_profile(db, user)
    if profile.show_on_public_profile and (profile.institution or profile.bio_headline or profile.activities):
        dashboard.student_profile = profile
    return dashboard
