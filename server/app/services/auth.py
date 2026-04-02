from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.db.models import User


async def get_or_create_oauth_user(
    session: AsyncSession, email: str, full_name: str, oauth_sub: str
) -> User:
    result = await session.execute(select(User).where(User.oauth_sub == oauth_sub))
    user = result.scalar_one_or_none()
    if user:
        if not user.is_active:
            raise AppError("User is inactive", code="inactive_user", status_code=403)
        return user

    # fallback to email match
    result = await session.execute(select(User).where(User.email == email))
    existing = result.scalar_one_or_none()
    if existing:
        existing.oauth_sub = oauth_sub
        existing.auth_provider = "google"
        await session.commit()
        await session.refresh(existing)
        return existing

    user = User(email=email, full_name=full_name, oauth_sub=oauth_sub, auth_provider="google")
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


async def get_or_create_email_user(
    session: AsyncSession,
    email: str,
    full_name: str | None = None,
) -> User:
    result = await session.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    if user:
        if not user.is_active:
            raise AppError("User is inactive", code="inactive_user", status_code=403)
        if full_name and user.full_name != full_name:
            user.full_name = full_name
            await session.commit()
            await session.refresh(user)
        return user

    user = User(
        email=email,
        full_name=full_name or email.split("@")[0].title(),
        auth_provider="google",
        oauth_sub=None,
        is_active=True,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user
