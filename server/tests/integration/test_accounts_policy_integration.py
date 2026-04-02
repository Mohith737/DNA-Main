from __future__ import annotations

from dataclasses import dataclass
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
from app.db.models import (
    BusinessUnit,
    Client,
    IdempotencyRecord,
    Project,
    TimesheetEntry,
    TimesheetWeek,
)
from tests.admin_jwt import make_api_jwt
from tests.utils import seed_user


async def _seed(session: AsyncSession) -> None:
    await session.execute(delete(BusinessUnit))
    await session.execute(delete(Project))
    await session.execute(delete(TimesheetEntry))
    await session.execute(delete(TimesheetWeek))
    await session.execute(delete(Client))
    await session.execute(delete(IdempotencyRecord))
    await seed_user(session)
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

    def authorize_action(
        self, request: ActionAuthorizationRequest, context: RequestContext
    ) -> AuthorizationDecision:
        _ = (request, context)
        return AuthorizationDecision(
            allowed=self.allow_action,
            decision_id="accounts-action",
            reason_code=self.reason_code,
        )

    def authorize_read_one(
        self, request: ReadOneAuthorizationRequest, context: RequestContext
    ) -> AuthorizationDecision:
        _ = (request, context)
        return AuthorizationDecision(
            allowed=self.allow_read_one,
            decision_id="accounts-read-one",
            reason_code=self.reason_code,
        )

    def authorize_read_many(
        self, request: ReadManyAuthorizationRequest, context: RequestContext
    ) -> AuthorizationDecision:
        _ = (request, context)
        return AuthorizationDecision(
            allowed=self.allow_read_many,
            decision_id="accounts-read-many",
            reason_code=self.reason_code,
        )


@dataclass
class StubResolver(TenantPolicyResolver):
    engine: PolicyEngine | None

    def resolve(self, tenant_id: str) -> PolicyEngine | None:
        _ = tenant_id
        return self.engine


async def test_accounts_create_denied_by_policy(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)

    app = cast(Any, client._transport).app
    app.dependency_overrides[get_tenant_policy_resolver] = lambda: StubResolver(
        StubPolicyEngine(allow_action=False, reason_code="ACCOUNTS_CREATE_DENIED")
    )
    try:
        response = await client.post(
            "/api/v1/clients",
            headers={**headers, "Idempotency-Key": "accounts-policy-create-denied"},
            json={"name": "Denied Client"},
        )
    finally:
        app.dependency_overrides.pop(get_tenant_policy_resolver, None)

    assert response.status_code == 403
    assert response.json()["code"] == "policy_denied"
    assert "ACCOUNTS_CREATE_DENIED" in response.json()["detail"]


async def test_accounts_list_policy_resolution_fails_closed_when_unresolved(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)

    app = cast(Any, client._transport).app
    app.dependency_overrides[get_tenant_policy_resolver] = lambda: StubResolver(None)
    try:
        response = await client.get("/api/v1/clients", headers=headers)
    finally:
        app.dependency_overrides.pop(get_tenant_policy_resolver, None)

    assert response.status_code == 403
    assert response.json()["code"] == "policy_engine_unresolved_tenant"
