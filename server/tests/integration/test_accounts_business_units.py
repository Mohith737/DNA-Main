from __future__ import annotations

from typing import Any, cast

from httpx import AsyncClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_tenant_policy_resolver
from app.core.policy import AllowAllPolicyEngine, StaticTenantPolicyResolver
from app.db.models import BusinessUnit, Client, Project, TimesheetEntry, TimesheetWeek
from tests.admin_jwt import make_api_jwt
from tests.utils import seed_client, seed_user


async def _seed(session: AsyncSession) -> None:
    await session.execute(delete(BusinessUnit))
    await session.execute(delete(Project))
    await session.execute(delete(TimesheetEntry))
    await session.execute(delete(TimesheetWeek))
    await session.execute(delete(Client))
    await seed_user(session)
    await session.commit()


async def _login(client: AsyncClient) -> dict[str, str]:
    _ = client
    return {"Authorization": f"Bearer {make_api_jwt()}", "X-Tenant-Id": "tenant-test"}


async def test_business_units_crud_happy_path(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)
    seeded_client = await seed_client(db_session, name="JPMC", tenant_id="tenant-test")
    await db_session.commit()

    create = await client.post(
        "/api/v1/business-units",
        headers={
            **headers,
            "X-Tenant-Id": "tenant-test",
            "Idempotency-Key": "accounts-bu-create",
        },
        json={
            "client_id": seeded_client.id,
            "name": "Asset and Wealth",
            "description": "BU context",
            "is_active": True,
        },
    )
    assert create.status_code == 200
    bu_id = create.json()["id"]

    fetch = await client.get(
        f"/api/v1/business-units/{bu_id}",
        headers={**headers, "X-Tenant-Id": "tenant-test"},
    )
    assert fetch.status_code == 200
    assert fetch.json()["name"] == "Asset and Wealth"

    update = await client.patch(
        f"/api/v1/business-units/{bu_id}",
        headers={
            **headers,
            "X-Tenant-Id": "tenant-test",
            "Idempotency-Key": "accounts-bu-update",
        },
        json={"description": "Updated context", "is_active": False},
    )
    assert update.status_code == 200
    assert update.json()["description"] == "Updated context"
    assert update.json()["is_active"] is False

    listed = await client.get(
        f"/api/v1/business-units?client_id={seeded_client.id}",
        headers={**headers, "X-Tenant-Id": "tenant-test"},
    )
    assert listed.status_code == 200
    assert len(listed.json()["items"]) == 1


async def test_business_units_are_tenant_isolated(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)
    client_a = await seed_client(db_session, name="JPMC", tenant_id="tenant-a")
    _ = await seed_client(db_session, name="JPMC", tenant_id="tenant-b")
    await db_session.commit()

    app = cast(Any, client._transport).app
    app.dependency_overrides[get_tenant_policy_resolver] = lambda: StaticTenantPolicyResolver(
        {"tenant-a": AllowAllPolicyEngine(), "tenant-b": AllowAllPolicyEngine()}
    )
    try:
        created = await client.post(
            "/api/v1/business-units",
            headers={
                **headers,
                "Authorization": f"Bearer {make_api_jwt(tenant_id='tenant-a')}",
                "X-Tenant-Id": "tenant-a",
                "Idempotency-Key": "accounts-bu-tenant-create",
            },
            json={
                "client_id": client_a.id,
                "name": "Retail Banking",
                "description": None,
                "is_active": True,
            },
        )
        assert created.status_code == 200
        bu_id = created.json()["id"]

        cross_tenant = await client.get(
            f"/api/v1/business-units/{bu_id}",
            headers={
                **headers,
                "Authorization": f"Bearer {make_api_jwt(tenant_id='tenant-b')}",
                "X-Tenant-Id": "tenant-b",
            },
        )
        assert cross_tenant.status_code == 404
    finally:
        app.dependency_overrides.pop(get_tenant_policy_resolver, None)
