"""Application settings loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "CodeTrack API"
    ENVIRONMENT: str = "development"
    API_V1_PREFIX: str = "/api/v1"

    # Defaults to local SQLite for zero-config dev; override with postgresql+asyncpg://... in Docker/prod
    DATABASE_URL: str = "sqlite+aiosqlite:///./codetrack.db"

    # Optional in local dev; required for Celery + distributed rate limiting in production
    REDIS_URL: str | None = None
    USE_LOCAL_SCHEDULER: bool = True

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

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
