"""Pydantic schemas for the aggregated dashboard and goals."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal
from pydantic import BaseModel, Field

from app.schemas.profile import StudentProfileResponse


class DifficultySummary(BaseModel):
    easy: int = 0
    medium: int = 0
    hard: int = 0
    unknown: int = 0
    total: int = 0
    codeforces_mapping_note: str = (
        "Codeforces & AtCoder problem ratings normalized: <1200 Easy, 1200-1799 Medium, >=1800 Hard."
    )


class PlatformStatusCard(BaseModel):
    account_id: str
    platform: str
    username: str
    verified: bool
    solved_count: int
    rating: int | None
    max_rating: int | None
    sync_status: str
    is_stale: bool
    last_synced_at: datetime | None
    last_error: str | None


class ContestPoint(BaseModel):
    contest_name: str
    date: datetime
    rating: int | None
    rating_change: int
    rank: int | None


class PlatformRatingSeries(BaseModel):
    platform: str
    username: str
    current_rating: int | None
    max_rating: int | None
    history: list[ContestPoint]


class HeatmapDay(BaseModel):
    date: date
    count: int


class StreakSummary(BaseModel):
    current_streak: int
    longest_streak: int


class RecentSubmissionItem(BaseModel):
    platform: str
    problem_id: str
    problem_title: str | None
    problem_url: str | None
    difficulty: str
    platform_rating: int | None
    tags: list[str]
    solved_at: datetime


class TopicStat(BaseModel):
    tag: str
    solved_count: int
    easy_count: int = 0
    medium_count: int = 0
    hard_count: int = 0
    avg_rating: int | None = None
    strength: Literal["strong", "developing", "weak"]


class DashboardResponse(BaseModel):
    total_solved: int
    difficulty_breakdown: DifficultySummary
    platforms: list[PlatformStatusCard]
    rating_series: list[PlatformRatingSeries]
    heatmap: list[HeatmapDay]
    streaks: StreakSummary
    recent_submissions: list[RecentSubmissionItem]
    topic_analytics: list[TopicStat] = []
    student_profile: StudentProfileResponse | None = None


class UpcomingContestResponse(BaseModel):
    id: str
    external_id: str
    platform: str
    name: str
    url: str
    start_time: datetime
    end_time: datetime
    duration_seconds: int
    reminder_active: bool = False
    reminder_status: str | None = None
    reminder_lead_minutes: int | None = None

    model_config = {"from_attributes": True}


class ContestReminderPreferenceResponse(BaseModel):
    enabled: bool
    lead_minutes: int
    platforms: list[str]
    auto_remind_all: bool
    registered_email: str
    email_configured: bool
    supports_exact_scheduling: bool


class ContestReminderPreferenceUpdateRequest(BaseModel):
    enabled: bool
    lead_minutes: Literal[30, 60] = 30
    platforms: list[Literal["codeforces", "leetcode", "atcoder", "codechef"]] = [
        "codeforces",
        "leetcode",
        "atcoder",
        "codechef",
    ]
    auto_remind_all: bool = True


class ContestRemindToggleRequest(BaseModel):
    subscribe: bool = True
    lead_minutes: Literal[30, 60] | None = None


class ContestRemindToggleResponse(BaseModel):
    external_id: str
    reminder_active: bool
    status: str | None = None
    lead_minutes: int | None = None
    scheduled_for: datetime | None = None


class ContestReminderTestResponse(BaseModel):
    sent: bool
    email: str
    message: str


class PushSubscriptionRequest(BaseModel):
    endpoint: str = Field(min_length=10)
    p256dh: str = Field(min_length=4)
    auth: str = Field(min_length=4)


class GoalCreateRequest(BaseModel):
    title: str = Field(default="Solve problems", min_length=1, max_length=200)
    goal_type: Literal["problems_solved", "rating_target", "streak_days"] = "problems_solved"
    platform: Literal["codeforces", "leetcode", "codechef", "atcoder"] | None = None
    target: int = Field(gt=0)
    period: Literal["daily", "weekly", "monthly", "custom"] = "weekly"
    period_start: date | None = None
    period_end: date | None = None
    reminder_enabled: bool = False
    reminder_channel: Literal["email", "push", "both"] | None = None


class GoalResponse(BaseModel):
    id: str
    title: str
    goal_type: str
    platform: str | None
    target: int
    period: str
    progress: int
    period_start: date
    period_end: date | None
    reminder_enabled: bool
    reminder_channel: str | None
    status: str

    model_config = {"from_attributes": True}
