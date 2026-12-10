"""Pydantic schemas for Daily To-Do tasks and templates."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal
from pydantic import BaseModel, Field, field_validator

TaskCategory = Literal["solve", "upsolve", "revise", "editorial", "contest", "custom"]
AutoTrackRule = Literal[
    "manual",
    "leetcode_daily_solve",
    "codeforces_daily_solve",
    "atcoder_daily_solve",
    "codechef_daily_solve",
]
TaskPlatform = Literal["codeforces", "leetcode", "codechef", "atcoder"]


class TaskTemplateResponse(BaseModel):
    id: str
    preset_key: str | None
    title: str
    description: str | None
    category: str
    platform: str | None
    auto_track_rule: str
    target_count: int
    is_system_preset: bool
    is_active: bool

    model_config = {"from_attributes": True}


class DailyTaskResponse(BaseModel):
    id: str
    template_id: str | None
    task_date: date
    title: str
    category: str
    platform: str | None
    auto_track_rule: str
    target_count: int
    progress_count: int
    is_recurring: bool
    completed: bool
    completed_at: datetime | None
    auto_completed: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class DailyTaskListResponse(BaseModel):
    date: date
    timezone: str
    tasks: list[DailyTaskResponse]
    completed_count: int
    total_count: int
    daily_streak: int


class CreateTaskRequest(BaseModel):
    template_id: str | None = None
    preset_key: str | None = None
    title: str | None = Field(default=None, max_length=200)
    category: TaskCategory | None = None
    platform: TaskPlatform | None = None
    auto_track_rule: AutoTrackRule | None = None
    target_count: int = Field(default=1, ge=1, le=100)
    is_recurring: bool = False
    task_date: date | None = None

    @field_validator("title")
    @classmethod
    def strip_title(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Task title cannot be blank")
        return cleaned


class UpdateTaskRequest(BaseModel):
    completed: bool | None = None
    progress_count: int | None = Field(default=None, ge=0, le=1000)
    title: str | None = Field(default=None, min_length=1, max_length=200)
    target_count: int | None = Field(default=None, ge=1, le=100)

    @field_validator("title")
    @classmethod
    def strip_title(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Task title cannot be blank")
        return cleaned
