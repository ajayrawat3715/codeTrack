"""Platform adapter interface and canonical normalized DTOs."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Literal

DifficultyLiteral = Literal["easy", "medium", "hard", "unknown"]


class AdapterError(Exception):
    """Base exception for all platform adapter failures."""


class ProfileNotFoundError(AdapterError):
    """Raised when the requested username does not exist on the platform."""


class RateLimitError(AdapterError):
    """Raised when the upstream platform rate-limits requests."""

    def __init__(self, message: str, retry_after: float | None = None) -> None:
        super().__init__(message)
        self.retry_after = retry_after


class UpstreamUnavailableError(AdapterError):
    """Raised on network errors, 5xx responses, or unexpected schema changes."""


@dataclass(slots=True)
class DifficultyBreakdown:
    """Normalized Easy / Medium / Hard problem counts across platforms."""

    easy: int = 0
    medium: int = 0
    hard: int = 0
    unknown: int = 0

    @property
    def total(self) -> int:
        return self.easy + self.medium + self.hard + self.unknown


@dataclass(slots=True)
class NormalizedSubmission:
    """Canonical representation of a solved problem."""

    problem_id: str
    problem_title: str
    problem_url: str | None
    difficulty: DifficultyLiteral
    platform_rating: int | None
    tags: list[str]
    solved_at: datetime


@dataclass(slots=True)
class NormalizedContest:
    """Canonical representation of a rated contest participation."""

    external_contest_id: str
    contest_name: str
    rank: int | None
    rating_before: int | None
    rating_after: int | None
    rating_change: int
    date: datetime


@dataclass(slots=True)
class DailyActivityPoint:
    """Per-day submission/solve counts used for the 12-month heatmap and streaks."""

    activity_date: date
    submission_count: int
    solved_count: int = 0


@dataclass(slots=True)
class ProfileSnapshotData:
    """Unified output returned by every PlatformAdapter.fetch_profile()."""

    platform: str
    username: str
    solved_count: int
    difficulty_breakdown: DifficultyBreakdown
    rating: int | None
    max_rating: int | None
    contest_history: list[NormalizedContest] = field(default_factory=list)
    submissions: list[NormalizedSubmission] = field(default_factory=list)
    daily_activity: list[DailyActivityPoint] = field(default_factory=list)
    bio_text: str | None = None
    raw_payload: dict[str, Any] = field(default_factory=dict)
    fetched_at: datetime = field(default_factory=datetime.utcnow)


class PlatformAdapter(ABC):
    """Common interface implemented by each competitive programming platform adapter."""

    platform: str

    @abstractmethod
    async def fetch_profile(self, username: str) -> ProfileSnapshotData:
        """Fetch public profile stats, contest history, and submissions."""

    @abstractmethod
    async def verify_ownership(self, username: str, verification_code: str) -> bool:
        """Return True if verification_code appears in the user's public bio/name."""
