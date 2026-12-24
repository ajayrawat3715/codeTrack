"""Async SQLAlchemy engine, session factory, and idempotent DB initialization."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator
import os

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings, normalize_async_database_url

settings = get_settings()
db_url, connect_args = normalize_async_database_url(settings.DATABASE_URL)

_engine_kwargs: dict[str, object] = {
    "echo": False,
    "pool_pre_ping": True,
    "connect_args": connect_args,
}
if not db_url.startswith("sqlite"):
    _engine_kwargs.update(
        {
            "pool_size": 2,
            "max_overflow": 3,
            "pool_recycle": 180,
            "pool_timeout": 10,
        }
    )

engine = create_async_engine(db_url, **_engine_kwargs)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

_schema_lock = asyncio.Lock()
_schema_initialized = False


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


async def _postgres_schema_ready() -> bool:
    """Fast single-round-trip check so serverless cold starts skip Base.metadata.create_all."""
    if db_url.startswith("sqlite"):
        return False
    try:
        async with AsyncSessionLocal() as session:
            tables_ok = (
                await session.execute(
                    text(
                        "SELECT "
                        "to_regclass('public.users') IS NOT NULL "
                        "AND to_regclass('public.task_templates') IS NOT NULL "
                        "AND to_regclass('public.dsa_sheet_items') IS NOT NULL "
                        "AND to_regclass('public.student_activities') IS NOT NULL "
                        "AND to_regclass('public.roadmap_cache') IS NOT NULL "
                        "AND to_regclass('public.user_roadmaps') IS NOT NULL "
                        "AND to_regclass('public.contest_reminder_preferences') IS NOT NULL "
                        "AND to_regclass('public.contest_reminders') IS NOT NULL"
                    )
                )
            ).scalar()
            if not tables_ok:
                return False
            presets_ok = (
                await session.execute(
                    text("SELECT EXISTS(SELECT 1 FROM public.task_templates WHERE is_system_preset = true)")
                )
            ).scalar()
            return bool(presets_ok)
    except Exception:  # noqa: BLE001
        return False


async def init_db() -> None:
    """Create missing tables and seed built-in task presets idempotently."""
    global _schema_initialized
    if _schema_initialized:
        return

    async with _schema_lock:
        if _schema_initialized:
            return
        import app.models.tables  # noqa: F401
        from app.services.task_service import ensure_system_presets

        if not await _postgres_schema_ready():
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)

            async with AsyncSessionLocal() as session:
                await ensure_system_presets(session)

        _schema_initialized = True


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency yielding an AsyncSession (ensuring schema on serverless cold starts)."""
    if not _schema_initialized:
        await init_db()
    async with AsyncSessionLocal() as session:
        yield session
