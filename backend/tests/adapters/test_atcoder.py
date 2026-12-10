"""Unit tests for the AtCoderAdapter using httpx.MockTransport."""

from __future__ import annotations

import httpx
import pytest

from app.adapters.atcoder import AtCoderAdapter, normalize_atcoder_difficulty
from app.adapters.base import ProfileNotFoundError


def test_normalize_atcoder_difficulty() -> None:
    assert normalize_atcoder_difficulty(700) == "easy"
    assert normalize_atcoder_difficulty(1450) == "medium"
    assert normalize_atcoder_difficulty(2100) == "hard"
    assert normalize_atcoder_difficulty(None, "abc350_a") == "easy"
    assert normalize_atcoder_difficulty(None, "abc350_d") == "medium"
    assert normalize_atcoder_difficulty(None, "abc350_f") == "hard"


@pytest.mark.asyncio
async def test_atcoder_fetch_profile_and_verify() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url.endswith("/users/chokudai"):
            return httpx.Response(
                200,
                text="<html><body><td>Affiliation</td><td>AtCoder codetrack-ac12</td></body></html>",
            )
        if url.endswith("/users/chokudai/history/json"):
            return httpx.Response(
                200,
                json=[
                    {
                        "IsRated": True,
                        "Place": 5,
                        "OldRating": 2500,
                        "NewRating": 2610,
                        "EndTime": "2026-12-01T14:00:00+09:00",
                        "ContestName": "AtCoder Beginner Contest 380",
                        "ContestScreenName": "abc380",
                    }
                ],
            )
        if "kenkoooo.com/atcoder/atcoder-api/v3/user/submissions" in url:
            return httpx.Response(
                200,
                json=[
                    {
                        "epoch_second": 1796100000,
                        "problem_id": "abc380_a",
                        "contest_id": "abc380",
                        "result": "AC",
                    },
                    {
                        "epoch_second": 1796100100,
                        "problem_id": "abc380_a",
                        "contest_id": "abc380",
                        "result": "AC",
                    },
                    {
                        "epoch_second": 1796100200,
                        "problem_id": "abc380_e",
                        "contest_id": "abc380",
                        "result": "WA",
                    },
                ],
            )
        if "problem-models.json" in url:
            return httpx.Response(
                200,
                json={"abc380_a": {"difficulty": 250}},
            )
        return httpx.Response(404)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = AtCoderAdapter(client=client)
        assert await adapter.verify_ownership("chokudai", "codetrack-ac12") is True
        profile = await adapter.fetch_profile("chokudai")

    assert profile.platform == "atcoder"
    assert profile.rating == 2610
    assert profile.max_rating == 2610
    assert profile.solved_count == 1
    assert profile.difficulty_breakdown.easy == 1
    assert len(profile.contest_history) == 1
    assert profile.contest_history[0].rating_change == 110


@pytest.mark.asyncio
async def test_atcoder_user_not_found() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(404)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = AtCoderAdapter(client=client)
        with pytest.raises(ProfileNotFoundError):
            await adapter.fetch_profile("nobody_here")
