from __future__ import annotations

import pytest
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import BusinessUnit, Client


@pytest.mark.asyncio
async def test_business_unit_persists_with_client_relation(db_session: AsyncSession) -> None:
    await db_session.execute(delete(BusinessUnit))
    await db_session.execute(delete(Client))
    await db_session.commit()

    client = Client(tenant_id="tenant-a", name="Acme", description="Client", is_active=True)
    db_session.add(client)
    await db_session.flush()

    bu = BusinessUnit(
        tenant_id="tenant-a",
        client_id=client.id,
        name="Retail Banking",
        description="Primary BU",
        is_active=True,
    )
    db_session.add(bu)
    await db_session.commit()

    persisted = (await db_session.execute(select(BusinessUnit))).scalar_one()
    assert persisted.client_id == client.id
    assert persisted.tenant_id == "tenant-a"
    assert persisted.name == "Retail Banking"


@pytest.mark.asyncio
async def test_business_unit_name_unique_per_tenant_client(db_session: AsyncSession) -> None:
    await db_session.execute(delete(BusinessUnit))
    await db_session.execute(delete(Client))
    await db_session.commit()

    client = Client(tenant_id="tenant-a", name="Acme", description=None, is_active=True)
    db_session.add(client)
    await db_session.flush()

    db_session.add(
        BusinessUnit(
            tenant_id="tenant-a",
            client_id=client.id,
            name="Asset and Wealth",
            description=None,
            is_active=True,
        )
    )
    await db_session.commit()

    db_session.add(
        BusinessUnit(
            tenant_id="tenant-a",
            client_id=client.id,
            name="Asset and Wealth",
            description=None,
            is_active=True,
        )
    )
    with pytest.raises(IntegrityError):
        await db_session.commit()


@pytest.mark.asyncio
async def test_business_unit_name_can_repeat_across_tenants(db_session: AsyncSession) -> None:
    await db_session.execute(delete(BusinessUnit))
    await db_session.execute(delete(Client))
    await db_session.commit()

    client_a = Client(tenant_id="tenant-a", name="Acme", description=None, is_active=True)
    client_b = Client(tenant_id="tenant-b", name="Acme", description=None, is_active=True)
    db_session.add_all([client_a, client_b])
    await db_session.flush()

    db_session.add_all(
        [
            BusinessUnit(
                tenant_id="tenant-a",
                client_id=client_a.id,
                name="Markets",
                description=None,
                is_active=True,
            ),
            BusinessUnit(
                tenant_id="tenant-b",
                client_id=client_b.id,
                name="Markets",
                description=None,
                is_active=True,
            ),
        ]
    )
    await db_session.commit()

    rows = (
        (await db_session.execute(select(BusinessUnit).order_by(BusinessUnit.tenant_id)))
        .scalars()
        .all()
    )
    assert [row.tenant_id for row in rows] == ["tenant-a", "tenant-b"]
