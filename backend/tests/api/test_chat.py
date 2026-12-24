"""Tests for the CodeTrack AI Coach chatbot endpoint."""

from __future__ import annotations

import httpx
import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.database import Base, get_db
from app.core.security import create_access_token
from app.main import create_app
from app.models.tables import PlatformAccount, Snapshot, User
from app.services import chat_service


@pytest.mark.asyncio
async def test_chat_visitor_and_personalized_user(monkeypatch: pytest.MonkeyPatch) -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, expire_on_commit=False)
    async with session_maker() as db:
        user = User(
            email="coach@codetrack.test",
            password_hash="pbkdf2_sha256$salt$hash",
            display_name="CoachUser",
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)

        acc = PlatformAccount(
            user_id=user.id,
            platform="leetcode",
            username="coach_lc",
            verified=True,
        )
        db.add(acc)
        await db.commit()
        await db.refresh(acc)

        from datetime import UTC, datetime

        db.add(
            Snapshot(
                account_id=acc.id,
                date=datetime.now(tz=UTC).date(),
                solved_count=120,
                easy_count=50,
                medium_count=60,
                hard_count=10,
                rating=1650,
                max_rating=1700,
                raw_json={},
            )
        )
        await db.commit()

    captured_prompts: list[list[dict[str, str]]] = []

    async def fake_call_chat_llm(messages: list[dict[str, str]]) -> str:
        captured_prompts.append(messages)
        return "Try solving 2 medium graph problems today!"

    monkeypatch.setattr(chat_service, "_call_chat_llm", fake_call_chat_llm)
    chat_service._LOCAL_CHAT_BUCKETS.clear()

    app = create_app()

    async def override_get_db():
        async with session_maker() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    token = create_access_token(user.id, user.email)

    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            # 1. Visitor (unauthenticated) on Get Started page
            visitor_resp = await client.post(
                "/api/v1/chat",
                json={
                    "messages": [{"role": "user", "content": "How does CodeTrack work?"}],
                    "current_page": "/",
                },
            )
            assert visitor_resp.status_code == 200
            assert visitor_resp.json()["used_personal_stats"] is False
            assert "medium graph" in visitor_resp.json()["reply"]

            # 2. Authenticated user gets personalized stats context injected
            auth_resp = await client.post(
                "/api/v1/chat",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "messages": [{"role": "user", "content": "What should I practice?"}],
                    "current_page": "/dashboard",
                },
            )
            assert auth_resp.status_code == 200
            assert auth_resp.json()["used_personal_stats"] is True
            assert "120" in captured_prompts[-1][0]["content"]
            assert "coach_lc" in captured_prompts[-1][0]["content"]
    finally:
        await engine.dispose()
