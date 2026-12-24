"""Unit tests for the LeetCodeAdapter using httpx.MockTransport."""

from __future__ import annotations

import json

import httpx
import pytest

from app.adapters.base import ProfileNotFoundError, UpstreamUnavailableError
from app.adapters.leetcode import LeetCodeAdapter


@pytest.mark.asyncio
async def test_leetcode_fetch_profile_and_verify() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        return httpx.Response(
            200,
            json={
                "data": {
                    "matchedUser": {
                        "username": "alice_lc",
                        "profile": {
                            "realName": "Alice",
                            "aboutMe": "Competitive coder codetrack-9999",
                        },
                        "submitStatsGlobal": {
                            "acSubmissionNum": [
                                {"difficulty": "All", "count": 150},
                                {"difficulty": "Easy", "count": 70},
                                {"difficulty": "Medium", "count": 60},
                                {"difficulty": "Hard", "count": 20},
                            ]
                        },
                        "userCalendar": {
                            "submissionCalendar": json.dumps({"1711670400": 4, "1711756800": 2})
                        },
                    },
                    "userContestRanking": {"rating": 1845.6, "attendedContestsCount": 12},
                    "userContestRankingHistory": [
                        {
                            "attended": True,
                            "rating": 1620.2,
                            "ranking": 1200,
                            "contest": {"title": "Weekly Contest 390", "startTime": 1711249200},
                        },
                        {
                            "attended": False,
                            "rating": 1620.2,
                            "ranking": 0,
                            "contest": {"title": "Weekly Contest 391", "startTime": 1711854000},
                        },
                    ],
                    "recentAcSubmissionList": [
                        {
                            "id": "12345",
                            "title": "Two Sum",
                            "titleSlug": "two-sum",
                            "timestamp": "1711756800",
                        }
                    ],
                }
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = LeetCodeAdapter(client=client)
        profile = await adapter.fetch_profile("alice_lc")
        verified = await adapter.verify_ownership("alice_lc", "codetrack-9999")

    assert verified is True
    assert profile.platform == "leetcode"
    assert profile.solved_count == 150
    assert profile.difficulty_breakdown.easy == 70
    assert profile.difficulty_breakdown.medium == 60
    assert profile.difficulty_breakdown.hard == 20
    assert profile.rating == 1846
    assert len(profile.contest_history) == 1
    assert profile.contest_history[0].rating_change == 120
    assert len(profile.daily_activity) == 2
    assert profile.daily_activity[0].submission_count == 4
    assert len(profile.submissions) == 1
    assert profile.submissions[0].problem_id == "lc:two-sum"


@pytest.mark.asyncio
async def test_leetcode_enriches_submission_difficulty_and_tags() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        if "getUserProfileAndContests" in body.get("query", ""):
            return httpx.Response(
                200,
                json={
                    "data": {
                        "matchedUser": {
                            "username": "alice_lc",
                            "profile": {"realName": "Alice", "aboutMe": ""},
                            "submitStatsGlobal": {"acSubmissionNum": [{"difficulty": "All", "count": 1}]},
                            "userCalendar": {"submissionCalendar": "{}"},
                        },
                        "userContestRanking": None,
                        "userContestRankingHistory": [],
                        "recentAcSubmissionList": [
                            {
                                "id": "1",
                                "title": "Set Matrix Zeroes",
                                "titleSlug": "set-matrix-zeroes",
                                "timestamp": "1711756800",
                            }
                        ],
                    }
                },
            )
        return httpx.Response(
            200,
            json={
                "data": {
                    "q0": {
                        "difficulty": "Medium",
                        "topicTags": [{"name": "Array"}, {"name": "Matrix"}],
                    }
                }
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        profile = await LeetCodeAdapter(client=client).fetch_profile("alice_lc")

    assert len(profile.submissions) == 1
    assert profile.submissions[0].difficulty == "medium"
    assert profile.submissions[0].tags == ["Array", "Matrix"]


@pytest.mark.asyncio
async def test_leetcode_user_not_found() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"data": {"matchedUser": None}})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = LeetCodeAdapter(client=client)
        with pytest.raises(ProfileNotFoundError):
            await adapter.fetch_profile("missing_user")


@pytest.mark.asyncio
async def test_leetcode_malformed_payload_isolated() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"errors": [{"message": "GraphQL error"}]})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = LeetCodeAdapter(client=client, max_retries=1)
        with pytest.raises(UpstreamUnavailableError):
            await adapter.fetch_profile("alice_lc")
