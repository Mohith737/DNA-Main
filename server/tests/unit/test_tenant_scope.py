from __future__ import annotations

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.tenant_scope import register_tenant_scope_events, set_session_tenant
from app.domains.accounts.models import Client

register_tenant_scope_events()


@pytest.mark.asyncio
async def test_tenant_scope_filters_select_and_get(db_session: AsyncSession) -> None:
    tenant_a = Client(tenant_id="tenant-a", name="Client A", is_active=True)
    tenant_b = Client(tenant_id="tenant-b", name="Client B", is_active=True)
    db_session.add_all([tenant_a, tenant_b])
    await db_session.commit()

    set_session_tenant(db_session, "tenant-a")

    rows = (await db_session.execute(select(Client).order_by(Client.id.asc()))).scalars().all()
    row_ids = {row.id for row in rows}
    assert all(row.tenant_id == "tenant-a" for row in rows)
    assert tenant_a.id in row_ids
    assert tenant_b.id not in row_ids

    same_tenant = await db_session.get(Client, tenant_a.id)
    other_tenant = await db_session.get(Client, tenant_b.id)
    assert same_tenant is not None
    assert other_tenant is None


@pytest.mark.asyncio
async def test_tenant_scope_sets_tenant_on_insert(db_session: AsyncSession) -> None:
    set_session_tenant(db_session, "tenant-a")

    client = Client(name="Scoped Insert", is_active=True)
    db_session.add(client)
    await db_session.flush()

    assert client.tenant_id == "tenant-a"


@pytest.mark.asyncio
async def test_tenant_scope_rejects_mismatched_insert_tenant(db_session: AsyncSession) -> None:
    set_session_tenant(db_session, "tenant-a")

    db_session.add(Client(tenant_id="tenant-b", name="Wrong Tenant", is_active=True))

    with pytest.raises(ValueError, match="mismatched tenant_id"):
        await db_session.flush()
