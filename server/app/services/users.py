from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import User


async def list_users_by_domain(session: AsyncSession, domain: str) -> list[User]:
    normalized = domain.strip().lower()
    if not normalized:
        return []
    pattern = f"%@{normalized}"
    result = await session.execute(select(User).where(func.lower(User.email).like(pattern)))
    return list(result.scalars().all())
