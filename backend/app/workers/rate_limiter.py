"""Distributed (Redis) or local per-platform rate limiter."""

from __future__ import annotations

import asyncio
import time
from typing import Any

from app.core.config import get_settings
from app.core.redis import get_redis_or_memory


async def acquire_platform_slot(platform: str) -> None:
    """Wait until the per-platform minimum interval has elapsed before calling upstream."""
    settings = get_settings()
    intervals = {
        "codeforces": settings.CODEFORCES_MIN_INTERVAL_SEC,
        "leetcode": settings.LEETCODE_MIN_INTERVAL_SEC,
        "atcoder": 2.0,
        "codechef": 3.0,
    }
    interval = intervals.get(platform, 2.5)
    ttl_ms = max(500, int(interval * 1000))
    key = f"codetrack:ratelimit:{platform}"
    backend: Any = get_redis_or_memory()

    while True:
        if hasattr(backend, "set_if_absent"):
            acquired = await backend.set_if_absent(key, "1", ex=max(1, int(interval)))
        else:
            # Redis asyncio client supports nx=True, px=ttl_ms
            acquired = bool(await backend.set(key, str(time.time()), nx=True, px=ttl_ms))

        if acquired:
            return
        await asyncio.sleep(min(0.5, interval / 2))
