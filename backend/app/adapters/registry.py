"""Adapter registry for resolving platform identifiers to adapter instances."""

from __future__ import annotations

from app.adapters.atcoder import AtCoderAdapter
from app.adapters.base import PlatformAdapter
from app.adapters.codechef import CodeChefAdapter
from app.adapters.codeforces import CodeforcesAdapter
from app.adapters.leetcode import LeetCodeAdapter

SUPPORTED_PLATFORMS = ("codeforces", "leetcode", "codechef", "atcoder")
SUPPORTED_MVP_PLATFORMS = SUPPORTED_PLATFORMS


def get_adapter(platform: str) -> PlatformAdapter:
    """Return an instance of the requested platform adapter."""
    normalized = platform.strip().lower()
    if normalized == "codeforces":
        return CodeforcesAdapter()
    if normalized == "leetcode":
        return LeetCodeAdapter()
    if normalized == "codechef":
        return CodeChefAdapter()
    if normalized == "atcoder":
        return AtCoderAdapter()
    raise ValueError(f"Unsupported platform: {platform}")
