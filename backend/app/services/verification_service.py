"""Service for linking platform accounts and verifying bio ownership."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import secrets
from urllib.parse import urlparse

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.base import AdapterError, ProfileNotFoundError
from app.adapters.registry import get_adapter
from app.models.tables import PlatformAccount, User


def generate_verification_code() -> str:
    """Generate a short, distinctive verification token for profile bios."""
    return f"codetrack-{secrets.token_hex(4)}"


def normalize_platform_username(platform: str, raw_username: str) -> str:
    """Extract a clean handle when users paste a full profile URL or @username."""
    cleaned = raw_username.strip()
    if not cleaned:
        return ""

    if cleaned.startswith(("http://", "https://")) or any(
        domain in cleaned.lower()
        for domain in ("leetcode.com/", "codeforces.com/", "atcoder.jp/", "codechef.com/")
    ):
        to_parse = cleaned if cleaned.startswith(("http://", "https://")) else f"https://{cleaned}"
        parsed = urlparse(to_parse)
        segments = [seg.strip() for seg in parsed.path.split("/") if seg.strip()]
        if segments:
            prefixes = {
                "leetcode": {"u", "profile"},
                "codeforces": {"profile"},
                "atcoder": {"users"},
                "codechef": {"users"},
            }.get(platform, set())
            if len(segments) >= 2 and segments[0].lower() in prefixes:
                cleaned = segments[1]
            else:
                cleaned = segments[-1]

    return cleaned.lstrip("@").strip("/")


def build_verification_instructions(platform: str, code: str) -> str:
    """Return platform-specific instructions telling the user where to paste the code."""
    if platform == "codeforces":
        return (
            f"Add '{code}' to your Codeforces First Name, Last Name, or Organization "
            "at https://codeforces.com/settings/social, then click Verify."
        )
    if platform == "leetcode":
        return (
            f"Add '{code}' to your LeetCode Name or Bio/Summary "
            "at https://leetcode.com/profile/, then click Verify."
        )
    if platform == "atcoder":
        return (
            f"Add '{code}' to your AtCoder Affiliation or Name "
            "at https://atcoder.jp/settings, then click Verify."
        )
    if platform == "codechef":
        return (
            f"Add '{code}' to your CodeChef Name, City, or About Me "
            "at https://www.codechef.com/users/edit, then click Verify."
        )
    return f"Add '{code}' to your public {platform} bio, then click Verify."


async def link_platform_account(
    db: AsyncSession,
    user: User,
    platform: str,
    username: str,
) -> PlatformAccount:
    """Create or update a user's platform link and generate a fresh verification code."""
    clean_username = normalize_platform_username(platform, username)
    if not clean_username:
        raise ValueError("Username cannot be empty")

    # Prevent claiming a handle already verified by another user
    conflict_stmt = select(PlatformAccount).where(
        PlatformAccount.platform == platform,
        func.lower(PlatformAccount.username) == clean_username.lower(),
        PlatformAccount.verified.is_(True),
        PlatformAccount.user_id != user.id,
    )
    conflict = (await db.execute(conflict_stmt)).scalar_one_or_none()
    if conflict is not None:
        raise ValueError(f"{platform.title()} handle '{clean_username}' is already verified by another user.")

    stmt = select(PlatformAccount).where(
        PlatformAccount.user_id == user.id,
        PlatformAccount.platform == platform,
    )
    account = (await db.execute(stmt)).scalar_one_or_none()

    code = generate_verification_code()
    expires_at = datetime.now(tz=UTC) + timedelta(hours=24)

    if account is None:
        account = PlatformAccount(
            user_id=user.id,
            platform=platform,
            username=clean_username,
            verified=False,
            verification_code=code,
            verification_expires_at=expires_at,
            sync_status="pending",
        )
        db.add(account)
    else:
        # Changing handle resets verification status
        if account.username.lower() != clean_username.lower():
            account.verified = False
            account.verified_at = None
            account.sync_status = "pending"
            account.last_synced_at = None
            account.last_error = None
        account.username = clean_username
        if not account.verified:
            account.verification_code = code
            account.verification_expires_at = expires_at

    await db.commit()
    await db.refresh(account)
    return account


async def verify_platform_ownership(
    db: AsyncSession,
    account: PlatformAccount,
) -> tuple[bool, str]:
    """Check whether the generated verification code is present on the public profile."""
    if account.verified:
        return True, "Account is already verified."

    if not account.verification_code:
        return False, "No verification code exists for this account. Re-link to generate one."

    now = datetime.now(tz=UTC)
    if account.verification_expires_at:
        exp = account.verification_expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=UTC)
        if now > exp:
            account.verification_code = generate_verification_code()
            account.verification_expires_at = now + timedelta(hours=24)
            await db.commit()
            return False, "Verification code expired; a fresh code has been generated."

    # Auto-normalize previously stored profile URLs / @handles before verifying
    normalized = normalize_platform_username(account.platform, account.username)
    if normalized and normalized != account.username:
        account.username = normalized
        await db.flush()

    # Re-check verified handle uniqueness just before finalizing
    conflict_stmt = select(PlatformAccount).where(
        PlatformAccount.platform == account.platform,
        func.lower(PlatformAccount.username) == account.username.lower(),
        PlatformAccount.verified.is_(True),
        PlatformAccount.id != account.id,
    )
    if (await db.execute(conflict_stmt)).scalar_one_or_none() is not None:
        return False, f"Handle '{account.username}' is already verified by another user."

    adapter = get_adapter(account.platform)
    try:
        matched = await adapter.verify_ownership(account.username, account.verification_code)
    except ProfileNotFoundError:
        return False, f"Could not find {account.platform} user '{account.username}'."
    except AdapterError as exc:
        return False, f"Could not reach {account.platform} right now: {exc}"

    if not matched:
        return (
            False,
            f"Verification code '{account.verification_code}' was not found in your public {account.platform} profile yet.",
        )

    account.verified = True
    account.verified_at = now
    account.verification_code = None
    account.verification_expires_at = None
    await db.commit()
    await db.refresh(account)
    return True, f"{account.platform.title()} account '{account.username}' verified!"
