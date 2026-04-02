from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any, cast

from httpx import AsyncClient
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_tenant_policy_resolver
from app.core.notifications import (
    NotificationDeliveryResult,
    NotificationDeliveryStatus,
    NotificationIntent,
)
from app.core.policy import AllowAllPolicyEngine, StaticTenantPolicyResolver
from app.core.temporal import WorkflowStartRequest
from app.db.models import (
    IdempotencyRecord,
    NotificationDelivery,
    OutboxEvent,
    OutboxStatus,
    TimesheetEntry,
    TimesheetWeek,
)
from app.domains.timesheets.notifications import relay_notification_intents
from app.domains.timesheets.tasks import relay_outbox_to_temporal
from tests.admin_jwt import make_api_jwt
from tests.utils import seed_client, seed_project, seed_user


@dataclass
class FakeTemporalClient:
    started: list[WorkflowStartRequest] = field(default_factory=list)

    async def start_workflow(self, request: WorkflowStartRequest) -> None:
        self.started.append(request)


@dataclass
class AllowPreferenceResolver:
    async def is_enabled(self, **kwargs: object) -> bool:
        _ = kwargs
        return True


@dataclass
class RecordingDispatcher:
    sent: list[NotificationIntent] = field(default_factory=list)

    async def deliver(self, intent: NotificationIntent) -> NotificationDeliveryResult:
        self.sent.append(intent)
        return NotificationDeliveryResult(
            status=NotificationDeliveryStatus.delivered,
            provider_message_id=f"provider-{intent.outbox_event_id}",
        )


async def _seed(session: AsyncSession) -> None:
    await session.execute(delete(NotificationDelivery))
    await session.execute(delete(OutboxEvent))
    await session.execute(delete(TimesheetEntry))
    await session.execute(delete(TimesheetWeek))
    await session.execute(delete(IdempotencyRecord))
    await seed_user(session)
    client = await seed_client(session)
    await seed_project(session, client)
    await session.commit()


async def _login(client: AsyncClient) -> dict[str, str]:
    _ = client
    return {"Authorization": f"Bearer {make_api_jwt()}", "X-Tenant-Id": "tenant-test"}


async def test_reference_flow_relays_temporal_and_notifications_with_persistence(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)
    week_start = date.today() - timedelta(days=date.today().weekday())

    create = await client.post(
        "/api/v1/timesheets/entries",
        headers={
            **headers,
            "X-Tenant-Id": "tenant-test",
            "Idempotency-Key": "reference-flow-create",
        },
        json={
            "project_id": 1,
            "work_date": week_start.isoformat(),
            "minutes": 120,
            "description": "Integration relay coverage",
        },
    )
    assert create.status_code == 200

    submit = await client.post(
        f"/api/v1/timesheets/weeks/{week_start.isoformat()}/submit",
        headers={
            **headers,
            "X-Tenant-Id": "tenant-test",
            "Idempotency-Key": "reference-flow-submit",
        },
    )
    assert submit.status_code == 200

    pending = (
        (
            await db_session.execute(
                select(OutboxEvent).where(OutboxEvent.event_name == "time.timesheet.submitted.v1")
            )
        )
        .scalars()
        .all()
    )
    assert len(pending) == 1
    assert pending[0].status == OutboxStatus.pending

    temporal = FakeTemporalClient()
    started = await relay_outbox_to_temporal(db_session, temporal)

    assert started == 1
    assert len(temporal.started) == 1

    submitted = (
        await db_session.execute(
            select(OutboxEvent).where(OutboxEvent.event_name == "time.timesheet.submitted.v1")
        )
    ).scalar_one()
    assert submitted.status == OutboxStatus.completed
    assert submitted.attempts == 1

    dispatcher = RecordingDispatcher()
    delivered = await relay_notification_intents(
        db_session,
        AllowPreferenceResolver(),
        dispatcher,
    )

    assert delivered == 1
    assert len(dispatcher.sent) == 1

    delivery = (
        await db_session.execute(
            select(NotificationDelivery).where(NotificationDelivery.outbox_event_id == submitted.id)
        )
    ).scalar_one()
    assert delivery.status == "delivered"
    assert delivery.tenant_id == "tenant-test"


async def test_idempotency_key_scope_isolated_by_tenant(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)
    payload = {
        "project_id": 1,
        "work_date": date.today().isoformat(),
        "minutes": 60,
        "description": "Tenant scope",
    }

    app = cast(Any, client._transport).app
    app.dependency_overrides[get_tenant_policy_resolver] = lambda: StaticTenantPolicyResolver(
        {"tenant-a": AllowAllPolicyEngine(), "tenant-b": AllowAllPolicyEngine()}
    )
    try:
        tenant_a_first = await client.post(
            "/api/v1/timesheets/entries",
            headers={
                **headers,
                "Authorization": f"Bearer {make_api_jwt(tenant_id='tenant-a')}",
                "X-Tenant-Id": "tenant-a",
                "Idempotency-Key": "shared-key",
            },
            json=payload,
        )
        assert tenant_a_first.status_code == 200

        tenant_b_first = await client.post(
            "/api/v1/timesheets/entries",
            headers={
                **headers,
                "Authorization": f"Bearer {make_api_jwt(tenant_id='tenant-b')}",
                "X-Tenant-Id": "tenant-b",
                "Idempotency-Key": "shared-key",
            },
            json=payload,
        )
        assert tenant_b_first.status_code == 200
        assert tenant_b_first.json()["id"] != tenant_a_first.json()["id"]

        tenant_a_replay = await client.post(
            "/api/v1/timesheets/entries",
            headers={
                **headers,
                "Authorization": f"Bearer {make_api_jwt(tenant_id='tenant-a')}",
                "X-Tenant-Id": "tenant-a",
                "Idempotency-Key": "shared-key",
            },
            json=payload,
        )
        assert tenant_a_replay.status_code == 200
        assert tenant_a_replay.json() == tenant_a_first.json()
    finally:
        app.dependency_overrides.pop(get_tenant_policy_resolver, None)

    records = (
        (
            await db_session.execute(
                select(IdempotencyRecord).where(IdempotencyRecord.idempotency_key == "shared-key")
            )
        )
        .scalars()
        .all()
    )

    assert len(records) == 2
    tenants = sorted(record.tenant_id for record in records)
    assert tenants == ["tenant-a", "tenant-b"]
