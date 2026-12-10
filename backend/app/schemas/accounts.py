"""Pydantic schemas for platform linking and verification."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class LinkAccountRequest(BaseModel):
    platform: Literal["codeforces", "leetcode", "codechef", "atcoder"]
    username: str = Field(min_length=1, max_length=64)


class PlatformAccountResponse(BaseModel):
    id: str
    platform: str
    username: str
    verified: bool
    verification_code: str | None
    verification_expires_at: datetime | None
    verified_at: datetime | None
    sync_status: str
    last_synced_at: datetime | None
    last_attempted_at: datetime | None
    last_error: str | None
    consecutive_failures: int
    verification_instructions: str | None = None

    model_config = {"from_attributes": True}


class VerifyAccountResponse(BaseModel):
    verified: bool
    message: str
    account: PlatformAccountResponse


class RefreshAccountResponse(BaseModel):
    queued: bool
    message: str
    account: PlatformAccountResponse
