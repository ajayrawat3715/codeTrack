"""Authentication service supporting email/password and Google OAuth."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_access_token,
    hash_password,
    verify_google_id_token,
    verify_password,
)
from app.models.tables import User


async def register_user(
    db: AsyncSession,
    email: str,
    password: str,
    display_name: str,
) -> tuple[User, str]:
    normalized_email = email.strip().lower()
    existing = (
        await db.execute(select(User).where(User.email == normalized_email))
    ).scalar_one_or_none()
    if existing is not None:
        raise ValueError("An account with this email already exists.")

    user = User(
        email=normalized_email,
        password_hash=hash_password(password),
        display_name=display_name.strip(),
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user, create_access_token(user.id, user.email)


async def authenticate_user(db: AsyncSession, email: str, password: str) -> tuple[User, str]:
    normalized_email = email.strip().lower()
    user = (
        await db.execute(select(User).where(User.email == normalized_email))
    ).scalar_one_or_none()
    if user is None or not user.password_hash or not verify_password(password, user.password_hash):
        raise ValueError("Invalid email or password.")
    return user, create_access_token(user.id, user.email)


async def authenticate_google_user(db: AsyncSession, id_token: str) -> tuple[User, str]:
    claims = await verify_google_id_token(id_token)
    user = (
        await db.execute(select(User).where(User.google_sub == claims["sub"]))
    ).scalar_one_or_none()

    if user is None:
        user = (
            await db.execute(select(User).where(User.email == claims["email"]))
        ).scalar_one_or_none()
        if user is not None:
            user.google_sub = claims["sub"]
            if not user.avatar_url and claims.get("picture"):
                user.avatar_url = claims["picture"]
        else:
            user = User(
                email=claims["email"],
                google_sub=claims["sub"],
                display_name=claims["name"],
                avatar_url=claims.get("picture"),
            )
            db.add(user)
        await db.commit()
        await db.refresh(user)

    return user, create_access_token(user.id, user.email)
