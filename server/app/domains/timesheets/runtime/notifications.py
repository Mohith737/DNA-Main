from __future__ import annotations

from dataclasses import asdict, dataclass

import httpx
from loguru import logger

from app.core.notifications import (
    NotificationDeliveryResult,
    NotificationDeliveryStatus,
    NotificationIntent,
    NotificationPreferenceResolver,
)


@dataclass
class AllowAllNotificationPreferenceResolver(NotificationPreferenceResolver):
    async def is_enabled(
        self,
        *,
        tenant_id: str,
        user_id: int,
        channel: object,
        template: str,
    ) -> bool:
        _ = (tenant_id, user_id, channel, template)
        return True


@dataclass
class LoggingNotificationDispatcher:
    async def deliver(self, intent: NotificationIntent) -> NotificationDeliveryResult:
        logger.bind(
            tenant_id=intent.tenant_id,
            user_id=intent.user_id,
            channel=intent.channel.value,
            template=intent.template,
            outbox_event_id=intent.outbox_event_id,
        ).info("notifications.delivery.dispatched")
        return NotificationDeliveryResult(
            status=NotificationDeliveryStatus.delivered,
            provider_message_id=f"local-{intent.outbox_event_id}",
        )


@dataclass
class HttpNotificationDispatcher:
    base_url: str
    timeout_seconds: float = 2.0

    async def deliver(self, intent: NotificationIntent) -> NotificationDeliveryResult:
        payload = asdict(intent)
        payload["channel"] = intent.channel.value
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.post(f"{self.base_url.rstrip('/')}/send", json=payload)
        if response.status_code >= 400:
            return NotificationDeliveryResult(
                status=NotificationDeliveryStatus.failed,
                error=f"http_{response.status_code}",
            )

        body = response.json()
        provider_message_id = body.get("provider_message_id", f"http-{intent.outbox_event_id}")
        return NotificationDeliveryResult(
            status=NotificationDeliveryStatus.delivered,
            provider_message_id=str(provider_message_id),
        )
