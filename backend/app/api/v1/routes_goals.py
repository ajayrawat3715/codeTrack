"""Goals CRUD endpoints (MVP + Phase 2 reminder metadata)."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_user
from app.core.database import get_db
from app.models.tables import Goal, PushSubscription, User
from app.schemas.dashboard import (
    GoalCreateRequest,
    GoalResponse,
    PushSubscriptionRequest,
)
from app.services.goal_service import recompute_goals_for_user

router = APIRouter(prefix="/goals", tags=["goals"])


@router.get("", response_model=list[GoalResponse])
async def list_goals(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[GoalResponse]:
    goals = await recompute_goals_for_user(db, current_user)
    return [GoalResponse.model_validate(g) for g in goals]


@router.post("", response_model=GoalResponse, status_code=status.HTTP_201_CREATED)
async def create_goal(
    payload: GoalCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> GoalResponse:
    goal = Goal(
        user_id=current_user.id,
        title=payload.title,
        goal_type=payload.goal_type,
        platform=payload.platform,
        target=payload.target,
        period=payload.period,
        period_start=payload.period_start or datetime.now(tz=UTC).date(),
        period_end=payload.period_end,
        reminder_enabled=payload.reminder_enabled,
        reminder_channel=payload.reminder_channel,
    )
    db.add(goal)
    await db.commit()
    await db.refresh(goal)
    await recompute_goals_for_user(db, current_user)
    await db.refresh(goal)
    return GoalResponse.model_validate(goal)


@router.post("/push-subscribe", status_code=status.HTTP_201_CREATED)
async def subscribe_push(
    payload: PushSubscriptionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    existing = (
        await db.execute(
            select(PushSubscription).where(PushSubscription.endpoint == payload.endpoint)
        )
    ).scalar_one_or_none()
    if existing is None:
        db.add(
            PushSubscription(
                user_id=current_user.id,
                endpoint=payload.endpoint,
                p256dh=payload.p256dh,
                auth=payload.auth,
            )
        )
    else:
        existing.user_id = current_user.id
        existing.p256dh = payload.p256dh
        existing.auth = payload.auth
    await db.commit()
    return {"status": "subscribed"}


@router.delete("/{goal_id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
async def delete_goal(
    goal_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    goal = (
        await db.execute(
            select(Goal).where(Goal.id == goal_id, Goal.user_id == current_user.id)
        )
    ).scalar_one_or_none()
    if goal is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Goal not found")
    await db.delete(goal)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
