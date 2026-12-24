"""SQLAlchemy ORM models matching migrations/001_initial_schema.sql.

Designed to work identically on PostgreSQL (production/Docker) and SQLite (local dev).
"""

from __future__ import annotations

from datetime import UTC, date, datetime
import json
from typing import Any
import uuid

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import TypeDecorator

from app.core.database import Base


def _uuid_str() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(tz=UTC)


class PortableStringList(TypeDecorator[list[str]]):
    """Stores TEXT[] in PostgreSQL and JSON-encoded TEXT in SQLite."""

    impl = Text
    cache_ok = True

    def load_dialect_impl(self, dialect: Any) -> Any:
        if dialect.name == "postgresql":
            return dialect.type_descriptor(ARRAY(Text))
        return dialect.type_descriptor(Text())

    def process_bind_param(self, value: list[str] | None, dialect: Any) -> Any:
        if dialect.name == "postgresql":
            return value or []
        return json.dumps(value or [])

    def process_result_value(self, value: Any, dialect: Any) -> list[str]:
        if value is None:
            return []
        if isinstance(value, list):
            return value
        return list(json.loads(value))


class PortableJSON(TypeDecorator[dict[str, Any]]):
    """Stores JSONB in PostgreSQL and JSON-encoded TEXT in SQLite."""

    impl = Text
    cache_ok = True

    def load_dialect_impl(self, dialect: Any) -> Any:
        if dialect.name == "postgresql":
            return dialect.type_descriptor(JSONB)
        return dialect.type_descriptor(Text())

    def process_bind_param(self, value: dict[str, Any] | None, dialect: Any) -> Any:
        if dialect.name == "postgresql":
            return value or {}
        return json.dumps(value or {}, default=str)

    def process_result_value(self, value: Any, dialect: Any) -> dict[str, Any]:
        if value is None:
            return {}
        if isinstance(value, dict):
            return value
        return dict(json.loads(value))


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid_str)
    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False)
    password_hash: Mapped[str | None] = mapped_column(Text, nullable=True)
    google_sub: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    public_username: Mapped[str | None] = mapped_column(String(32), unique=True, nullable=True)
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    avatar_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    timezone: Mapped[str] = mapped_column(String(64), default="UTC", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    accounts: Mapped[list[PlatformAccount]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    goals: Mapped[list[Goal]] = relationship(back_populates="user", cascade="all, delete-orphan")
    task_templates: Mapped[list[TaskTemplate]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    daily_tasks: Mapped[list[DailyTask]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class PlatformAccount(Base):
    __tablename__ = "platform_accounts"
    __table_args__ = (
        UniqueConstraint("user_id", "platform", name="uq_platform_accounts_user_platform"),
    )

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    platform: Mapped[str] = mapped_column(String(32), nullable=False)
    username: Mapped[str] = mapped_column(String(128), nullable=False)

    verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    verification_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    verification_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    sync_status: Mapped[str] = mapped_column(String(16), default="pending", nullable=False)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_attempted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    consecutive_failures: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    user: Mapped[User] = relationship(back_populates="accounts")
    snapshots: Mapped[list[Snapshot]] = relationship(back_populates="account", cascade="all, delete-orphan")
    submissions: Mapped[list[Submission]] = relationship(
        back_populates="account", cascade="all, delete-orphan"
    )
    daily_activities: Mapped[list[DailyActivity]] = relationship(
        back_populates="account", cascade="all, delete-orphan"
    )
    contests: Mapped[list[Contest]] = relationship(back_populates="account", cascade="all, delete-orphan")


class Snapshot(Base):
    __tablename__ = "snapshots"
    __table_args__ = (
        UniqueConstraint("account_id", "date", name="uq_snapshots_account_date"),
        Index("idx_snapshots_account_date_desc", "account_id", "date"),
    )

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid_str)
    account_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("platform_accounts.id", ondelete="CASCADE"), nullable=False
    )
    date: Mapped[date] = mapped_column(Date, nullable=False)
    solved_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    easy_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    medium_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    hard_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    max_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    raw_json: Mapped[dict[str, Any]] = mapped_column(PortableJSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    account: Mapped[PlatformAccount] = relationship(back_populates="snapshots")


class Submission(Base):
    __tablename__ = "submissions"
    __table_args__ = (
        UniqueConstraint("account_id", "problem_id", name="uq_submissions_account_problem"),
        Index("idx_submissions_account_solved_at", "account_id", "solved_at"),
    )

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid_str)
    account_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("platform_accounts.id", ondelete="CASCADE"), nullable=False
    )
    problem_id: Mapped[str] = mapped_column(String(256), nullable=False)
    problem_title: Mapped[str | None] = mapped_column(String(512), nullable=True)
    problem_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    difficulty: Mapped[str] = mapped_column(String(16), default="unknown", nullable=False)
    platform_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tags: Mapped[list[str]] = mapped_column(PortableStringList, default=list, nullable=False)
    solved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    account: Mapped[PlatformAccount] = relationship(back_populates="submissions")


class DailyActivity(Base):
    __tablename__ = "daily_activity"
    __table_args__ = (
        UniqueConstraint("account_id", "activity_date", name="uq_daily_activity_account_date"),
        Index("idx_daily_activity_account_date_desc", "account_id", "activity_date"),
    )

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid_str)
    account_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("platform_accounts.id", ondelete="CASCADE"), nullable=False
    )
    activity_date: Mapped[date] = mapped_column(Date, nullable=False)
    submission_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    solved_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    account: Mapped[PlatformAccount] = relationship(back_populates="daily_activities")


