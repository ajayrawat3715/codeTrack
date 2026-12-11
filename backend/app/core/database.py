"""Async SQLAlchemy engine, session factory, and idempotent DB initialization."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator
import os

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import NullPool

from app.core.config import get_settings, normalize_async_database_url

settings = get_settings()
db_url, connect_args = normalize_async_database_url(settings.DATABASE_URL)

_use_null_pool = not db_url.startswith("sqlite") and (
    bool(os.getenv("VERCEL")) or "pooler.supabase.com" in db_url
)
_engine_kwargs: dict[str, object] = {
    "echo": False,
    "connect_args": connect_args,
}
if _use_null_pool:
    _engine_kwargs["poolclass"] = NullPool
else:
    _engine_kwargs["pool_pre_ping"] = True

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
