from __future__ import annotations

from datetime import UTC, datetime

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Client, Project, User
from tests.reference.factories import TenantFixtureFactory
from tests.reference.fakes import (
    FakeClock,
    FakeNotifier,
    FakeOutbox,
    FakePolicyEngine,
    PolicyDecision,
)


def test_fake_clock_is_deterministic_and_advances() -> None:
    clock = FakeClock(start_at=datetime(2026, 1, 1, 9, 0, tzinfo=UTC))

    assert clock.now() == datetime(2026, 1, 1, 9, 0, tzinfo=UTC)
    clock.advance(minutes=30)
    assert clock.now() == datetime(2026, 1, 1, 9, 30, tzinfo=UTC)


def test_fake_notifier_collects_messages() -> None:
    notifier = FakeNotifier()

    notifier.send(channel="email", recipient="user@example.com", template="timesheet-submitted")

    assert len(notifier.sent) == 1
    assert notifier.sent[0].channel == "email"
    assert notifier.sent[0].template == "timesheet-submitted"


def test_fake_outbox_collects_events() -> None:
    outbox = FakeOutbox()

    outbox.publish(event_name="time.timesheet.submitted.v1", payload={"timesheet_id": "t-1"})

    assert len(outbox.events) == 1
    assert outbox.events[0].event_name == "time.timesheet.submitted.v1"


def test_fake_policy_engine_defaults_to_deny_and_can_override() -> None:
    engine = FakePolicyEngine()

    denied = engine.evaluate("action", actor_id="u-1", action="approve", resource_id="ts-1")
    assert denied.allowed is False

    engine.allow("action", action="approve", resource_id="ts-1")
    allowed = engine.evaluate("action", actor_id="u-1", action="approve", resource_id="ts-1")
    assert allowed == PolicyDecision(allowed=True, reason_code="ALLOWED")


@pytest.mark.asyncio
async def test_tenant_fixture_factory_namespaces_records(db_session: AsyncSession) -> None:
    factory = TenantFixtureFactory(db_session)

    first = await factory.seed_minimal_timesheet_context(tenant_slug="alpha")
    second = await factory.seed_minimal_timesheet_context(tenant_slug="beta")

    assert first.user_email != second.user_email
    assert first.client_name != second.client_name

    users = (await db_session.execute(select(User))).scalars().all()
    clients = (await db_session.execute(select(Client))).scalars().all()
    projects = (await db_session.execute(select(Project))).scalars().all()

    assert len(users) >= 2
    assert len(clients) >= 2
    assert len(projects) >= 2
