"""API routes for AI Learning Roadmap generation and per-user progress."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_user
from app.core.database import get_db
from app.models.tables import User
from app.schemas.roadmap import (
    GenerateRoadmapRequest,
    ToggleRoadmapTopicRequest,
    UserRoadmapResponse,
)
from app.services.roadmap_service import (
    RateLimitExceededError,
    RoadmapConfigError,
    RoadmapValidationError,
    UnlearnableFieldError,
    delete_user_roadmap,
    generate_and_save_roadmap,
    list_user_roadmaps,
    toggle_roadmap_topic,
)

router = APIRouter(prefix="/roadmap", tags=["roadmap"])


@router.get("", response_model=list[UserRoadmapResponse])
async def get_roadmaps(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[UserRoadmapResponse]:
    """List the signed-in user's saved learning roadmaps and progress."""
    return await list_user_roadmaps(db, current_user)


@router.post("/generate", response_model=UserRoadmapResponse, status_code=status.HTTP_201_CREATED)
async def create_roadmap(
    payload: GenerateRoadmapRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserRoadmapResponse:
    """Generate (or return cached) learning roadmap via server-side LLM and save for the user."""
    try:
        return await generate_and_save_roadmap(db, current_user, payload)
    except UnlearnableFieldError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    except RateLimitExceededError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(exc),
            headers={"Retry-After": str(exc.retry_after_seconds)},
        ) from exc
    except RoadmapConfigError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except RoadmapValidationError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.patch("/{roadmap_id}/progress", response_model=UserRoadmapResponse)
async def update_roadmap_progress(
    roadmap_id: str,
    payload: ToggleRoadmapTopicRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserRoadmapResponse:
    """Persist topic checkbox progress for a user's roadmap."""
    try:
        return await toggle_roadmap_topic(
            db,
            current_user,
            roadmap_id,
            payload.stage_index,
            payload.topic_index,
            payload.completed,
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.delete(
    "/{roadmap_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
async def remove_roadmap(
    roadmap_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    try:
        await delete_user_roadmap(db, current_user, roadmap_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
