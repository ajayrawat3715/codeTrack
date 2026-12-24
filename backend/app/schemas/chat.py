"""Schemas for the CodeTrack AI Coach chatbot."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ChatMessageItem(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2500)


class ChatRequest(BaseModel):
    messages: list[ChatMessageItem] = Field(min_length=1, max_length=16)
    current_page: str | None = Field(default=None, max_length=80)


class ChatResponse(BaseModel):
    reply: str
    used_personal_stats: bool = False
