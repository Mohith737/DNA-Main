from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Any

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import get_settings
from app.db.tenant_scope import register_tenant_scope_events

_engine: AsyncEngine | None = None
_sessionmaker: async_sessionmaker[AsyncSession] | None = None


def get_engine() -> AsyncEngine:
    """
    Get or create the global database engine with connection pooling.

    Connection pooling configuration:
    - pool_size: Number of connections to keep open in the pool (default: 5)
    - max_overflow: Extra connections allowed during high load (default: 10)
    - pool_pre_ping: Test connections before using them (default: True)
      Prevents "connection closed" errors from stale connections
    - pool_recycle: Recycle connections after N seconds (default: 3600)
      Prevents MySQL "has gone away" errors and other timeout issues
    - echo: Log all SQL statements (default: False, enable for debugging)

    SQLite: Uses NullPool automatically (ignores pool settings)
    PostgreSQL: Respects all pool settings
    MySQL: Same as PostgreSQL, consider lower pool_recycle for timeouts
    """
    global _engine
    if _engine is None:
        settings = get_settings()
        register_tenant_scope_events()

        # Build engine configuration
        engine_kwargs: dict[str, Any] = {
            "echo": settings.db_echo,
            "pool_pre_ping": settings.db_pool_pre_ping,
        }

        # SQLite doesn't support connection pooling in the traditional sense
        # It uses NullPool by default for file/in-memory databases
        # Only add pool configuration for real database systems (PostgreSQL, MySQL)
        if "sqlite" not in settings.effective_db_url:
            engine_kwargs.update(
                {
                    "pool_size": settings.db_pool_size,
                    "max_overflow": settings.db_max_overflow,
                    "pool_recycle": settings.db_pool_recycle,
                }
            )

        _engine = create_async_engine(settings.effective_db_url, **engine_kwargs)
    return _engine


def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    global _sessionmaker
    if _sessionmaker is None:
        _sessionmaker = async_sessionmaker(get_engine(), expire_on_commit=False)
    return _sessionmaker


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    session = get_sessionmaker()()
    try:
        yield session
    finally:
        await session.close()