class Contest(Base):
    __tablename__ = "contests"
    __table_args__ = (
        UniqueConstraint("account_id", "external_contest_id", name="uq_contests_account_external_id"),
        Index("idx_contests_account_date_asc", "account_id", "date"),
    )

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid_str)
    account_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("platform_accounts.id", ondelete="CASCADE"), nullable=False
    )
    external_contest_id: Mapped[str] = mapped_column(String(256), nullable=False)
    contest_name: Mapped[str] = mapped_column(String(256), nullable=False)
    rank: Mapped[int | None] = mapped_column(Integer, nullable=True)
    rating_before: Mapped[int | None] = mapped_column(Integer, nullable=True)
    rating_after: Mapped[int | None] = mapped_column(Integer, nullable=True)
    rating_change: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    account: Mapped[PlatformAccount] = relationship(back_populates="contests")


class Goal(Base):
    __tablename__ = "goals"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), default="Solve problems", nullable=False)
    goal_type: Mapped[str] = mapped_column(String(32), default="problems_solved", nullable=False)
    platform: Mapped[str | None] = mapped_column(String(32), nullable=True)
    target: Mapped[int] = mapped_column(Integer, nullable=False)
    period: Mapped[str] = mapped_column(String(16), nullable=False)
    progress: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date | None] = mapped_column(Date, nullable=True)
    reminder_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reminder_channel: Mapped[str | None] = mapped_column(String(16), nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    user: Mapped[User] = relationship(back_populates="goals")


class TaskTemplate(Base):
    __tablename__ = "task_templates"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid_str)
    user_id: Mapped[str | None] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    preset_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(32), default="custom", nullable=False)
    platform: Mapped[str | None] = mapped_column(String(32), nullable=True)
    auto_track_rule: Mapped[str] = mapped_column(String(32), default="manual", nullable=False)
    target_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_system_preset: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    user: Mapped[User | None] = relationship(back_populates="task_templates")
    daily_tasks: Mapped[list[DailyTask]] = relationship(back_populates="template")


class DailyTask(Base):
    __tablename__ = "daily_tasks"
    __table_args__ = (
        Index("idx_daily_tasks_user_date_lookup", "user_id", "task_date"),
    )

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    template_id: Mapped[str | None] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("task_templates.id", ondelete="SET NULL"), nullable=True
    )
    task_date: Mapped[date] = mapped_column(Date, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(32), default="custom", nullable=False)
    platform: Mapped[str | None] = mapped_column(String(32), nullable=True)
    auto_track_rule: Mapped[str] = mapped_column(String(32), default="manual", nullable=False)
    target_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    progress_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_recurring: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    auto_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    user: Mapped[User] = relationship(back_populates="daily_tasks")
    template: Mapped[TaskTemplate | None] = relationship(back_populates="daily_tasks")


class UpcomingContest(Base):
    __tablename__ = "upcoming_contests"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid_str)
    external_id: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    platform: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    duration_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class PushSubscription(Base):
    __tablename__ = "push_subscriptions"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    endpoint: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    p256dh: Mapped[str] = mapped_column(Text, nullable=False)
    auth: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class DsaSheet(Base):
    __tablename__ = "dsa_sheets"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    embed_url: Mapped[str] = mapped_column(Text, nullable=False)
    import_status: Mapped[str] = mapped_column(String(24), default="parsed", nullable=False)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    items: Mapped[list[DsaSheetItem]] = relationship(
        back_populates="sheet",
        cascade="all, delete-orphan",
        order_by="DsaSheetItem.position.asc()",
    )


