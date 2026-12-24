"""Application settings loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache
import os
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
from uuid import uuid4

from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


def _resolve_raw_database_url() -> str:
    for key in (
        "DATABASE_URL",
        "POSTGRES_URL",
        "POSTGRES_PRISMA_URL",
        "NEON_DATABASE_URL",
        "SUPABASE_DB_URL",
    ):
        val = os.getenv(key)
        if val and val.strip():
            return val.strip()
    if os.getenv("VERCEL"):
        return "sqlite+aiosqlite:////tmp/codetrack.db"
    return "sqlite+aiosqlite:///./codetrack.db"


def _unique_prepared_statement_name() -> str:
    """Return a unique prepared-statement name so PgBouncer/Supavisor never collides."""
    return f"__asyncpg_{uuid4()}__"


def normalize_async_database_url(raw_url: str) -> tuple[str, dict[str, object]]:
    """Normalize Postgres/SQLite URLs for SQLAlchemy async engines (asyncpg / aiosqlite)."""
    if raw_url.startswith("sqlite"):
        return raw_url, {"check_same_thread": False}

    url = raw_url
    if url.startswith("postgres://"):
        url = "postgresql+asyncpg://" + url[len("postgres://") :]
    elif url.startswith("postgresql://"):
        url = "postgresql+asyncpg://" + url[len("postgresql://") :]
    elif url.startswith("postgresql+psycopg://"):
        url = "postgresql+asyncpg://" + url[len("postgresql+psycopg://") :]

    parsed = urlparse(url)
    query_pairs = dict(parse_qsl(parsed.query, keep_blank_values=True))
    sslmode = query_pairs.pop("sslmode", None)
    query_pairs.pop("channel_binding", None)
    query_pairs.pop("pgbouncer", None)
    query_pairs.pop("supa", None)

    clean_query = urlencode(query_pairs)
    clean_url = urlunparse(parsed._replace(query=clean_query))

    connect_args: dict[str, object] = {
        "statement_cache_size": 0,
        "prepared_statement_cache_size": 0,
        "prepared_statement_name_func": _unique_prepared_statement_name,
    }
    if sslmode in ("require", "verify-ca", "verify-full") or (
        parsed.hostname and ("neon.tech" in parsed.hostname or "supabase" in parsed.hostname)
    ):
        connect_args["ssl"] = "require"

    return clean_url, connect_args


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", str(_BACKEND_ENV_FILE)),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "CodeTrack API"
    ENVIRONMENT: str = "development"
    API_V1_PREFIX: str = "/api/v1"

    DATABASE_URL: str = _resolve_raw_database_url()

    # Optional in local dev; required for Celery + distributed rate limiting in production
    REDIS_URL: str | None = None
    USE_LOCAL_SCHEDULER: bool = not bool(os.getenv("VERCEL"))
    CRON_SECRET: str | None = None

    JWT_SECRET: str = "dev-secret-change-me-in-production-32bytes"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    GOOGLE_CLIENT_ID: str | None = None
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Caching & rate limits
    SYNC_CACHE_TTL_SECONDS: int = 3600  # 1 hour cache guard for manual refreshes
    STALE_AFTER_HOURS: int = 26
    CODEFORCES_MIN_INTERVAL_SEC: float = 2.0
    LEETCODE_MIN_INTERVAL_SEC: float = 3.0

    # Phase 2 optional integrations
    CLIST_API_USERNAME: str | None = None
    CLIST_API_KEY: str | None = None
    SMTP_HOST: str | None = None
    SMTP_PORT: int = 587
    SMTP_USER: str | None = None
    SMTP_PASSWORD: str | None = None
    SMTP_FROM: str = "noreply@codetrack.local"
    RESEND_API_KEY: str | None = None
    EMAIL_FROM: str | None = None

    # AI Roadmap generator (server-side only)
    LLM_API_KEY: str | None = None
    OPENAI_API_KEY: str | None = None
    GEMINI_API_KEY: str | None = None
    LLM_BASE_URL: str | None = None
    LLM_MODEL: str | None = None
    ROADMAP_RATE_LIMIT_MAX: int = 5
    ROADMAP_RATE_LIMIT_WINDOW_SEC: int = 3600
    ROADMAP_CACHE_TTL_DAYS: int = 30

    @property
    def cors_origin_list(self) -> list[str]:
        origins = [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]
        for env_host in (
            os.getenv("VERCEL_URL"),
            os.getenv("VERCEL_BRANCH_URL"),
            os.getenv("VERCEL_PROJECT_PRODUCTION_URL"),
        ):
            if env_host:
                origins.append(f"https://{env_host.strip()}")
        return list(dict.fromkeys(origins))


@lru_cache
def get_settings() -> Settings:
    return Settings()
