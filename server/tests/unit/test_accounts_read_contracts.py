from __future__ import annotations

import pytest
from sqlalchemy import delete, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.accounts_read_contracts import (
    ListAccountsBusinessUnitRequest,
    ListAccountsClientRequest,
)
from app.db.models import BusinessUnit, Client
from app.domains.accounts.queries import (
    _build_business_unit_query,
    _build_client_query,
    list_accounts_business_unit_contract,
    list_accounts_client_contract,
)


async def _create_contract_views(session: AsyncSession) -> None:
    await session.execute(text("DROP VIEW IF EXISTS vw_accounts_business_unit_v1"))
    await session.execute(text("DROP VIEW IF EXISTS vw_accounts_client_v1"))

    await session.execute(
        text(
            """
            CREATE VIEW vw_accounts_client_v1 AS
            SELECT
                c.tenant_id AS tenant_id,
                c.id AS client_id,
                c.name AS name,
                c.description AS description,
                c.is_active AS is_active
            FROM clients c
            """
        )
    )
    await session.execute(
        text(
            """
            CREATE VIEW vw_accounts_business_unit_v1 AS
            SELECT
                bu.tenant_id AS tenant_id,
                bu.id AS business_unit_id,
                bu.client_id AS client_id,
                bu.name AS name,
                bu.description AS description,
                bu.is_active AS is_active
            FROM business_units bu
            """
        )
    )
    await session.commit()


@pytest.mark.asyncio
async def test_accounts_client_view_schema_is_stable(db_session: AsyncSession) -> None:
    await _create_contract_views(db_session)

    cols = (
        (await db_session.execute(text("PRAGMA table_info(vw_accounts_client_v1)")))
        .mappings()
        .all()
    )
    assert [col["name"] for col in cols] == [
        "tenant_id",
        "client_id",
        "name",
        "description",
        "is_active",
    ]


@pytest.mark.asyncio
async def test_accounts_contract_queries_use_published_view_names() -> None:
    client_query = _build_client_query(ListAccountsClientRequest(tenant_id="tenant-test", limit=5))
    client_sql = str(client_query.compile(compile_kwargs={"literal_binds": True}))
    assert "vw_accounts_client_v1" in client_sql
    assert "clients" not in client_sql

    bu_query = _build_business_unit_query(
        ListAccountsBusinessUnitRequest(tenant_id="tenant-test", limit=5)
    )
    bu_sql = str(bu_query.compile(compile_kwargs={"literal_binds": True}))
    assert "vw_accounts_business_unit_v1" in bu_sql
    assert "business_units" not in bu_sql


@pytest.mark.asyncio
async def test_accounts_contract_lists_are_tenant_scoped_with_cursor(
    db_session: AsyncSession,
) -> None:
    await db_session.execute(delete(BusinessUnit))
    await db_session.execute(delete(Client))

    client_a = Client(tenant_id="tenant-a", name="Acme", description="A", is_active=True)
    client_b = Client(tenant_id="tenant-a", name="Globex", description="B", is_active=True)
    client_other = Client(tenant_id="tenant-b", name="Other", description="C", is_active=True)
    db_session.add_all([client_a, client_b, client_other])
    await db_session.flush()

    db_session.add_all(
        [
            BusinessUnit(
                tenant_id="tenant-a",
                client_id=client_a.id,
                name="Retail",
                description=None,
                is_active=True,
            ),
            BusinessUnit(
                tenant_id="tenant-a",
                client_id=client_a.id,
                name="Wealth",
                description=None,
                is_active=True,
            ),
            BusinessUnit(
                tenant_id="tenant-b",
                client_id=client_other.id,
                name="Ignore",
                description=None,
                is_active=True,
            ),
        ]
    )
    await db_session.commit()
    await _create_contract_views(db_session)

    clients_first = await list_accounts_client_contract(
        db_session,
        ListAccountsClientRequest(tenant_id="tenant-a", limit=1),
    )
    assert len(clients_first.items) == 1
    assert clients_first.next_cursor is not None

    clients_second = await list_accounts_client_contract(
        db_session,
        ListAccountsClientRequest(tenant_id="tenant-a", limit=1, cursor=clients_first.next_cursor),
    )
    assert len(clients_second.items) == 1
    assert clients_second.items[0].name != clients_first.items[0].name

    business_units = await list_accounts_business_unit_contract(
        db_session,
        ListAccountsBusinessUnitRequest(tenant_id="tenant-a", client_id=client_a.id, limit=10),
    )
    assert len(business_units.items) == 2
    assert {row.name for row in business_units.items} == {"Retail", "Wealth"}
