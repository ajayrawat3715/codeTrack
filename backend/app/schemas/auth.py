"""Pydantic schemas for authentication and user profile."""

from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=1, max_length=120)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class GoogleAuthRequest(BaseModel):
    id_token: str = Field(min_length=10)


class UpdateProfileRequest(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    public_username: str | None = Field(default=None, pattern=r"^[a-z0-9_-]{3,32}$")
    is_public: bool | None = None
    timezone: str | None = Field(default=None, max_length=64)


class UserResponse(BaseModel):
    id: str
    email: EmailStr
    display_name: str
    public_username: str | None
    is_public: bool
    avatar_url: str | None
    timezone: str
    created_at: datetime

    model_config = {"from_attributes": True}


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
