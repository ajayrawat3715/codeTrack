"""Daily To-Do tasks and task templates API routes."""

from __future__ import annotations

from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_user
from app.core.database import get_db
from app.models.tables import User
from app.schemas.tasks import (
    CreateTaskRequest,
    DailyTaskListResponse,
    DailyTaskResponse,
    TaskTemplateResponse,
    UpdateTaskRequest,
)
from app.services.task_service import (
    create_daily_task,
    delete_daily_task,
    get_daily_tasks,
    list_templates_for_user,
    update_daily_task,
)

router = APIRouter(tags=["tasks"])


@router.get("/task-templates", response_model=list[TaskTemplateResponse])
async def get_task_templates(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[TaskTemplateResponse]:
    """Return built-in preset options and the user's active recurring templates."""
    templates = await list_templates_for_user(db, current_user)
    return [TaskTemplateResponse.model_validate(t) for t in templates]


@router.get("/tasks", response_model=DailyTaskListResponse)
async def list_tasks(
    task_date: date | None = Query(default=None, alias="date"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DailyTaskListResponse:
    """List tasks for the user's local date (or requested date) with streak and progress."""
    resolved_date, tasks, streak = await get_daily_tasks(db, current_user, task_date)
    completed_count = sum(1 for t in tasks if t.completed)
    return DailyTaskListResponse(
        date=resolved_date,
        timezone=current_user.timezone,
        tasks=[DailyTaskResponse.model_validate(t) for t in tasks],
        completed_count=completed_count,
        total_count=len(tasks),
        daily_streak=streak,
    )


@router.post("/tasks", response_model=DailyTaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    payload: CreateTaskRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DailyTaskResponse:
    """Create a one-time or recurring daily task from a preset or custom input."""
    try:
        task = await create_daily_task(db, current_user, payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        detail = str(exc)
        code = (
            status.HTTP_409_CONFLICT
            if "already exists" in detail.lower()
            else status.HTTP_400_BAD_REQUEST
        )
        raise HTTPException(status_code=code, detail=detail) from exc
    return DailyTaskResponse.model_validate(task)


@router.patch("/tasks/{task_id}", response_model=DailyTaskResponse)
async def patch_task(
    task_id: str,
    payload: UpdateTaskRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DailyTaskResponse:
    """Update task completion, progress count, title, or target."""
    try:
        task = await update_daily_task(db, current_user, task_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return DailyTaskResponse.model_validate(task)


@router.delete(
    "/tasks/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
async def remove_task(
    task_id: str,
    scope: Literal["instance", "series"] = Query(default="instance"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    """Delete today's task instance, or stop the entire recurring series."""
    try:
        await delete_daily_task(db, current_user, task_id, scope=scope)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
