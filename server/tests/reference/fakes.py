from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any


@dataclass(frozen=True)
class NotificationMessage:
    channel: str
    recipient: str
    template: str
    payload: dict[str, Any]


@dataclass(frozen=True)
class OutboxEvent:
    event_name: str
    payload: dict[str, Any]


@dataclass(frozen=True)
class PolicyDecision:
    allowed: bool
    reason_code: str


class FakeClock:
    def __init__(self, *, start_at: datetime | None = None) -> None:
        self._current = start_at or datetime.now(UTC)

    def now(self) -> datetime:
        return self._current

    def advance(self, *, days: int = 0, hours: int = 0, minutes: int = 0) -> datetime:
        self._current += timedelta(days=days, hours=hours, minutes=minutes)
        return self._current


class FakeNotifier:
    def __init__(self) -> None:
        self.sent: list[NotificationMessage] = []

    def send(
        self,
        *,
        channel: str,
        recipient: str,
        template: str,
        payload: dict[str, Any] | None = None,
    ) -> None:
        self.sent.append(
            NotificationMessage(
                channel=channel,
                recipient=recipient,
                template=template,
                payload=payload or {},
            )
        )


class FakeOutbox:
    def __init__(self) -> None:
        self.events: list[OutboxEvent] = []

    def publish(self, *, event_name: str, payload: dict[str, Any]) -> None:
        self.events.append(OutboxEvent(event_name=event_name, payload=payload))


class FakePolicyEngine:
    def __init__(self) -> None:
        self._rules: dict[tuple[str, str | None, str | None], PolicyDecision] = {}

    def allow(
        self,
        decision_type: str,
        *,
        action: str | None = None,
        resource_id: str | None = None,
        reason_code: str = "ALLOWED",
    ) -> None:
        self._rules[(decision_type, action, resource_id)] = PolicyDecision(
            allowed=True,
            reason_code=reason_code,
        )

    def deny(
        self,
        decision_type: str,
        *,
        action: str | None = None,
        resource_id: str | None = None,
        reason_code: str = "DENIED",
    ) -> None:
        self._rules[(decision_type, action, resource_id)] = PolicyDecision(
            allowed=False,
            reason_code=reason_code,
        )

    def evaluate(
        self,
        decision_type: str,
        *,
        actor_id: str,
        action: str | None = None,
        resource_id: str | None = None,
    ) -> PolicyDecision:
        _ = actor_id
        return self._rules.get(
            (decision_type, action, resource_id),
            PolicyDecision(allowed=False, reason_code="DENIED_BY_DEFAULT"),
        )
