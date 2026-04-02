from __future__ import annotations

from datetime import date
from typing import Any, cast

import pytest
from httpx import AsyncClient
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

import app.domains.timesheets.service as timesheet_service
from app.db.models import AuditLog, IdempotencyRecord, OutboxEvent, TimesheetEntry, TimesheetWeek
from tests.admin_jwt import make_api_jwt
from tests.utils import seed_client, seed_project, seed_user


async def _seed(session: AsyncSession) -> None:
    await session.execute(delete(TimesheetEntry))
    await session.execute(delete(TimesheetWeek))
    await session.execute(delete(AuditLog))
    await session.execute(delete(OutboxEvent))
    await session.execute(delete(IdempotencyRecord))
    await seed_user(session)
    client = await seed_client(session)
    await seed_project(session, client)
    await session.commit()


async def _login(client: AsyncClient) -> dict[str, str]:
    _ = client
    return {"Authorization": f"Bearer {make_api_jwt()}", "X-Tenant-Id": "tenant-test"}


async def test_create_entry_writes_audit_and_outbox(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)

    response = await client.post(
        "/api/v1/timesheets/entries",
        headers={**headers, "Idempotency-Key": "audit-outbox-create"},
        json={
            "project_id": 1,
            "work_date": date.today().isoformat(),
            "minutes": 60,
            "description": "Audit me",
        },
    )
    assert response.status_code == 200
    entry_id = str(response.json()["id"])

    audit = (
        (await db_session.execute(select(AuditLog).order_by(AuditLog.id.desc()))).scalars().first()
    )
    outbox = (
        (await db_session.execute(select(OutboxEvent).order_by(OutboxEvent.id.desc())))
        .scalars()
        .first()
    )

    assert audit is not None
    assert audit.action == "timesheet.entry.created"
    assert audit.target_type == "timesheet_entry"
    assert audit.target_id == entry_id
    assert audit.correlation_id

    assert outbox is not None
    assert outbox.event_name == "time.timesheet.entry.created.v1"
    assert outbox.correlation_id == audit.correlation_id


async def test_create_entry_rollback_has_no_partial_domain_or_event_writes(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)

    timesheet_service_any = cast(Any, timesheet_service)
    original = timesheet_service_any.record_audit_and_outbox

    async def _explode(*args: object, **kwargs: object) -> None:
        _ = (args, kwargs)
        raise RuntimeError("forced failure")

    timesheet_service_any.record_audit_and_outbox = _explode
    try:
        with pytest.raises(RuntimeError, match="forced failure"):
            await client.post(
                "/api/v1/timesheets/entries",
                headers={**headers, "Idempotency-Key": "audit-outbox-rollback"},
                json={
                    "project_id": 1,
                    "work_date": date.today().isoformat(),
                    "minutes": 60,
                    "description": "Should rollback",
                },
            )
    finally:
        timesheet_service_any.record_audit_and_outbox = original

    entries = (await db_session.execute(select(TimesheetEntry))).scalars().all()
    audits = (await db_session.execute(select(AuditLog))).scalars().all()
    outbox = (await db_session.execute(select(OutboxEvent))).scalars().all()

    assert entries == []
    assert audits == []
    assert outbox == []
