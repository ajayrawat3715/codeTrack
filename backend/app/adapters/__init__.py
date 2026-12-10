"""CodeTrack adapters package."""

from app.adapters.base import (
    AdapterError,
    DailyActivityPoint,
    DifficultyBreakdown,
    NormalizedContest,
    NormalizedSubmission,
    PlatformAdapter,
    ProfileNotFoundError,
    ProfileSnapshotData,
    RateLimitError,
    UpstreamUnavailableError,
)
from app.adapters.registry import SUPPORTED_MVP_PLATFORMS, get_adapter

__all__ = [
    "AdapterError",
    "DailyActivityPoint",
    "DifficultyBreakdown",
    "NormalizedContest",
    "NormalizedSubmission",
    "PlatformAdapter",
    "ProfileNotFoundError",
    "ProfileSnapshotData",
    "RateLimitError",
    "SUPPORTED_MVP_PLATFORMS",
    "UpstreamUnavailableError",
    "get_adapter",
]
