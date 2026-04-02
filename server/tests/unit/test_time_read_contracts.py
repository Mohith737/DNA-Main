from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy import delete, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.time_read_contracts import (
    ListTimeTimesheetEntryRollupRequest,
    ListTimeTimesheetStatusRequest,
)
from app.db.models import TimesheetEntry, TimesheetStatus, TimesheetWeek
from app.domains.timesheets.read_contracts_service import (
    _build_rollup_query,
    _build_status_query,
    list_timesheet_entry_rollup_contract,
    list_timesheet_status_contract,
)
from tests.reference.factories import TenantFixtureFactory


async def _create_contract_views(session: AsyncSession) -> None:
    await session.execute(text("DROP VIEW IF EXISTS vw_time_timesheet_entry_rollup_v1"))
    await session.execute(text("DROP VIEW IF EXISTS vw_time_timesheet_status_v1"))
    await session.execute(
        text(
            """
            CREATE VIEW vw_time_timesheet_status_v1 AS
            SELECT
                tw.tenant_id AS tenant_id,
                tw.user_id AS user_id,
                tw.week_start AS week_start,
                tw.status AS status,
                COALESCE(SUM(te.minutes), 0) AS total_minutes,
                COUNT(te.id) AS entry_count
            FROM timesheet_weeks tw
            LEFT JOIN timesheet_entries te
                ON te.user_id = tw.user_id
               AND te.work_date >= tw.week_start
               AND te.work_date <= date(tw.week_start, '+6 day')
            GROUP BY tw.tenant_id, tw.user_id, tw.week_start, tw.status
            """
        )
    )
    await session.execute(
        text(
            """
            CREATE VIEW vw_time_timesheet_entry_rollup_v1 AS
            SELECT
                te.tenant_id AS tenant_id,
                te.user_id AS user_id,
                date(
                    te.work_date,
                    '-' || ((strftime('%w', te.work_date) + 6) % 7) || ' day'
                ) AS week_start,
                te.project_id AS project_id,
                SUM(te.minutes) AS total_minutes,
                COUNT(te.id) AS entry_count
            FROM timesheet_entries te
            GROUP BY te.tenant_id, te.user_id, week_start, te.project_id
            """
        )
    )
    await session.commit()


@pytest.mark.asyncio
async def test_time_status_view_schema_is_stable(db_session: AsyncSession) -> None:
    await _create_contract_views(db_session)

    cols = (
        (await db_session.execute(text("PRAGMA table_info(vw_time_timesheet_status_v1)")))
        .mappings()
        .all()
    )
    assert [col["name"] for col in cols] == [
        "tenant_id",
        "user_id",
        "week_start",
        "status",
        "total_minutes",
        "entry_count",
    ]


@pytest.mark.asyncio
async def test_status_contract_query_uses_published_view_name() -> None:
    query = _build_status_query(ListTimeTimesheetStatusRequest(tenant_id="tenant-test", limit=5))
    sql = str(query.compile(compile_kwargs={"literal_binds": True}))
    assert "vw_time_timesheet_status_v1" in sql
    assert "timesheet_weeks" not in sql
    assert "timesheet_entries" not in sql


@pytest.mark.asyncio
async def test_rollup_contract_query_uses_published_view_name() -> None:
    query = _build_rollup_query(
        ListTimeTimesheetEntryRollupRequest(tenant_id="tenant-test", limit=5)
    )
    sql = str(query.compile(compile_kwargs={"literal_binds": True}))
    assert "vw_time_timesheet_entry_rollup_v1" in sql
    assert "timesheet_entries" not in sql


@pytest.mark.asyncio
async def test_list_status_contract_supports_cursor_pagination(
    db_session: AsyncSession,
) -> None:
    await db_session.execute(delete(TimesheetEntry))
    await db_session.execute(delete(TimesheetWeek))
    factory = TenantFixtureFactory(db_session)
    ctx = await factory.seed_minimal_timesheet_context(tenant_slug="status-cursor")
    db_session.add_all(
        [
            TimesheetWeek(
                tenant_id=f"tenant-{ctx.tenant_slug}",
                user_id=ctx.user_id,
                week_start=date(2026, 3, 2),
                status=TimesheetStatus.submitted,
            ),
            TimesheetWeek(
                tenant_id=f"tenant-{ctx.tenant_slug}",
                user_id=ctx.user_id,
                week_start=date(2026, 2, 23),
                status=TimesheetStatus.approved,
            ),
            TimesheetWeek(
                tenant_id=f"tenant-{ctx.tenant_slug}",
                user_id=ctx.user_id,
                week_start=date(2026, 2, 16),
                status=TimesheetStatus.draft,
            ),
        ]
    )
    db_session.add_all(
        [
            TimesheetEntry(
                tenant_id=f"tenant-{ctx.tenant_slug}",
                user_id=ctx.user_id,
                project_id=ctx.project_id,
                work_date=date(2026, 3, 2),
                minutes=120,
                description="a",
            ),
            TimesheetEntry(
                tenant_id=f"tenant-{ctx.tenant_slug}",
                user_id=ctx.user_id,
                project_id=ctx.project_id,
                work_date=date(2026, 2, 23),
                minutes=60,
                description="b",
            ),
        ]
    )
    await db_session.commit()
    await _create_contract_views(db_session)

    first = await list_timesheet_status_contract(
        db_session,
        ListTimeTimesheetStatusRequest(
            tenant_id=f"tenant-{ctx.tenant_slug}", user_id=ctx.user_id, limit=2
        ),
    )
    assert len(first.items) == 2
    assert first.next_cursor is not None

    second = await list_timesheet_status_contract(
        db_session,
        ListTimeTimesheetStatusRequest(
            tenant_id=f"tenant-{ctx.tenant_slug}",
            user_id=ctx.user_id,
            limit=2,
            cursor=first.next_cursor,
        ),
    )
    assert len(second.items) == 1
    assert second.next_cursor is None


@pytest.mark.asyncio
async def test_rollup_contract_returns_project_aggregates(db_session: AsyncSession) -> None:
    await db_session.execute(delete(TimesheetEntry))
    await db_session.execute(delete(TimesheetWeek))
    factory = TenantFixtureFactory(db_session)
    ctx = await factory.seed_minimal_timesheet_context(tenant_slug="rollup")
    db_session.add_all(
        [
            TimesheetEntry(
                tenant_id=f"tenant-{ctx.tenant_slug}",
                user_id=ctx.user_id,
                project_id=ctx.project_id,
                work_date=date(2026, 3, 3),
                minutes=45,
                description="a",
            ),
            TimesheetEntry(
                tenant_id=f"tenant-{ctx.tenant_slug}",
                user_id=ctx.user_id,
                project_id=ctx.project_id,
                work_date=date(2026, 3, 4),
                minutes=75,
                description="b",
            ),
        ]
    )
    await db_session.commit()
    await _create_contract_views(db_session)

    response = await list_timesheet_entry_rollup_contract(
        db_session,
        ListTimeTimesheetEntryRollupRequest(
            tenant_id=f"tenant-{ctx.tenant_slug}", user_id=ctx.user_id, limit=10
        ),
    )
    assert len(response.items) == 1
    assert response.items[0].total_minutes == 120
    assert response.items[0].entry_count == 2
