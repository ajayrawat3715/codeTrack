"""Redis client with seamless in-memory fallback for local development."""

from __future__ import annotations

import asyncio
import time
from typing import Any

from redis.asyncio import Redis

from app.core.config import get_settings


class InMemoryCache:
    """Async-compatible TTL & rate-limit store used when Redis is not configured."""

    def __init__(self) -> None:
        self._store: dict[str, tuple[str, float | None]] = {}
        self._lock = asyncio.Lock()

    async def get(self, key: str) -> str | None:
        async with self._lock:
            item = self._store.get(key)
            if item is None:
                return None
            value, expires_at = item
            if expires_at is not None and time.monotonic() > expires_at:
                self._store.pop(key, None)
                return None
            return value

    async def set(self, key: str, value: str, ex: int | None = None) -> None:
        async with self._lock:
            expires_at = (time.monotonic() + ex) if ex is not None else None
            self._store[key] = (value, expires_at)

    async def set_if_absent(self, key: str, value: str, ex: int | None = None) -> bool:
        async with self._lock:
            existing = self._store.get(key)
            if existing is not None:
                _, expires_at = existing
                if expires_at is None or time.monotonic() <= expires_at:
                    return False
            expires_at = (time.monotonic() + ex) if ex is not None else None
            self._store[key] = (value, expires_at)
            return True

    async def delete(self, key: str) -> None:
        async with self._lock:
            self._store.pop(key, None)


_memory_fallback = InMemoryCache()
_redis_client: Redis | None = None


def get_redis_or_memory() -> Redis | InMemoryCache:
    """Return an async Redis client if REDIS_URL is configured, else InMemoryCache."""
    global _redis_client
    settings = get_settings()
    if not settings.REDIS_URL:
        return _memory_fallback
    if _redis_client is None:
        _redis_client = Redis.from_url(settings.REDIS_URL, decode_responses=True)
    return _redis_client


async def cache_get(key: str) -> str | None:
    backend: Any = get_redis_or_memory()
    return await backend.get(key)


async def cache_set(key: str, value: str, ex: int | None = None) -> None:
    backend: Any = get_redis_or_memory()
    await backend.set(key, value, ex=ex)
