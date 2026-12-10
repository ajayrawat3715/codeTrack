"""Tests for Student Academic & Non-Academic profile API and public profile integration."""

from __future__ import annotations

import httpx
import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.database import Base, get_db
from app.core.security import create_access_token
from app.main import create_app
from app.models.tables import User


@pytest.mark.asyncio
async def test_student_academic_and_non_academic_routes() -> None:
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
        user = User(
            email="student_prof@codetrack.test",
            password_hash="pbkdf2_sha256$salt$hash",
            display_name="Riya",
            public_username="riya_dev",
            is_public=True,
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
        token = create_access_token(user.id, user.email)

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://testserver",
    ) as client:
        headers = {"Authorization": f"Bearer {token}"}

        # Initial empty profile
        res0 = await client.get("/api/v1/student-profile", headers=headers)
        assert res0.status_code == 200
        assert res0.json()["completeness_pct"] == 0

        # Save academic & non-academic details
        put_res = await client.put(
            "/api/v1/student-profile",
            headers=headers,
            json={
                "institution": "NIT Trichy",
                "degree": "B.Tech",
                "branch": "Computer Science",
                "current_year": "3rd Year",
                "graduation_year": 2027,
                "gpa": "9.1 / 10",
                "coursework": ["DSA", "OS", "DBMS", "dsa"],
                "bio_headline": "Full-stack & CP enthusiast",
                "clubs": ["ACM Chapter"],
                "hobbies": ["Badminton", "Chess"],
                "github_url": "https://github.com/riya",
                "show_on_public_profile": True,
            },
        )
        assert put_res.status_code == 200
        body = put_res.json()
        assert body["institution"] == "NIT Trichy"
        assert body["coursework"] == ["DSA", "OS", "DBMS"]  # deduplicated
        assert body["completeness_pct"] == 80

        # Add 1 academic achievement and 1 non-academic hackathon
        a1 = await client.post(
            "/api/v1/student-profile/activities",
            headers=headers,
            json={
                "section": "academic",
                "category": "dean_list",
                "title": "Dean's Merit List",
                "organization": "NIT Trichy",
                "period": "2025",
            },
        )
        assert a1.status_code == 201

        a2 = await client.post(
            "/api/v1/student-profile/activities",
            headers=headers,
            json={
                "section": "non_academic",
                "category": "hackathon",
                "title": "Smart India Hackathon Finalist",
                "role": "Team Lead",
                "period": "2026",
            },
        )
        assert a2.status_code == 201
        act2_id = a2.json()["id"]

        res_full = await client.get("/api/v1/student-profile", headers=headers)
        assert res_full.json()["completeness_pct"] == 100
        assert len(res_full.json()["activities"]) == 2

        # Public profile includes student_profile
        pub_res = await client.get("/api/v1/public/riya_dev")
        assert pub_res.status_code == 200
        assert pub_res.json()["student_profile"]["institution"] == "NIT Trichy"

        # Delete activity
        del_res = await client.delete(
            f"/api/v1/student-profile/activities/{act2_id}",
            headers=headers,
        )
        assert del_res.status_code == 204

    await engine.dispose()
