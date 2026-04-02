from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any, cast

from httpx import AsyncClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_tenant_policy_resolver
from app.core.policy import (
    ActionAuthorizationRequest,
    AuthorizationDecision,
    PolicyEngine,
    ReadManyAuthorizationRequest,
    ReadOneAuthorizationRequest,
    TenantPolicyResolver,
)
from app.core.request_context import RequestContext
from app.db.models import IdempotencyRecord, TimesheetEntry, TimesheetWeek
from tests.admin_jwt import make_api_jwt
from tests.utils import seed_client, seed_project, seed_user


async def _seed(session: AsyncSession) -> None:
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


@dataclass
class StubPolicyEngine(PolicyEngine):
    allow_action: bool = True
    allow_read_one: bool = True
    allow_read_many: bool = True
    reason_code: str = "ALLOWED"
    filter_user_ids: list[int] | None = None

    def authorize_action(
        self, request: ActionAuthorizationRequest, context: RequestContext
    ) -> AuthorizationDecision:
        _ = (request, context)
        return AuthorizationDecision(
            allowed=self.allow_action,
            decision_id="decision-action",
            reason_code=self.reason_code,
        )

    def authorize_read_one(
        self, request: ReadOneAuthorizationRequest, context: RequestContext
    ) -> AuthorizationDecision:
        _ = (request, context)
        return AuthorizationDecision(
            allowed=self.allow_read_one,
            decision_id="decision-read-one",
            reason_code=self.reason_code,
        )

    def authorize_read_many(
        self, request: ReadManyAuthorizationRequest, context: RequestContext
    ) -> AuthorizationDecision:
        _ = (request, context)
        return AuthorizationDecision(
            allowed=self.allow_read_many,
            decision_id="decision-read-many",
            reason_code=self.reason_code,
            filter_user_ids=self.filter_user_ids,
        )


@dataclass
class StubResolver(TenantPolicyResolver):
    engine: PolicyEngine | None

    def resolve(self, tenant_id: str) -> PolicyEngine | None:
        _ = tenant_id
        return self.engine


async def test_timesheet_create_denied_by_policy(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)
    app = cast(Any, client._transport).app
    app.dependency_overrides[get_tenant_policy_resolver] = lambda: StubResolver(
        StubPolicyEngine(allow_action=False, reason_code="TIMESHEET_CREATE_DENIED")
    )

    try:
        response = await client.post(
            "/api/v1/timesheets/entries",
            headers={**headers, "Idempotency-Key": "policy-create-denied"},
            json={
                "project_id": 1,
                "work_date": date.today().isoformat(),
                "minutes": 60,
                "description": "Denied",
            },
        )
    finally:
        app.dependency_overrides.pop(get_tenant_policy_resolver, None)

    assert response.status_code == 403
    assert response.json()["code"] == "policy_denied"
    assert "TIMESHEET_CREATE_DENIED" in response.json()["detail"]


async def test_timesheet_list_applies_policy_filter(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)

    created = await client.post(
        "/api/v1/timesheets/entries",
        headers={**headers, "Idempotency-Key": "policy-filter-seed"},
        json={
            "project_id": 1,
            "work_date": date.today().isoformat(),
            "minutes": 60,
            "description": "Seed",
        },
    )
    assert created.status_code == 200

    app = cast(Any, client._transport).app
    app.dependency_overrides[get_tenant_policy_resolver] = lambda: StubResolver(
        StubPolicyEngine(allow_read_many=True, filter_user_ids=[999])
    )

    try:
        response = await client.get(
            f"/api/v1/timesheets/entries?from={date.today().isoformat()}&to={date.today().isoformat()}",
            headers=headers,
        )
    finally:
        app.dependency_overrides.pop(get_tenant_policy_resolver, None)

    assert response.status_code == 200
    assert response.json() == []


async def test_timesheet_policy_resolution_fails_closed_when_unresolved(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)

    app = cast(Any, client._transport).app
    app.dependency_overrides[get_tenant_policy_resolver] = lambda: StubResolver(None)

    try:
        response = await client.get(
            f"/api/v1/timesheets/entries?from={date.today().isoformat()}&to={date.today().isoformat()}",
            headers=headers,
        )
    finally:
        app.dependency_overrides.pop(get_tenant_policy_resolver, None)

    assert response.status_code == 403
    assert response.json()["code"] == "policy_engine_unresolved_tenant"
