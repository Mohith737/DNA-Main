from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError

from app.core.request_context import RequestContext
from app.domains.timesheets.idempotency import start_request
from app.platform.persistence.models import IdempotencyStatus


class _ScalarResult:
    def __init__(self, value):
        self._value = value

    def scalar_one_or_none(self):
        return self._value


class _FakeSession:
    def __init__(self, existing):
        self._existing = existing
        self._execute_calls = 0
        self._commit_calls = 0
        self._added = None

    async def execute(self, stmt):  # pragma: no cover - `stmt` shape is not relevant here
        _ = stmt
        self._execute_calls += 1
        if self._execute_calls == 1:
            return _ScalarResult(None)
        return _ScalarResult(self._existing)

    def add(self, record):
        self._added = record

    async def commit(self):
        self._commit_calls += 1
        if self._commit_calls == 1:
            raise IntegrityError("insert", {}, Exception("duplicate key"))

    async def rollback(self):
        return None


@pytest.mark.asyncio
async def test_start_request_recovers_from_duplicate_insert_race() -> None:
    request_hash = "hash-123"
    existing = SimpleNamespace(
        id=uuid4(),
        request_hash=request_hash,
        status=IdempotencyStatus.completed,
        response_status_code=200,
        response_body='{"ok": true}',
        expires_at=datetime.now(UTC).replace(tzinfo=None) + timedelta(hours=1),
    )
    session = _FakeSession(existing)
    context = RequestContext(
        tenant_id="tenant-test",
        correlation_id="corr-test",
        actor_user_id=1,
        subject="intern@dna.example.com",
        source_ip=None,
        session=None,
    )

    result = await start_request(
        session,
        context,
        method="POST",
        route="/api/v1/timesheets/entries",
        idempotency_key="race-key",
        request_hash=request_hash,
    )

    assert result.record_id == existing.id
    assert result.replay is not None
    assert result.replay.status_code == 200
    assert result.replay.body == {"ok": True}
