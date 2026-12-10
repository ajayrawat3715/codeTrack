"""Unit tests for the CodeforcesAdapter using httpx.MockTransport."""

from __future__ import annotations

import httpx
import pytest

from app.adapters.base import ProfileNotFoundError, RateLimitError
from app.adapters.codeforces import CodeforcesAdapter, normalize_cf_difficulty


def test_normalize_cf_difficulty() -> None:
    assert normalize_cf_difficulty(800) == "easy"
    assert normalize_cf_difficulty(1199) == "easy"
    assert normalize_cf_difficulty(1200) == "medium"
    assert normalize_cf_difficulty(1799) == "medium"
    assert normalize_cf_difficulty(1800) == "hard"
    assert normalize_cf_difficulty(2400) == "hard"
    assert normalize_cf_difficulty(None) == "unknown"


@pytest.mark.asyncio
async def test_codeforces_fetch_profile_success() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("user.info"):
            return httpx.Response(
                200,
                json={
                    "status": "OK",
                    "result": [
                        {
                            "handle": "tourist",
                            "rating": 3800,
                            "maxRating": 3979,
                            "firstName": "Gennady codetrack-abc123",
                            "lastName": "Korotkevich",
                            "organization": "ITMO",
                        }
                    ],
                },
            )
        if path.endswith("user.rating"):
            return httpx.Response(
                200,
                json={
                    "status": "OK",
                    "result": [
                        {
                            "contestId": 1950,
                            "contestName": "Codeforces Round 937",
                            "rank": 1,
                            "oldRating": 3700,
                            "newRating": 3800,
                            "ratingUpdateTimeSeconds": 1711641600,
                        }
                    ],
                },
            )
        if path.endswith("user.status"):
            return httpx.Response(
                200,
                json={
                    "status": "OK",
                    "result": [
                        {
                            "creationTimeSeconds": 1711640000,
                            "verdict": "OK",
                            "problem": {
                                "contestId": 1950,
                                "index": "A",
                                "name": "Stair, Peak, or Neither?",
                                "rating": 800,
                                "tags": ["implementation"],
                            },
                        },
                        # Duplicate OK on same problem should be deduplicated
                        {
                            "creationTimeSeconds": 1711640500,
                            "verdict": "OK",
                            "problem": {
                                "contestId": 1950,
                                "index": "A",
                                "name": "Stair, Peak, or Neither?",
                                "rating": 800,
                                "tags": ["implementation"],
                            },
                        },
                        {
                            "creationTimeSeconds": 1711726400,
                            "verdict": "OK",
                            "problem": {
                                "contestId": 1950,
                                "index": "E",
                                "name": "Nearly Shortest Repeating Substring",
                                "rating": 1500,
                                "tags": ["strings", "number theory"],
                            },
                        },
                        {
                            "creationTimeSeconds": 1711727000,
                            "verdict": "WRONG_ANSWER",
                            "problem": {
                                "contestId": 1950,
                                "index": "G",
                                "name": "Shuffling Songs",
                                "rating": 1900,
                                "tags": ["dp"],
                            },
                        },
                    ],
                },
            )
        return httpx.Response(404)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = CodeforcesAdapter(client=client, min_request_interval=0.0)
        profile = await adapter.fetch_profile("tourist")
        verified = await adapter.verify_ownership("tourist", "codetrack-abc123")

    assert verified is True
    assert profile.platform == "codeforces"
    assert profile.username == "tourist"
    assert profile.rating == 3800
    assert profile.max_rating == 3979
    assert profile.solved_count == 2
    assert profile.difficulty_breakdown.easy == 1
    assert profile.difficulty_breakdown.medium == 1
    assert profile.difficulty_breakdown.hard == 0
    assert len(profile.contest_history) == 1
    assert profile.contest_history[0].rating_change == 100
    assert len(profile.daily_activity) == 2


@pytest.mark.asyncio
async def test_codeforces_user_not_found() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"status": "FAILED", "comment": "handles: User with handle nope not found"},
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = CodeforcesAdapter(client=client, min_request_interval=0.0)
        with pytest.raises(ProfileNotFoundError):
            await adapter.fetch_profile("nope")


@pytest.mark.asyncio
async def test_codeforces_rate_limit_raises_after_retries() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(429, headers={"Retry-After": "0"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = CodeforcesAdapter(client=client, min_request_interval=0.0, max_retries=2)
        with pytest.raises(RateLimitError):
            await adapter.fetch_profile("tourist")
