from __future__ import annotations

import json
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.notifications import (
    NotificationChannel,
    NotificationDeliveryResult,
    NotificationDispatcher,
    NotificationIntent,
    NotificationPreferenceResolver,
)
from app.core.notifications import (
    NotificationDeliveryStatus as DeliveryStatusContract,
)
from app.platform.persistence.models import (
    NotificationDelivery,
    NotificationDeliveryStatus,
    OutboxEvent,
    OutboxStatus,
)


@dataclass(frozen=True)
class NotificationTemplate:
    template: str
    channel: NotificationChannel


_EVENT_TEMPLATE_MAP: dict[str, NotificationTemplate] = {
    "time.timesheet.submitted.v1": NotificationTemplate(
        template="timesheet-submitted",
        channel=NotificationChannel.email,
    ),
    "time.timesheet.approved.v1": NotificationTemplate(
        template="timesheet-approved",
        channel=NotificationChannel.email,
    ),
    "time.timesheet.rejected.v1": NotificationTemplate(
        template="timesheet-rejected",
        channel=NotificationChannel.email,
    ),
    "time.timesheet.submission.reminder.v1": NotificationTemplate(
        template="timesheet-submission-reminder",
        channel=NotificationChannel.email,
    ),
}


def _map_status(result: NotificationDeliveryResult) -> NotificationDeliveryStatus:
    if result.status == DeliveryStatusContract.delivered:
        return NotificationDeliveryStatus.delivered
    if result.status == DeliveryStatusContract.failed:
        return NotificationDeliveryStatus.failed
    return NotificationDeliveryStatus.skipped


async def relay_notification_intents(
    session: AsyncSession,
    preference_resolver: NotificationPreferenceResolver,
    dispatcher: NotificationDispatcher,
    *,
    limit: int = 100,
) -> int:
    events = (
        (
            await session.execute(
                select(OutboxEvent)
                .where(OutboxEvent.status == OutboxStatus.completed)
                .order_by(OutboxEvent.id.asc())
                .limit(limit)
            )
        )
        .scalars()
        .all()
    )

    delivered = 0
    for event in events:
        template = _EVENT_TEMPLATE_MAP.get(event.event_name)
        if template is None:
            continue

        existing = await session.execute(
            select(NotificationDelivery).where(NotificationDelivery.outbox_event_id == event.id)
        )
        if existing.scalar_one_or_none() is not None:
            continue

        payload = json.loads(event.payload)
        user_id = int(payload["user_id"])
        idempotency_key = (
            f"{event.tenant_id}:{event.event_name}:{event.id}:{template.channel.value}"
        )
        if not await preference_resolver.is_enabled(
            tenant_id=event.tenant_id,
            user_id=user_id,
            channel=template.channel,
            template=template.template,
        ):
            session.add(
                NotificationDelivery(
                    tenant_id=event.tenant_id,
                    outbox_event_id=event.id,
                    user_id=user_id,
                    channel=template.channel.value,
                    template=template.template,
                    idempotency_key=idempotency_key,
                    status=NotificationDeliveryStatus.skipped,
                    provider_message_id=None,
                    error=None,
                )
            )
            continue

        intent = NotificationIntent(
            tenant_id=event.tenant_id,
            user_id=user_id,
            channel=template.channel,
            template=template.template,
            payload=payload,
            idempotency_key=idempotency_key,
            outbox_event_id=event.id,
        )
        result = await dispatcher.deliver(intent)
        session.add(
            NotificationDelivery(
                tenant_id=event.tenant_id,
                outbox_event_id=event.id,
                user_id=user_id,
                channel=template.channel.value,
                template=template.template,
                idempotency_key=idempotency_key,
                status=_map_status(result),
                provider_message_id=result.provider_message_id,
                error=result.error,
            )
        )
        if result.status == DeliveryStatusContract.delivered:
            delivered += 1

    await session.commit()
    return delivered
