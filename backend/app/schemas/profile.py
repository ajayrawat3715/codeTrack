"""Pydantic schemas for Student Academic & Non-Academic Details."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator

ActivitySection = Literal["academic", "non_academic"]
ActivityCategory = Literal[
    "scholarship",
    "research",
    "certification",
    "dean_list",
    "hackathon",
    "club",
    "sports",
    "volunteering",
    "leadership",
    "creative",
    "other",
]


def _validate_optional_http_url(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    parsed = urlparse(cleaned)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("URL must start with http:// or https://")
    return cleaned


class StudentActivityCreateRequest(BaseModel):
    section: ActivitySection
    category: ActivityCategory = "other"
    title: str = Field(min_length=1, max_length=200)
    organization: str | None = Field(default=None, max_length=160)
    role: str | None = Field(default=None, max_length=120)
    period: str | None = Field(default=None, max_length=80)
    description: str | None = Field(default=None, max_length=1000)
    link_url: str | None = Field(default=None, max_length=1000)

    @field_validator("title")
    @classmethod
    def clean_title(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Title cannot be blank")
        return cleaned

    @field_validator("link_url")
    @classmethod
    def check_link_url(cls, v: str | None) -> str | None:
        return _validate_optional_http_url(v)


class StudentActivityResponse(BaseModel):
    id: str
    section: str
    category: str
    title: str
    organization: str | None
    role: str | None
    period: str | None
    description: str | None
    link_url: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class StudentProfileUpsertRequest(BaseModel):
    institution: str | None = Field(default=None, max_length=200)
    degree: str | None = Field(default=None, max_length=120)
    branch: str | None = Field(default=None, max_length=160)
    current_year: str | None = Field(default=None, max_length=64)
    graduation_year: int | None = Field(default=None, ge=1990, le=2040)
    gpa: str | None = Field(default=None, max_length=32)
    coursework: list[str] = Field(default_factory=list)

    bio_headline: str | None = Field(default=None, max_length=240)
    clubs: list[str] = Field(default_factory=list)
    hobbies: list[str] = Field(default_factory=list)
    github_url: str | None = Field(default=None, max_length=500)
    linkedin_url: str | None = Field(default=None, max_length=500)
    portfolio_url: str | None = Field(default=None, max_length=500)
    resume_url: str | None = Field(default=None, max_length=500)
    show_on_public_profile: bool = True

    @field_validator("coursework", "clubs", "hobbies")
    @classmethod
    def clean_tags(cls, values: list[str]) -> list[str]:
        seen: set[str] = set()
        result: list[str] = []
        for item in values:
            cleaned = item.strip()
            if not cleaned or len(cleaned) > 64:
                continue
            key = cleaned.lower()
            if key not in seen:
                seen.add(key)
                result.append(cleaned)
        return result[:30]

    @field_validator("github_url", "linkedin_url", "portfolio_url", "resume_url")
    @classmethod
    def check_urls(cls, v: str | None) -> str | None:
        return _validate_optional_http_url(v)


class StudentProfileResponse(BaseModel):
    institution: str | None = None
    degree: str | None = None
    branch: str | None = None
    current_year: str | None = None
    graduation_year: int | None = None
    gpa: str | None = None
    coursework: list[str] = []
    bio_headline: str | None = None
    clubs: list[str] = []
    hobbies: list[str] = []
    github_url: str | None = None
    linkedin_url: str | None = None
    portfolio_url: str | None = None
    resume_url: str | None = None
    show_on_public_profile: bool = True
    completeness_pct: int = 0
    activities: list[StudentActivityResponse] = []
