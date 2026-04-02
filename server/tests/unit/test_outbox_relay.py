from __future__ import annotations

import json
from dataclasses import dataclass, field

import pytest
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.temporal import WorkflowStartRequest
from app.db.models import OutboxEvent, OutboxStatus
from app.domains.timesheets.tasks import relay_outbox_to_temporal


@dataclass
class FakeTemporalClient:
    fail_first_for: set[str] = field(default_factory=set)
    started: list[WorkflowStartRequest] = field(default_factory=list)

    async def start_workflow(self, request: WorkflowStartRequest) -> None:
        if request.workflow_id in self.fail_first_for:
            self.fail_first_for.remove(request.workflow_id)
            raise RuntimeError("temporary failure")
        self.started.append(request)


@pytest.mark.asyncio
async def test_relay_starts_workflow_and_marks_event_sent(db_session: AsyncSession) -> None:
    await db_session.execute(delete(OutboxEvent))
    event = OutboxEvent(
        tenant_id="tenant-test",
        event_name="time.timesheet.submitted.v1",
        correlation_id="corr-1",
        payload=json.dumps({"week_start": "2026-03-09"}),
        status=OutboxStatus.pending,
    )
    db_session.add(event)
    await db_session.commit()

    client = FakeTemporalClient()
    started = await relay_outbox_to_temporal(db_session, client)

    assert started == 1
    assert len(client.started) == 1
    persisted = (await db_session.execute(select(OutboxEvent))).scalar_one()
    assert persisted.status == OutboxStatus.completed
    assert persisted.attempts == 1
    assert persisted.sent_at is not None


@pytest.mark.asyncio
async def test_relay_retries_failed_event_and_then_succeeds(db_session: AsyncSession) -> None:
    await db_session.execute(delete(OutboxEvent))
    event = OutboxEvent(
        tenant_id="tenant-test",
        event_name="time.timesheet.submitted.v1",
        correlation_id="corr-2",
        payload=json.dumps({"week_start": "2026-03-09"}),
        status=OutboxStatus.pending,
    )
    db_session.add(event)
    await db_session.commit()
    await db_session.refresh(event)

    workflow_id = f"tenant-test:time.timesheet.submitted.v1:{event.id}"
    client = FakeTemporalClient(fail_first_for={workflow_id})

    first = await relay_outbox_to_temporal(db_session, client)
    assert first == 0

    second = await relay_outbox_to_temporal(db_session, client)
    assert second == 1

    persisted = (await db_session.execute(select(OutboxEvent))).scalar_one()
    assert persisted.status == OutboxStatus.completed
    assert persisted.attempts == 2


@pytest.mark.asyncio
async def test_relay_marks_event_failed_after_max_attempts(db_session: AsyncSession) -> None:
    await db_session.execute(delete(OutboxEvent))
    event = OutboxEvent(
        tenant_id="tenant-test",
        event_name="time.timesheet.submitted.v1",
        correlation_id="corr-3",
        payload=json.dumps({"week_start": "2026-03-09"}),
        status=OutboxStatus.pending,
    )
    db_session.add(event)
    await db_session.commit()
    await db_session.refresh(event)

    workflow_id = f"tenant-test:time.timesheet.submitted.v1:{event.id}"
    client = FakeTemporalClient(fail_first_for={workflow_id})

    # Keep failing by re-adding after each call.
    for _ in range(3):
        client.fail_first_for.add(workflow_id)
        await relay_outbox_to_temporal(db_session, client, max_attempts=3)

    persisted = (await db_session.execute(select(OutboxEvent))).scalar_one()
    assert persisted.status == OutboxStatus.dead_letter
    assert persisted.attempts == 3

    started_again = await relay_outbox_to_temporal(db_session, client)
    assert started_again == 0


@pytest.mark.asyncio
async def test_relay_completes_events_without_workflow_mapping(db_session: AsyncSession) -> None:
    await db_session.execute(delete(OutboxEvent))
    event = OutboxEvent(
        tenant_id="tenant-test",
        event_name="time.timesheet.entry.created.v1",
        correlation_id="corr-4",
        payload=json.dumps({"entry_id": 1}),
        status=OutboxStatus.pending,
    )
    db_session.add(event)
    await db_session.commit()

    client = FakeTemporalClient()
    started = await relay_outbox_to_temporal(db_session, client)

    assert started == 0
    assert client.started == []
    persisted = (await db_session.execute(select(OutboxEvent))).scalar_one()
    assert persisted.status == OutboxStatus.completed
    assert persisted.last_error == "workflow_not_configured"
