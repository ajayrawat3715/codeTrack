"""Pydantic schemas for DSA Sheets."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class CreateDsaSheetRequest(BaseModel):
    url: str = Field(min_length=8, max_length=2000)
    title: str | None = Field(default=None, max_length=200)


class CreateSheetItemRequest(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    problem_url: str | None = Field(default=None, max_length=2000)
    topic: str = Field(default="General", max_length=120)
    difficulty: Literal["easy", "medium", "hard", "unknown"] = "unknown"


class UpdateSheetItemRequest(BaseModel):
    completed: bool


class DsaSheetItemResponse(BaseModel):
    id: str
    title: str
    problem_url: str | None
    topic: str
    difficulty: str
    platform: str | None
    completed: bool
    completed_at: datetime | None
    position: int

    model_config = {"from_attributes": True}


class DsaSheetSummaryResponse(BaseModel):
    id: str
    title: str
    source_url: str
    embed_url: str
    import_status: str
    last_error: str | None
    completed_count: int
    total_count: int
    created_at: datetime


class DsaSheetDetailResponse(DsaSheetSummaryResponse):
    items: list[DsaSheetItemResponse]


class DsaSheetReaderResponse(BaseModel):
    sheet_id: str
    title: str
    source_url: str
    embed_url: str
    can_iframe: bool
    content_kind: Literal["iframe", "reader", "markdown", "unavailable"]
    reader_html: str | None = None
