"""Pydantic schemas for the AI Learning Roadmap generator and progress tracking."""

from __future__ import annotations

from datetime import datetime
import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator

URL_PATTERN = re.compile(r"(?:https?://|www\.)", re.IGNORECASE)


class GenerateRoadmapRequest(BaseModel):
    field: str = Field(min_length=2, max_length=160)
    level: Literal["beginner", "intermediate", "advanced"]
    hours_per_week: int = Field(ge=1, le=80)


class ToggleRoadmapTopicRequest(BaseModel):
    stage_index: int = Field(ge=0)
    topic_index: int = Field(ge=0)
    completed: bool


class RoadmapStagePayload(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    weeks: int = Field(ge=1, le=104)
    topics: list[str] = Field(min_length=1, max_length=20)
    project: str = Field(min_length=1, max_length=500)

    @field_validator("title", "project")
    @classmethod
    def _clean_text_no_links(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank")
        if URL_PATTERN.search(cleaned):
            raise ValueError("Links are not allowed in roadmap output")
        return cleaned

    @field_validator("topics")
    @classmethod
    def _clean_topics_no_links(cls, values: list[str]) -> list[str]:
        cleaned: list[str] = []
        for item in values:
            text = item.strip()
            if not text:
                continue
            if URL_PATTERN.search(text):
                raise ValueError("Links are not allowed in roadmap topics")
            cleaned.append(text)
        if not cleaned:
            raise ValueError("Each stage must contain at least one topic")
        return cleaned


class RoadmapPayload(BaseModel):
    field: str = Field(min_length=1, max_length=200)
    stages: list[RoadmapStagePayload] = Field(min_length=1, max_length=16)

    @field_validator("field")
    @classmethod
    def _clean_field_no_links(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank")
        if URL_PATTERN.search(cleaned):
            raise ValueError("Links are not allowed in roadmap output")
        return cleaned


class RoadmapErrorPayload(BaseModel):
    error: str = Field(min_length=1, max_length=400)


class UserRoadmapResponse(BaseModel):
    id: str
    field: str
    level: Literal["beginner", "intermediate", "advanced"] | str
    hours_per_week: int
    stages: list[RoadmapStagePayload]
    completed_topic_keys: list[str]
    completed_count: int
    total_topics: int
    progress_pct: int
    targeted_topics: list[str]
    used_cp_stats: bool
    generation_source: str
    created_at: datetime
    updated_at: datetime
