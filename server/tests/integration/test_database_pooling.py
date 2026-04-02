from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session, get_engine, get_sessionmaker

SELECT_UNCOMMITTED = "SELECT value FROM pool_test_items WHERE value='Uncommitted'"
INSERT_ROLLBACK_CANDIDATE = "INSERT INTO pool_test_items (value) VALUES ('Rollback Candidate')"


@pytest.mark.asyncio
async def test_engine_and_sessionmaker_are_singletons() -> None:
    assert get_engine() is get_engine()
    assert get_sessionmaker() is get_sessionmaker()


@pytest.mark.asyncio
async def test_get_db_session_closes_session_after_use(monkeypatch: pytest.MonkeyPatch) -> None:
    close_calls: list[AsyncSession] = []
    original_close = AsyncSession.close

    async def _spy_close(session: AsyncSession) -> None:
        close_calls.append(session)
        await original_close(session)

    monkeypatch.setattr(AsyncSession, "close", _spy_close)

    session_gen: AsyncGenerator[AsyncSession, None] = get_db_session()
    session = await anext(session_gen)
    await session_gen.aclose()

    assert close_calls == [session]


@pytest.mark.asyncio
async def test_session_recovers_after_statement_error(db_session: AsyncSession) -> None:
    with pytest.raises(SQLAlchemyError):
        await db_session.execute(text("SELECT * FROM table_that_does_not_exist"))

    await db_session.rollback()
    result = await db_session.execute(text("SELECT 1"))
    assert result.scalar() == 1


@pytest.mark.asyncio
async def test_uncommitted_write_isolation_between_sessions() -> None:
    sessionmaker = get_sessionmaker()
    async with sessionmaker() as writer, sessionmaker() as reader:
        await writer.execute(
            text(
                "CREATE TABLE IF NOT EXISTS pool_test_items "
                "(id INTEGER PRIMARY KEY, value TEXT NOT NULL)"
            )
        )
        await writer.execute(text("DELETE FROM pool_test_items"))
        await writer.commit()

        await writer.execute(text("INSERT INTO pool_test_items (value) VALUES ('Uncommitted')"))
        await writer.flush()

        visible_before_commit = await reader.execute(text(SELECT_UNCOMMITTED))
        assert visible_before_commit.scalars().all() == []

        await writer.commit()

        visible_after_commit = await reader.execute(text(SELECT_UNCOMMITTED))
        assert len(visible_after_commit.scalars().all()) == 1


@pytest.mark.asyncio
async def test_rollback_discards_pending_write_for_subsequent_sessions() -> None:
    sessionmaker = get_sessionmaker()
    async with sessionmaker() as writer:
        await writer.execute(
            text(
                "CREATE TABLE IF NOT EXISTS pool_test_items "
                "(id INTEGER PRIMARY KEY, value TEXT NOT NULL)"
            )
        )
        await writer.execute(text("DELETE FROM pool_test_items"))
        await writer.commit()
        await writer.execute(text(INSERT_ROLLBACK_CANDIDATE))
        await writer.rollback()

    async with sessionmaker() as reader:
        rows = await reader.execute(
            text("SELECT value FROM pool_test_items WHERE value='Rollback Candidate'")
        )
        assert rows.scalars().all() == []