class DsaSheetItem(Base):
    __tablename__ = "dsa_sheet_items"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid_str)
    sheet_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("dsa_sheets.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    problem_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    topic: Mapped[str] = mapped_column(String(120), default="General", nullable=False)
    difficulty: Mapped[str] = mapped_column(String(16), default="unknown", nullable=False)
    platform: Mapped[str | None] = mapped_column(String(32), nullable=True)
    completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    sheet: Mapped[DsaSheet] = relationship(back_populates="items")


class StudentProfile(Base):
    __tablename__ = "student_profiles"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    institution: Mapped[str | None] = mapped_column(String(200), nullable=True)
    degree: Mapped[str | None] = mapped_column(String(120), nullable=True)
    branch: Mapped[str | None] = mapped_column(String(160), nullable=True)
    current_year: Mapped[str | None] = mapped_column(String(64), nullable=True)
    graduation_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    gpa: Mapped[str | None] = mapped_column(String(32), nullable=True)
    coursework: Mapped[list[str]] = mapped_column(PortableStringList, default=list, nullable=False)

    bio_headline: Mapped[str | None] = mapped_column(String(240), nullable=True)
    clubs: Mapped[list[str]] = mapped_column(PortableStringList, default=list, nullable=False)
    hobbies: Mapped[list[str]] = mapped_column(PortableStringList, default=list, nullable=False)
    github_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    linkedin_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    portfolio_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    resume_url: Mapped[str | None] = mapped_column(Text, nullable=True)

    show_on_public_profile: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )


class StudentActivity(Base):
    __tablename__ = "student_activities"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    section: Mapped[str] = mapped_column(String(24), nullable=False)
    category: Mapped[str] = mapped_column(String(32), default="other", nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    organization: Mapped[str | None] = mapped_column(String(160), nullable=True)
    role: Mapped[str | None] = mapped_column(String(120), nullable=True)
    period: Mapped[str | None] = mapped_column(String(80), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    link_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class RoadmapCache(Base):
    __tablename__ = "roadmap_cache"
    __table_args__ = (
        UniqueConstraint(
            "normalized_field",
            "level",
            "hours_per_week",
            "stats_signature",
            name="uq_roadmap_cache_lookup",
        ),
    )

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid_str)
    normalized_field: Mapped[str] = mapped_column(String(200), nullable=False)
    level: Mapped[str] = mapped_column(String(24), nullable=False)
    hours_per_week: Mapped[int] = mapped_column(Integer, nullable=False)
    stats_signature: Mapped[str] = mapped_column(String(64), default="generic", nullable=False)
    display_field: Mapped[str] = mapped_column(String(200), nullable=False)
    stages_json: Mapped[dict[str, Any]] = mapped_column(PortableJSON, default=dict, nullable=False)
    targeted_topics: Mapped[list[str]] = mapped_column(PortableStringList, default=list, nullable=False)
    hit_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class UserRoadmap(Base):
    __tablename__ = "user_roadmaps"
    __table_args__ = (
        Index("idx_user_roadmaps_user_created", "user_id", "created_at"),
        Index("idx_user_roadmaps_rate_limit", "user_id", "generation_source", "created_at"),
    )

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    field: Mapped[str] = mapped_column(String(200), nullable=False)
    level: Mapped[str] = mapped_column(String(24), nullable=False)
    hours_per_week: Mapped[int] = mapped_column(Integer, nullable=False)
    stages_json: Mapped[dict[str, Any]] = mapped_column(PortableJSON, default=dict, nullable=False)
    completed_topics: Mapped[dict[str, Any]] = mapped_column(PortableJSON, default=dict, nullable=False)
    targeted_topics: Mapped[list[str]] = mapped_column(PortableStringList, default=list, nullable=False)
    used_cp_stats: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    generation_source: Mapped[str] = mapped_column(String(16), default="llm", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )


class ContestReminderPreference(Base):
    __tablename__ = "contest_reminder_preferences"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    lead_minutes: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    platforms: Mapped[list[str]] = mapped_column(
        PortableStringList,
        default=lambda: ["codeforces", "leetcode", "atcoder", "codechef"],
        nullable=False,
    )
    auto_remind_all: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )


class ContestReminder(Base):
    __tablename__ = "contest_reminders"
    __table_args__ = (
        UniqueConstraint("user_id", "contest_external_id", name="uq_contest_reminder_user_contest"),
        Index("idx_contest_reminders_due", "status", "scheduled_for"),
    )

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    contest_external_id: Mapped[str] = mapped_column(String(128), nullable=False)
    contest_name: Mapped[str] = mapped_column(String(256), nullable=False)
    platform: Mapped[str] = mapped_column(String(64), nullable=False)
    contest_url: Mapped[str] = mapped_column(Text, nullable=False)
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    lead_minutes: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="pending", nullable=False)
    source: Mapped[str] = mapped_column(String(16), default="manual", nullable=False)
    provider_email_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    scheduled_for: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )
