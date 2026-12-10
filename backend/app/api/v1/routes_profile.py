"""API routes for Student Academic & Non-Academic Details."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_user
from app.core.database import get_db
from app.models.tables import User
from app.schemas.profile import (
    StudentActivityCreateRequest,
    StudentActivityResponse,
    StudentProfileResponse,
    StudentProfileUpsertRequest,
)
from app.services.profile_service import (
    add_student_activity,
    delete_student_activity,
    get_student_profile,
    upsert_student_profile,
)

router = APIRouter(prefix="/student-profile", tags=["student-profile"])


@router.get("", response_model=StudentProfileResponse)
async def fetch_student_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> StudentProfileResponse:
    return await get_student_profile(db, current_user)


@router.put("", response_model=StudentProfileResponse)
async def save_student_profile(
    payload: StudentProfileUpsertRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> StudentProfileResponse:
    return await upsert_student_profile(db, current_user, payload)


@router.post(
    "/activities",
    response_model=StudentActivityResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_activity(
    payload: StudentActivityCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> StudentActivityResponse:
    item = await add_student_activity(db, current_user, payload)
    return StudentActivityResponse.model_validate(item)


@router.delete(
    "/activities/{activity_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
async def remove_activity(
    activity_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    try:
        await delete_student_activity(db, current_user, activity_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
