"""AI Coach chatbot service backed by Gemini/OpenAI and user CodeTrack stats."""

from __future__ import annotations

import logging
import time
from typing import Any

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.redis import cache_get, cache_set
from app.models.tables import User
from app.schemas.chat import ChatMessageItem, ChatResponse
from app.services.dashboard_service import build_dashboard
from app.services.roadmap_service import (
    RateLimitExceededError,
    RoadmapConfigError,
    _resolve_llm_target,
)

logger = logging.getLogger(__name__)

CHAT_RATE_MAX = 20
CHAT_RATE_WINDOW_SEC = 600
_LOCAL_CHAT_BUCKETS: dict[str, list[float]] = {}

BASE_SYSTEM_PROMPT = (
    "You are CodeTrack AI Coach, a friendly, concise competitive programming and DSA mentor inside CodeTrack.\n"
    "CodeTrack aggregates LeetCode, Codeforces, AtCoder, and CodeChef stats, provides Daily To-Do streaks, "
    "in-app DSA Sheets, Upcoming Contests with 30m/1h email reminders, Academics tracking, and AI Roadmaps.\n"
    "Guidelines:\n"
    "- Keep replies crisp, actionable, and easy to skim (use short bullet points when helpful).\n"
    "- If user stats are provided, tailor recommendations directly to their weak topics, ratings, and recent solves.\n"
    "- Never invent fake user stats or leak credentials."
)


async def _enforce_chat_rate_limit(subject_key: str) -> None:
    cache_key = f"codetrack:chat_rl:{subject_key}"
    now_ts = time.time()

    raw = await cache_get(cache_key)
    if raw is not None:
        try:
            count = int(raw)
        except ValueError:
            count = 0
        if count >= CHAT_RATE_MAX:
            raise RateLimitExceededError(
                "AI Coach rate limit reached. Please wait a few minutes before sending more messages.",
                retry_after_seconds=CHAT_RATE_WINDOW_SEC,
            )
        await cache_set(cache_key, str(count + 1), ex=CHAT_RATE_WINDOW_SEC)
        return

    # Fallback rolling window in local memory when Redis isn't present
    bucket = [t for t in _LOCAL_CHAT_BUCKETS.get(subject_key, []) if now_ts - t < CHAT_RATE_WINDOW_SEC]
    if len(bucket) >= CHAT_RATE_MAX:
        raise RateLimitExceededError(
            "AI Coach rate limit reached. Please wait a few minutes before sending more messages.",
            retry_after_seconds=CHAT_RATE_WINDOW_SEC,
        )
    bucket.append(now_ts)
    _LOCAL_CHAT_BUCKETS[subject_key] = bucket
    await cache_set(cache_key, "1", ex=CHAT_RATE_WINDOW_SEC)


async def _build_user_context(db: AsyncSession, user: User) -> tuple[str, bool]:
    try:
        dash = await build_dashboard(db, user.id)
    except Exception:  # noqa: BLE001
        return "", False

    if not dash.platforms and dash.total_solved == 0:
        return (
            f"User name: {user.display_name}. They have not linked any coding platforms yet; "
            "you can remind them they can connect LeetCode/Codeforces/AtCoder/CodeChef on /accounts.",
            False,
        )

    plat_bits = [
        f"{p.platform} (@{p.username}): {p.solved_count} solved"
        + (f", rating {p.rating}" if p.rating is not None else "")
        for p in dash.platforms
    ]
    weak_topics = [t.tag for t in dash.topic_analytics if t.strength == "weak"][:6]
    strong_topics = [t.tag for t in dash.topic_analytics if t.strength == "strong"][:6]
    recent_titles = [
        f"{s.problem_title or s.problem_id} ({s.platform}, {s.difficulty})"
        for s in dash.recent_submissions[:5]
    ]

    summary = (
        f"Current User Stats for {user.display_name}:\n"
        f"- Total solved: {dash.total_solved} (Easy {dash.difficulty_breakdown.easy}, "
        f"Medium {dash.difficulty_breakdown.medium}, Hard {dash.difficulty_breakdown.hard})\n"
        f"- Streak: current {dash.streaks.current_streak}d, longest {dash.streaks.longest_streak}d\n"
        f"- Platforms: {'; '.join(plat_bits) if plat_bits else 'none'}\n"
        f"- Strong topics: {', '.join(strong_topics) if strong_topics else 'not enough data yet'}\n"
        f"- Weak / needs practice topics: {', '.join(weak_topics) if weak_topics else 'not enough data yet'}\n"
        f"- Recent solves: {', '.join(recent_titles) if recent_titles else 'none synced yet'}"
    )
    return summary, True


async def _call_chat_llm(messages: list[dict[str, str]]) -> str:
    api_key, base_url, model = _resolve_llm_target()
    url = base_url if base_url.endswith("/chat/completions") else f"{base_url}/chat/completions"

    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": 0.5,
    }
    async with httpx.AsyncClient(timeout=35.0) as client:
        resp = await client.post(
            url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
        )

    if resp.status_code >= 400:
        logger.warning("Chat LLM HTTP %s: %s", resp.status_code, resp.text[:300])
        raise RuntimeError(f"AI Coach upstream error (HTTP {resp.status_code})")

    data = resp.json()
    choices = data.get("choices") or []
    if not choices:
        raise RuntimeError("AI Coach returned an empty response")
    content = str(((choices[0] or {}).get("message") or {}).get("content") or "").strip()
    if not content:
        raise RuntimeError("AI Coach returned blank content")
    return content


async def generate_chat_reply(
    db: AsyncSession,
    *,
    messages: list[ChatMessageItem],
    user: User | None,
    client_ip: str,
    current_page: str | None = None,
) -> ChatResponse:
    subject_key = f"user:{user.id}" if user is not None else f"ip:{client_ip or 'unknown'}"
    await _enforce_chat_rate_limit(subject_key)

    system_parts = [BASE_SYSTEM_PROMPT]
    if current_page:
        system_parts.append(f"The user is currently viewing route: {current_page}.")

    used_stats = False
    if user is not None:
        stats_ctx, used_stats = await _build_user_context(db, user)
        if stats_ctx:
            system_parts.append(stats_ctx)

    llm_messages: list[dict[str, str]] = [
        {"role": "system", "content": "\n\n".join(system_parts)},
        *[{"role": m.role, "content": m.content} for m in messages[-10:]],
    ]

    try:
        reply = await _call_chat_llm(llm_messages)
    except RoadmapConfigError:
        raise
    return ChatResponse(reply=reply, used_personal_stats=used_stats)
