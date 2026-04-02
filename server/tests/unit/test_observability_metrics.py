from __future__ import annotations

import pytest
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.core.observability import get_count, reset
from app.core.policy import AllowAllPolicyEngine, StaticTenantPolicyResolver
from app.core.request_context import RequestContext
from app.db.models import OutboxEvent, OutboxStatus
from app.domains.accounts import service as accounts_service
from app.domains.timesheets.idempotency import start_request
from app.domains.timesheets.tasks import relay_outbox_to_temporal


class _FailingTemporalClient:
    async def start_workflow(self, request):  # pragma: no cover - shape irrelevant here
        _ = request
        raise RuntimeError("boom")


@pytest.mark.asyncio
async def test_idempotency_conflict_increments_metric(db_session: AsyncSession) -> None:
    reset()
    context = RequestContext(
        tenant_id="tenant-test",
        correlation_id="corr-idem",
        actor_user_id=1,
        subject="intern@dna.example.com",
        source_ip=None,
        session=db_session,
    )
    await start_request(
        db_session,
        context,
        method="POST",
        route="/api/v1/clients",
        idempotency_key="same-key",
        request_hash="hash-1",
    )
    with pytest.raises(AppError, match="different payload"):
        await start_request(
            db_session,
            context,
            method="POST",
            route="/api/v1/clients",
            idempotency_key="same-key",
            request_hash="hash-2",
        )
    assert get_count("idempotency_conflicts_total") == 1


@pytest.mark.asyncio
async def test_policy_denied_increments_metric(db_session: AsyncSession) -> None:
    reset()
    context = RequestContext(
        tenant_id="tenant-test",
        correlation_id="corr-policy",
        actor_user_id=1,
        subject="intern@dna.example.com",
        source_ip=None,
        session=db_session,
    )
    deny_engine = AllowAllPolicyEngine()

    def _deny_action(request, context):
        _ = (request, context)
        from app.core.policy import AuthorizationDecision

        return AuthorizationDecision(allowed=False, decision_id="d1", reason_code="DENIED")

    deny_engine.authorize_action = _deny_action  # type: ignore[method-assign]
    resolver = StaticTenantPolicyResolver({"tenant-test": deny_engine})

    with pytest.raises(AppError, match="Access denied by policy"):
        await accounts_service.create_client(
            db_session, context, resolver, name="Denied", is_active=True
        )
    assert get_count("policy_denied_total") == 1


@pytest.mark.asyncio
async def test_outbox_dead_letter_increments_metric(db_session: AsyncSession) -> None:
    reset()
    await db_session.execute(delete(OutboxEvent))
    db_session.add(
        OutboxEvent(
            tenant_id="tenant-test",
            event_name="time.timesheet.submitted.v1",
            correlation_id="corr-outbox",
            payload='{"user_id":1,"week_start":"2026-03-09"}',
            status=OutboxStatus.pending,
        )
    )
    await db_session.commit()
    await relay_outbox_to_temporal(db_session, _FailingTemporalClient(), max_attempts=1)
    assert get_count("outbox_dead_letter_total") == 1
