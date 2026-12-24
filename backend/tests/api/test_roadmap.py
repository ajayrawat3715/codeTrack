"""Tests for AI Learning Roadmap generation, retry, caching, CP stats targeting, and rate limits."""

from __future__ import annotations

from datetime import UTC, datetime
import json

import httpx
import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.core.database import Base, get_db
from app.core.security import create_access_token
from app.main import create_app
from app.models.tables import PlatformAccount, Snapshot, Submission, User
from app.services import roadmap_service


@pytest.mark.asyncio
async def test_roadmap_generation_retry_cache_cp_stats_progress_and_rate_limit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, expire_on_commit=False)

    async def override_get_db():
        async with session_maker() as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_db] = override_get_db

    async with session_maker() as db:
        user1 = User(
            email="roadmap1@codetrack.test",
            password_hash="pbkdf2_sha256$salt$hash",
            display_name="Roadmap One",
        )
        user2 = User(
            email="roadmap2@codetrack.test",
            password_hash="pbkdf2_sha256$salt$hash",
            display_name="Roadmap Two",
        )
        db.add_all([user1, user2])
        await db.commit()
        await db.refresh(user1)
        await db.refresh(user2)

        cf_acc = PlatformAccount(
            user_id=user1.id,
            platform="codeforces",
            username="rm_cf",
            verified=True,
            sync_status="ok",
        )
        lc_acc = PlatformAccount(
            user_id=user1.id,
            platform="leetcode",
            username="rm_lc",
            verified=True,
            sync_status="ok",
        )
        db.add_all([cf_acc, lc_acc])
        await db.commit()
        await db.refresh(cf_acc)
        await db.refresh(lc_acc)

        db.add_all(
            [
                Snapshot(
                    account_id=cf_acc.id,
                    date=datetime.now(tz=UTC).date(),
                    solved_count=85,
                    easy_count=40,
                    medium_count=35,
                    hard_count=10,
                    rating=1280,
                    max_rating=1340,
                ),
                Snapshot(
                    account_id=lc_acc.id,
                    date=datetime.now(tz=UTC).date(),
                    solved_count=110,
                    easy_count=55,
                    medium_count=45,
                    hard_count=10,
                    rating=1620,
                    max_rating=1650,
                ),
                Submission(
                    account_id=cf_acc.id,
                    problem_id="cf:100A",
                    problem_title="DP Intro",
                    difficulty="medium",
                    tags=["dp", "graphs"],
                    solved_at=datetime.now(tz=UTC),
                ),
            ]
        )
        await db.commit()

        token1 = create_access_token(user1.id, user1.email)
        token2 = create_access_token(user2.id, user2.email)

    monkeypatch.setenv("LLM_API_KEY", "test-llm-key")
    monkeypatch.setenv("ROADMAP_RATE_LIMIT_MAX", "2")
    get_settings.cache_clear()

    recorded_calls: list[list[dict[str, str]]] = []
    scripted_replies: list[str] = [
        # 1st attempt invalid JSON (triggers retry)
        "not valid json {",
        # 2nd attempt valid DSA JSON
        json.dumps(
            {
                "field": "Competitive Programming",
                "stages": [
                    {
                        "title": "Dynamic Programming Foundations",
                        "weeks": 3,
                        "topics": ["1D DP", "Knapsack DP"],
                        "project": "Build a DP problem tracker sheet",
                    },
                    {
                        "title": "Graph Algorithms",
                        "weeks": 4,
                        "topics": ["BFS and DFS", "Shortest Paths"],
                        "project": "Implement a pathfinding visualizer CLI",
                    },
                ],
            }
        ),
        # Non-DSA field for user1 (also tests caching for user2)
        json.dumps(
            {
                "field": "System Design",
                "stages": [
                    {
                        "title": "Core Building Blocks",
                        "weeks": 2,
                        "topics": ["Load Balancing", "Caching"],
                        "project": "Design a URL shortener architecture",
                    }
                ],
            }
        ),
        # Unlearnable field error JSON
        json.dumps({"error": "Not a learnable technical or academic field."}),
    ]

    async def fake_call_llm(messages: list[dict[str, str]]) -> str:
        recorded_calls.append(messages)
        return scripted_replies.pop(0)

    monkeypatch.setattr(roadmap_service, "_call_llm_chat", fake_call_llm)

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://testserver",
    ) as client:
        h1 = {"Authorization": f"Bearer {token1}"}
        h2 = {"Authorization": f"Bearer {token2}"}

        # 1. DSA/CP generation: retries once on invalid JSON and sends CF+LC stats
        dsa_res = await client.post(
            "/api/v1/roadmap/generate",
            headers=h1,
            json={"field": "Competitive Programming", "level": "intermediate", "hours_per_week": 12},
        )
        assert dsa_res.status_code == 201
        dsa_data = dsa_res.json()
        assert dsa_data["used_cp_stats"] is True
        assert "dp" in dsa_data["targeted_topics"]
        assert dsa_data["generation_source"] == "llm"
        assert len(recorded_calls) == 2  # initial + 1 retry
        assert roadmap_service.ROADMAP_SYSTEM_PROMPT == recorded_calls[0][0]["content"]
        assert "Codeforces (@rm_cf)" in recorded_calls[0][1]["content"]
        assert "LeetCode (@rm_lc)" in recorded_calls[0][1]["content"]

        # 2. Save progress per user + verify isolation
        rm_id = dsa_data["id"]
        prog_res = await client.patch(
            f"/api/v1/roadmap/{rm_id}/progress",
            headers=h1,
            json={"stage_index": 0, "topic_index": 1, "completed": True},
        )
        assert prog_res.status_code == 200
        assert prog_res.json()["completed_count"] == 1
        assert prog_res.json()["total_topics"] == 4
        assert prog_res.json()["progress_pct"] == 25

        other_res = await client.patch(
            f"/api/v1/roadmap/{rm_id}/progress",
            headers=h2,
            json={"stage_index": 0, "topic_index": 0, "completed": True},
        )
        assert other_res.status_code == 404

        # 3. Generate System Design for user1 (consumes 2nd LLM rate-limit slot)
        sd_res = await client.post(
            "/api/v1/roadmap/generate",
            headers=h1,
            json={"field": "System Design", "level": "beginner", "hours_per_week": 6},
        )
        assert sd_res.status_code == 201
        assert sd_res.json()["used_cp_stats"] is False
        assert len(recorded_calls) == 3

        # 4. Cache hit by user2 for identical (field, level, hours) skips LLM call
        sd_cached = await client.post(
            "/api/v1/roadmap/generate",
            headers=h2,
            json={"field": "  system   design ", "level": "beginner", "hours_per_week": 6},
        )
        assert sd_cached.status_code == 201
        assert sd_cached.json()["generation_source"] == "cache"
        assert len(recorded_calls) == 3

        # 5. Unlearnable field error for user2
        bad_res = await client.post(
            "/api/v1/roadmap/generate",
            headers=h2,
            json={"field": "asdfghjkl123", "level": "beginner", "hours_per_week": 5},
        )
        assert bad_res.status_code == 422
        assert "not a learnable" in bad_res.json()["detail"].lower()

        # 6. Rate limit enforced for user1 (already has 2 LLM calls in window)
        rl_res = await client.post(
            "/api/v1/roadmap/generate",
            headers=h1,
            json={"field": "Rust Systems", "level": "beginner", "hours_per_week": 8},
        )
        assert rl_res.status_code == 429
        assert "Retry-After" in rl_res.headers

        # List returns user1's roadmaps with saved progress intact
        list_res = await client.get("/api/v1/roadmap", headers=h1)
        assert list_res.status_code == 200
        assert len(list_res.json()) == 2

    get_settings.cache_clear()
    await engine.dispose()
