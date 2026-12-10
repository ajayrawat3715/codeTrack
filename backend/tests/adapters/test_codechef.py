"""Unit tests for the CodeChefAdapter using httpx.MockTransport."""

from __future__ import annotations

import httpx
import pytest

from app.adapters.base import ProfileNotFoundError, RateLimitError
from app.adapters.codechef import CodeChefAdapter


@pytest.mark.asyncio
async def test_codechef_fetch_profile_and_verify() -> None:
    sample_html = """
    <html>
      <body>
        <div class="user-details-container">
          <label>About Me:</label><span>codetrack-cc77</span>
        </div>
        <div class="rating-number">1842</div>
        <small>Highest Rating 1910</small>
        <h3>Total Problems Solved: 134</h3>
        <script>
          var all_rating = [
            {"code":"START150","name":"Starters 150","rank":"42","rating":"1790","end_date":"2026-11-15 22:00:00"},
            {"code":"START151","name":"Starters 151","rank":"18","rating":"1842","end_date":"2026-11-22 22:00:00"}
          ];
          var userDailySubmissionsStats = [
            {"date":"2026-12-08","value":3},
            {"date":"2026-12-09","value":2}
          ];
        </script>
      </body>
    </html>
    """

    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=sample_html)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = CodeChefAdapter(client=client)
        assert await adapter.verify_ownership("chef_demo", "codetrack-cc77") is True
        profile = await adapter.fetch_profile("chef_demo")

    assert profile.platform == "codechef"
    assert profile.rating == 1842
    assert profile.max_rating == 1910
    assert profile.solved_count == 134
    assert len(profile.contest_history) == 2
    assert profile.contest_history[1].rating_change == 52
    assert len(profile.daily_activity) == 2


@pytest.mark.asyncio
async def test_codechef_not_found_and_rate_limit() -> None:
    def not_found_handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(404)

    async with httpx.AsyncClient(transport=httpx.MockTransport(not_found_handler)) as client:
        adapter = CodeChefAdapter(client=client)
        with pytest.raises(ProfileNotFoundError):
            await adapter.fetch_profile("missing")

    def gated_handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(403)

    async with httpx.AsyncClient(transport=httpx.MockTransport(gated_handler)) as client:
        adapter = CodeChefAdapter(client=client, max_retries=1)
        with pytest.raises(RateLimitError):
            await adapter.fetch_profile("chef_demo")
