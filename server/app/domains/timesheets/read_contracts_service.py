from __future__ import annotations

import base64
import json
from datetime import date
from typing import Any, cast

from sqlalchemy import and_, column, or_, select, table
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.timesheets.read_contracts_dtos import (
    ListTimeTimesheetEntryRollupRequest,
    ListTimeTimesheetEntryRollupResponse,
    ListTimeTimesheetStatusRequest,
    ListTimeTimesheetStatusResponse,
    TimeTimesheetEntryRollupRow,
    TimeTimesheetStatusRow,
)


def _encode_cursor(payload: dict[str, object]) -> str:
    return base64.urlsafe_b64encode(json.dumps(payload, sort_keys=True).encode()).decode()


def _decode_cursor(cursor: str | None) -> dict[str, object] | None:
    if cursor is None:
        return None
    raw = base64.urlsafe_b64decode(cursor.encode()).decode()
    parsed = json.loads(raw)
    if not isinstance(parsed, dict):
        return None
    return cast(dict[str, object], parsed)


def _to_date(value: object) -> date:
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value))


def _to_iso_date(value: object) -> str:
    if isinstance(value, date):
        return value.isoformat()
    return str(value)


def _to_int(value: object) -> int:
    if isinstance(value, int):
        return value
    return int(str(value))


def _status_view() -> Any:
    return table(
        "vw_time_timesheet_status_v1",
        column("tenant_id"),
        column("user_id"),
        column("week_start"),
        column("status"),
        column("total_minutes"),
        column("entry_count"),
    )


def _rollup_view() -> Any:
    return table(
        "vw_time_timesheet_entry_rollup_v1",
        column("tenant_id"),
        column("user_id"),
        column("week_start"),
        column("project_id"),
        column("total_minutes"),
        column("entry_count"),
    )


def _build_status_query(request: ListTimeTimesheetStatusRequest) -> Any:
    view = _status_view().c
    query = select(
        view.tenant_id,
        view.user_id,
        view.week_start,
        view.status,
        view.total_minutes,
        view.entry_count,
    )
    query = query.where(view.tenant_id == request.tenant_id)
    if request.user_id is not None:
        query = query.where(view.user_id == request.user_id)
    cursor = _decode_cursor(request.cursor)
    if cursor is not None:
        query = query.where(
            or_(
                view.week_start < _to_date(cursor["week_start"]),
                and_(
                    view.week_start == _to_date(cursor["week_start"]),
                    view.user_id > _to_int(cursor["user_id"]),
                ),
            )
        )
    return query.order_by(view.week_start.desc(), view.user_id.asc()).limit(request.limit + 1)


def _build_rollup_query(request: ListTimeTimesheetEntryRollupRequest) -> Any:
    view = _rollup_view().c
    query = select(
        view.tenant_id,
        view.user_id,
        view.week_start,
        view.project_id,
        view.total_minutes,
        view.entry_count,
    )
    query = query.where(view.tenant_id == request.tenant_id)
    if request.user_id is not None:
        query = query.where(view.user_id == request.user_id)
    cursor = _decode_cursor(request.cursor)
    if cursor is not None:
        query = query.where(
            or_(
                view.week_start < _to_date(cursor["week_start"]),
                and_(
                    view.week_start == _to_date(cursor["week_start"]),
                    view.user_id > _to_int(cursor["user_id"]),
                ),
                and_(
                    view.week_start == _to_date(cursor["week_start"]),
                    view.user_id == _to_int(cursor["user_id"]),
                    view.project_id > _to_int(cursor["project_id"]),
                ),
            )
        )
    return query.order_by(view.week_start.desc(), view.user_id.asc(), view.project_id.asc()).limit(
        request.limit + 1
    )


async def list_timesheet_status_contract(
    session: AsyncSession,
    request: ListTimeTimesheetStatusRequest,
) -> ListTimeTimesheetStatusResponse:
    query = _build_status_query(request)
    rows = (await session.execute(query)).all()
    page_rows = rows[: request.limit]
    items = [
        TimeTimesheetStatusRow(
            user_id=row.user_id,
            week_start=row.week_start,
            status=row.status,
            total_minutes=row.total_minutes,
            entry_count=row.entry_count,
        )
        for row in page_rows
    ]
    next_cursor = None
    if len(rows) > request.limit:
        last = page_rows[-1]
        next_cursor = _encode_cursor(
            {"week_start": _to_iso_date(last.week_start), "user_id": last.user_id}
        )
    return ListTimeTimesheetStatusResponse(items=items, next_cursor=next_cursor)


async def list_timesheet_entry_rollup_contract(
    session: AsyncSession,
    request: ListTimeTimesheetEntryRollupRequest,
) -> ListTimeTimesheetEntryRollupResponse:
    query = _build_rollup_query(request)
    rows = (await session.execute(query)).all()
    page_rows = rows[: request.limit]
    items = [
        TimeTimesheetEntryRollupRow(
            user_id=row.user_id,
            week_start=row.week_start,
            project_id=row.project_id,
            total_minutes=row.total_minutes,
            entry_count=row.entry_count,
        )
        for row in page_rows
    ]
    next_cursor = None
    if len(rows) > request.limit:
        last = page_rows[-1]
        next_cursor = _encode_cursor(
            {
                "week_start": _to_iso_date(last.week_start),
                "user_id": last.user_id,
                "project_id": last.project_id,
            }
        )
    return ListTimeTimesheetEntryRollupResponse(items=items, next_cursor=next_cursor)
