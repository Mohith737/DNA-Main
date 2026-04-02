from __future__ import annotations

import enum
from dataclasses import dataclass
from typing import Any, Protocol


class NotificationChannel(str, enum.Enum):
    email = "email"
    in_app = "in_app"
    webhook = "webhook"


class NotificationDeliveryStatus(str, enum.Enum):
    skipped = "skipped"
    delivered = "delivered"
    failed = "failed"


@dataclass(frozen=True)
class NotificationIntent:
    tenant_id: str
    user_id: int
    channel: NotificationChannel
    template: str
    payload: dict[str, Any]
    idempotency_key: str
    outbox_event_id: int


@dataclass(frozen=True)
class NotificationDeliveryResult:
    status: NotificationDeliveryStatus
    provider_message_id: str | None = None
    error: str | None = None


class NotificationPreferenceResolver(Protocol):
    async def is_enabled(
        self,
        *,
        tenant_id: str,
        user_id: int,
        channel: NotificationChannel,
        template: str,
    ) -> bool: ...


class NotificationDispatcher(Protocol):
    async def deliver(self, intent: NotificationIntent) -> NotificationDeliveryResult: ...
