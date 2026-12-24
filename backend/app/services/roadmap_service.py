"""Service layer for AI-generated learning roadmaps, caching, CP stats targeting, and progress."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import hashlib
import json
import logging
import re
from typing import Any

import httpx
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.tables import RoadmapCache, User, UserRoadmap
from app.schemas.roadmap import (
    GenerateRoadmapRequest,
    RoadmapErrorPayload,
    RoadmapPayload,
    RoadmapStagePayload,
    UserRoadmapResponse,
)
from app.services.dashboard_service import build_dashboard

logger = logging.getLogger(__name__)

ROADMAP_SYSTEM_PROMPT = (
    "Create a learning roadmap for the given field, level and weekly hours. "
    "Order stages from prerequisites to advanced. Give each stage a title, duration in weeks, "
    "specific topics and one practical project. Do not include links. "
    'If the input isn\'t a learnable field, return {"error": "..."}. Otherwise return only JSON:\n'
    '{"field": "", "stages": [{"title": "", "weeks": 0, "topics": [""], "project": ""}]}'
)

DSA_CP_KEYWORDS = (
    "dsa",
    "data structure",
    "algorithm",
    "competitive programming",
    "competitive coding",
    "cp",
    "leetcode",
    "codeforces",
    "codechef",
    "atcoder",
    "coding interview",
    "problem solving",
)


class RoadmapConfigError(RuntimeError):
    """Raised when no server-side LLM API key is configured."""


class UnlearnableFieldError(ValueError):
    """Raised when the LLM determines the input field is not learnable."""


class RoadmapValidationError(RuntimeError):
    """Raised when LLM output fails JSON/schema validation after retry."""


class RateLimitExceededError(RuntimeError):
    """Raised when a user exceeds the allowed LLM roadmap generation rate."""

    def __init__(self, message: str, retry_after_seconds: int) -> None:
        super().__init__(message)
        self.retry_after_seconds = retry_after_seconds


def normalize_field_name(field: str) -> str:
    return " ".join(field.strip().lower().split())


def is_dsa_or_cp_field(field: str) -> bool:
    norm = normalize_field_name(field)
    tokens = set(re.findall(r"[a-z0-9]+", norm))
    for kw in DSA_CP_KEYWORDS:
        if " " in kw:
            if kw in norm:
                return True
        elif kw in tokens:
            return True
    return False


def _resolve_llm_target() -> tuple[str, str, str]:
    """Return (api_key, base_url, model) from environment settings."""
    settings = get_settings()
    if settings.LLM_API_KEY and settings.LLM_API_KEY.strip():
        return (
            settings.LLM_API_KEY.strip(),
            (settings.LLM_BASE_URL or "https://api.openai.com/v1").rstrip("/"),
            settings.LLM_MODEL or "gpt-4o-mini",
        )
    if settings.OPENAI_API_KEY and settings.OPENAI_API_KEY.strip():
        return (
            settings.OPENAI_API_KEY.strip(),
            (settings.LLM_BASE_URL or "https://api.openai.com/v1").rstrip("/"),
            settings.LLM_MODEL or "gpt-4o-mini",
        )
    if settings.GEMINI_API_KEY and settings.GEMINI_API_KEY.strip():
        return (
            settings.GEMINI_API_KEY.strip(),
            (settings.LLM_BASE_URL or "https://generativelanguage.googleapis.com/v1beta/openai").rstrip("/"),
            settings.LLM_MODEL or "gemini-3-flash-preview",
        )
    raise RoadmapConfigError(
        "LLM API key is not configured on the server. Set LLM_API_KEY (or OPENAI_API_KEY / GEMINI_API_KEY)."
    )


def _strip_json_fences(raw_text: str) -> str:
    cleaned = raw_text.strip()
    fence_match = re.match(r"^```(?:json)?\s*([\s\S]*?)\s*```$", cleaned, re.IGNORECASE)
    if fence_match:
        return fence_match.group(1).strip()
    return cleaned


def parse_and_validate_roadmap_json(raw_text: str) -> RoadmapPayload | RoadmapErrorPayload:
    """Parse raw LLM text into RoadmapPayload or RoadmapErrorPayload."""
    cleaned = _strip_json_fences(raw_text)
    parsed = json.loads(cleaned)
    if not isinstance(parsed, dict):
        raise ValueError("Response JSON must be an object")

    if "error" in parsed and parsed.get("error"):
        return RoadmapErrorPayload.model_validate({"error": str(parsed["error"])})

    return RoadmapPayload.model_validate(parsed)


async def _call_llm_chat(messages: list[dict[str, str]]) -> str:
    """Call OpenAI-compatible Chat Completions endpoint server-side."""
    api_key, base_url, model = _resolve_llm_target()
    url = base_url if base_url.endswith("/chat/completions") else f"{base_url}/chat/completions"

    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": 0.3,
    }
    if "openai.com" in url or "generativelanguage.googleapis.com" in url:
        payload["response_format"] = {"type": "json_object"}

    async with httpx.AsyncClient(timeout=45.0) as client:
        resp = await client.post(
            url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
        )

    if resp.status_code >= 400:
        detail = resp.text[:300]
        logger.warning("LLM upstream error HTTP %s: %s", resp.status_code, detail)
        raise RoadmapValidationError(f"LLM provider returned HTTP {resp.status_code}")

    data = resp.json()
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RoadmapValidationError("Malformed response structure from LLM provider") from exc

    if not isinstance(content, str) or not content.strip():
        raise RoadmapValidationError("Empty response returned by LLM provider")
    return content


async def _extract_cp_stats_context(
    db: AsyncSession,
    user_id: str,
) -> tuple[str | None, list[str], str]:
    """Build compact Codeforces + LeetCode stats summary & cache signature for DSA/CP fields."""
    dash = await build_dashboard(db, user_id)
    cf_card = next((p for p in dash.platforms if p.platform == "codeforces"), None)
    lc_card = next((p for p in dash.platforms if p.platform == "leetcode"), None)

    if cf_card is None and lc_card is None and not dash.topic_analytics:
        return None, [], "generic"

    weak_topics = [
        t.tag
        for t in sorted(
            [t for t in dash.topic_analytics if t.strength in ("weak", "developing")],
            key=lambda x: (0 if x.strength == "weak" else 1, x.solved_count, x.tag),
        )[:10]
    ]
    strong_topics = [
        t.tag
        for t in dash.topic_analytics
        if t.strength == "strong"
    ][:6]

    lines: list[str] = []
    if cf_card is not None:
        lines.append(
            f"Codeforces (@{cf_card.username}): {cf_card.solved_count} solved, "
            f"rating={cf_card.rating or 'unrated'}, max_rating={cf_card.max_rating or 'unrated'}"
        )
    if lc_card is not None:
        lines.append(
            f"LeetCode (@{lc_card.username}): {lc_card.solved_count} solved "
            f"(Easy={dash.difficulty_breakdown.easy}, Medium={dash.difficulty_breakdown.medium}, "
            f"Hard={dash.difficulty_breakdown.hard}), contest_rating={lc_card.rating or 'unrated'}"
        )
    if weak_topics:
        lines.append(f"Weak/developing topics needing focus: {', '.join(weak_topics)}")
    if strong_topics:
        lines.append(f"Already stronger topics: {', '.join(strong_topics)}")

    if not lines:
        return None, [], "generic"

    sig_payload = {
        "cf_rating_bucket": (cf_card.rating // 200) if (cf_card and cf_card.rating) else None,
        "cf_solved_bucket": (cf_card.solved_count // 25) if cf_card else None,
        "lc_solved_bucket": (lc_card.solved_count // 25) if lc_card else None,
        "weak": weak_topics[:6],
    }
    sig_hash = hashlib.sha256(json.dumps(sig_payload, sort_keys=True).encode()).hexdigest()[:16]
    return "\n".join(lines), weak_topics, f"cp:{sig_hash}"


async def _enforce_generation_rate_limit(db: AsyncSession, user_id: str) -> None:
    """Enforce per-user rate limit on fresh LLM roadmap generations (cache misses)."""
    settings = get_settings()
    window_sec = settings.ROADMAP_RATE_LIMIT_WINDOW_SEC
    max_calls = settings.ROADMAP_RATE_LIMIT_MAX
    cutoff = datetime.now(tz=UTC) - timedelta(seconds=window_sec)

    recent_times = list(
        (
            await db.execute(
                select(UserRoadmap.created_at)
                .where(
                    UserRoadmap.user_id == user_id,
                    UserRoadmap.generation_source == "llm",
                    UserRoadmap.created_at >= cutoff,
                )
                .order_by(UserRoadmap.created_at.asc())
            )
        ).scalars()
    )
    if len(recent_times) >= max_calls:
        oldest = recent_times[0]
        if oldest.tzinfo is None:
            oldest = oldest.replace(tzinfo=UTC)
        retry_after = max(1, int((oldest + timedelta(seconds=window_sec) - datetime.now(tz=UTC)).total_seconds()))
        raise RateLimitExceededError(
            f"Rate limit reached: you can generate up to {max_calls} new roadmaps per hour. "
            f"Try again in {max(1, (retry_after + 59) // 60)} minute(s).",
            retry_after_seconds=retry_after,
        )


async def _generate_with_single_retry(
    field: str,
    level: str,
    hours_per_week: int,
    cp_stats_summary: str | None,
) -> RoadmapPayload:
    """Call LLM with required prompt, validate JSON, and retry once if invalid."""
    user_parts = [
        f"Field: {field}",
        f"Level: {level}",
        f"Hours per week: {hours_per_week}",
    ]
    if cp_stats_summary:
        user_parts.append(
            "User's Codeforces and LeetCode stats (tailor stages and topics to target the weak topics below):\n"
            + cp_stats_summary
        )

    messages: list[dict[str, str]] = [
        {"role": "system", "content": ROADMAP_SYSTEM_PROMPT},
        {"role": "user", "content": "\n".join(user_parts)},
    ]

    last_error: Exception | None = None
    for attempt in range(2):
        raw_reply = await _call_llm_chat(messages)
        try:
            validated = parse_and_validate_roadmap_json(raw_reply)
        except (json.JSONDecodeError, ValidationError, ValueError) as exc:
            last_error = exc
            logger.warning("Roadmap JSON validation failed on attempt %s: %s", attempt + 1, exc)
            if attempt == 0:
                messages.append({"role": "assistant", "content": raw_reply})
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            f"Your previous response was invalid ({exc}). "
                            "Return ONLY valid raw JSON matching the exact schema with no markdown fences and no links."
                        ),
                    }
                )
                continue
            break

        if isinstance(validated, RoadmapErrorPayload):
            raise UnlearnableFieldError(validated.error)
        return validated

    raise RoadmapValidationError(
        f"Could not generate a valid roadmap format after retrying ({last_error}). Please try again."
    )


def _to_roadmap_response(row: UserRoadmap) -> UserRoadmapResponse:
    raw_stages = row.stages_json.get("stages", []) if isinstance(row.stages_json, dict) else []
    stages = [RoadmapStagePayload.model_validate(s) for s in raw_stages]
    total_topics = sum(len(s.topics) for s in stages)

    valid_keys = {
        f"{s_idx}:{t_idx}"
        for s_idx, stage in enumerate(stages)
        for t_idx in range(len(stage.topics))
    }
    raw_keys = row.completed_topics.get("keys", []) if isinstance(row.completed_topics, dict) else []
    completed_keys = sorted({str(k) for k in raw_keys if str(k) in valid_keys})
    completed_count = len(completed_keys)
    progress_pct = round((completed_count / total_topics) * 100) if total_topics > 0 else 0

    return UserRoadmapResponse(
        id=row.id,
        field=row.field,
        level=row.level,
        hours_per_week=row.hours_per_week,
        stages=stages,
        completed_topic_keys=completed_keys,
        completed_count=completed_count,
        total_topics=total_topics,
        progress_pct=progress_pct,
        targeted_topics=list(row.targeted_topics or []),
        used_cp_stats=row.used_cp_stats,
        generation_source=row.generation_source,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


async def list_user_roadmaps(db: AsyncSession, user: User) -> list[UserRoadmapResponse]:
    rows = list(
        (
            await db.execute(
                select(UserRoadmap)
                .where(UserRoadmap.user_id == user.id)
                .order_by(UserRoadmap.created_at.desc())
            )
        ).scalars()
    )
    return [_to_roadmap_response(r) for r in rows]


async def generate_and_save_roadmap(
    db: AsyncSession,
    user: User,
    payload: GenerateRoadmapRequest,
) -> UserRoadmapResponse:
    settings = get_settings()
    norm_field = normalize_field_name(payload.field)
    now = datetime.now(tz=UTC)

    cp_summary: str | None = None
    targeted_topics: list[str] = []
    stats_signature = "generic"

    if is_dsa_or_cp_field(payload.field):
        cp_summary, targeted_topics, stats_signature = await _extract_cp_stats_context(db, user.id)

    cached = (
        await db.execute(
            select(RoadmapCache).where(
                RoadmapCache.normalized_field == norm_field,
                RoadmapCache.level == payload.level,
                RoadmapCache.hours_per_week == payload.hours_per_week,
                RoadmapCache.stats_signature == stats_signature,
                RoadmapCache.expires_at > now,
            )
        )
    ).scalar_one_or_none()

    if cached is not None:
        cached.hit_count += 1
        user_row = UserRoadmap(
            user_id=user.id,
            field=cached.display_field,
            level=payload.level,
            hours_per_week=payload.hours_per_week,
            stages_json=cached.stages_json,
            completed_topics={"keys": []},
            targeted_topics=list(cached.targeted_topics or targeted_topics),
            used_cp_stats=bool(cp_summary),
            generation_source="cache",
        )
        db.add(user_row)
        await db.commit()
        await db.refresh(user_row)
        return _to_roadmap_response(user_row)

    await _enforce_generation_rate_limit(db, user.id)

    generated = await _generate_with_single_retry(
        field=payload.field.strip(),
        level=payload.level,
        hours_per_week=payload.hours_per_week,
        cp_stats_summary=cp_summary,
    )
    stages_blob = {"stages": [s.model_dump() for s in generated.stages]}

    existing_expired = (
        await db.execute(
            select(RoadmapCache).where(
                RoadmapCache.normalized_field == norm_field,
                RoadmapCache.level == payload.level,
                RoadmapCache.hours_per_week == payload.hours_per_week,
                RoadmapCache.stats_signature == stats_signature,
            )
        )
    ).scalar_one_or_none()
    expires_at = now + timedelta(days=settings.ROADMAP_CACHE_TTL_DAYS)
    if existing_expired is not None:
        existing_expired.display_field = generated.field[:200]
        existing_expired.stages_json = stages_blob
        existing_expired.targeted_topics = targeted_topics
        existing_expired.expires_at = expires_at
    else:
        db.add(
            RoadmapCache(
                normalized_field=norm_field,
                level=payload.level,
                hours_per_week=payload.hours_per_week,
                stats_signature=stats_signature,
                display_field=generated.field[:200],
                stages_json=stages_blob,
                targeted_topics=targeted_topics,
                expires_at=expires_at,
            )
        )

    user_row = UserRoadmap(
        user_id=user.id,
        field=generated.field[:200],
        level=payload.level,
        hours_per_week=payload.hours_per_week,
        stages_json=stages_blob,
        completed_topics={"keys": []},
        targeted_topics=targeted_topics,
        used_cp_stats=bool(cp_summary),
        generation_source="llm",
    )
    db.add(user_row)
    await db.commit()
    await db.refresh(user_row)
    return _to_roadmap_response(user_row)


async def toggle_roadmap_topic(
    db: AsyncSession,
    user: User,
    roadmap_id: str,
    stage_index: int,
    topic_index: int,
    completed: bool,
) -> UserRoadmapResponse:
    row = (
        await db.execute(
            select(UserRoadmap).where(
                UserRoadmap.id == roadmap_id,
                UserRoadmap.user_id == user.id,
            )
        )
    ).scalar_one_or_none()
    if row is None:
        raise LookupError("Roadmap not found")

    stages = row.stages_json.get("stages", []) if isinstance(row.stages_json, dict) else []
    if stage_index >= len(stages):
        raise ValueError("Invalid stage index")
    topics = stages[stage_index].get("topics", [])
    if topic_index >= len(topics):
        raise ValueError("Invalid topic index")

    key = f"{stage_index}:{topic_index}"
    existing_keys = set(
        str(k) for k in (row.completed_topics.get("keys", []) if isinstance(row.completed_topics, dict) else [])
    )
    if completed:
        existing_keys.add(key)
    else:
        existing_keys.discard(key)

    row.completed_topics = {"keys": sorted(existing_keys)}
    row.updated_at = datetime.now(tz=UTC)
    await db.commit()
    await db.refresh(row)
    return _to_roadmap_response(row)


async def delete_user_roadmap(db: AsyncSession, user: User, roadmap_id: str) -> None:
    row = (
        await db.execute(
            select(UserRoadmap).where(
                UserRoadmap.id == roadmap_id,
                UserRoadmap.user_id == user.id,
            )
        )
    ).scalar_one_or_none()
    if row is None:
        raise LookupError("Roadmap not found")
    await db.delete(row)
    await db.commit()
