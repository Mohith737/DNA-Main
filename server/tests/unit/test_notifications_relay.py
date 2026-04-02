from __future__ import annotations

import json
from dataclasses import dataclass, field

import pytest
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.notifications import (
    NotificationChannel,
    NotificationDeliveryResult,
    NotificationDeliveryStatus,
    NotificationIntent,
)
from app.db.models import NotificationDelivery, OutboxEvent, OutboxStatus
from app.domains.timesheets.notifications import relay_notification_intents


@dataclass
class FakePreferenceResolver:
    disabled_users: set[int] = field(default_factory=set)

    async def is_enabled(
        self,
        *,
        tenant_id: str,
        user_id: int,
        channel: NotificationChannel,
        template: str,
    ) -> bool:
        _ = tenant_id, channel, template
        return user_id not in self.disabled_users


@dataclass
class FakeDispatcher:
    failing_outbox_ids: set[int] = field(default_factory=set)
    sent: list[NotificationIntent] = field(default_factory=list)

    async def deliver(self, intent: NotificationIntent) -> NotificationDeliveryResult:
        if intent.outbox_event_id in self.failing_outbox_ids:
            return NotificationDeliveryResult(
                status=NotificationDeliveryStatus.failed,
                error="provider unavailable",
            )
        self.sent.append(intent)
        return NotificationDeliveryResult(
            status=NotificationDeliveryStatus.delivered,
            provider_message_id=f"msg-{intent.outbox_event_id}",
        )


@pytest.mark.asyncio
async def test_relay_delivers_supported_event_and_persists_delivery(
    db_session: AsyncSession,
) -> None:
    await db_session.execute(delete(NotificationDelivery))
    await db_session.execute(delete(OutboxEvent))
    db_session.add(
        OutboxEvent(
            tenant_id="tenant-a",
            event_name="time.timesheet.submitted.v1",
            correlation_id="corr-1",
            payload=json.dumps({"user_id": 7, "week_start": "2026-03-09"}),
            status=OutboxStatus.completed,
        )
    )
    await db_session.commit()
    outbox_event = (await db_session.execute(select(OutboxEvent))).scalar_one()

    resolver = FakePreferenceResolver()
    dispatcher = FakeDispatcher()
    delivered = await relay_notification_intents(db_session, resolver, dispatcher)

    assert delivered == 1
    assert len(dispatcher.sent) == 1
    persisted = (await db_session.execute(select(NotificationDelivery))).scalar_one()
    assert persisted.status == "delivered"
    assert persisted.provider_message_id == f"msg-{outbox_event.id}"


@pytest.mark.asyncio
async def test_relay_is_idempotent_for_same_outbox_event(db_session: AsyncSession) -> None:
    await db_session.execute(delete(NotificationDelivery))
    await db_session.execute(delete(OutboxEvent))
    db_session.add(
        OutboxEvent(
            tenant_id="tenant-a",
            event_name="time.timesheet.submitted.v1",
            correlation_id="corr-2",
            payload=json.dumps({"user_id": 8, "week_start": "2026-03-09"}),
            status=OutboxStatus.completed,
        )
    )
    await db_session.commit()

    resolver = FakePreferenceResolver()
    dispatcher = FakeDispatcher()
    first = await relay_notification_intents(db_session, resolver, dispatcher)
    second = await relay_notification_intents(db_session, resolver, dispatcher)

    assert first == 1
    assert second == 0
    assert len(dispatcher.sent) == 1
    deliveries = (await db_session.execute(select(NotificationDelivery))).scalars().all()
    assert len(deliveries) == 1


@pytest.mark.asyncio
async def test_relay_skips_delivery_when_preference_disabled(db_session: AsyncSession) -> None:
    await db_session.execute(delete(NotificationDelivery))
    await db_session.execute(delete(OutboxEvent))
    db_session.add(
        OutboxEvent(
            tenant_id="tenant-a",
            event_name="time.timesheet.approved.v1",
            correlation_id="corr-3",
            payload=json.dumps({"user_id": 9, "week_start": "2026-03-09"}),
            status=OutboxStatus.completed,
        )
    )
    await db_session.commit()

    resolver = FakePreferenceResolver(disabled_users={9})
    dispatcher = FakeDispatcher()
    delivered = await relay_notification_intents(db_session, resolver, dispatcher)

    assert delivered == 0
    assert dispatcher.sent == []
    persisted = (await db_session.execute(select(NotificationDelivery))).scalar_one()
    assert persisted.status == "skipped"


@pytest.mark.asyncio
async def test_relay_maps_provider_failure_to_failed_status(db_session: AsyncSession) -> None:
    await db_session.execute(delete(NotificationDelivery))
    await db_session.execute(delete(OutboxEvent))
    db_session.add(
        OutboxEvent(
            tenant_id="tenant-a",
            event_name="time.timesheet.rejected.v1",
            correlation_id="corr-4",
            payload=json.dumps({"user_id": 11, "week_start": "2026-03-09"}),
            status=OutboxStatus.completed,
        )
    )
    await db_session.commit()
    outbox_event = (await db_session.execute(select(OutboxEvent))).scalar_one()

    resolver = FakePreferenceResolver()
    dispatcher = FakeDispatcher(failing_outbox_ids={outbox_event.id})
    delivered = await relay_notification_intents(db_session, resolver, dispatcher)

    assert delivered == 0
    persisted = (await db_session.execute(select(NotificationDelivery))).scalar_one()
    assert persisted.status == "failed"
    assert persisted.error == "provider unavailable"
