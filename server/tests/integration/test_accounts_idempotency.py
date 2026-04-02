from __future__ import annotations

from datetime import datetime, timedelta

from httpx import AsyncClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    BusinessUnit,
    Client,
    IdempotencyRecord,
    IdempotencyStatus,
    Project,
    TimesheetEntry,
    TimesheetWeek,
)
from app.domains.timesheets.idempotency import payload_hash_json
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


async def test_accounts_mutations_require_idempotency_key(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)

    create_without_key = await client.post(
        "/api/v1/clients", headers=headers, json={"name": "Acme"}
    )
    assert create_without_key.status_code == 400
    assert create_without_key.json()["code"] == "missing_idempotency_key"

    create_ok = await client.post(
        "/api/v1/clients",
        headers={**headers, "Idempotency-Key": "accounts-client-create"},
        json={"name": "Acme"},
    )
    assert create_ok.status_code == 200
    client_id = create_ok.json()["id"]

    patch_without_key = await client.patch(
        f"/api/v1/clients/{client_id}", headers=headers, json={"name": "Acme Updated"}
    )
    assert patch_without_key.status_code == 400
    assert patch_without_key.json()["code"] == "missing_idempotency_key"

    project_without_key = await client.post(
        "/api/v1/projects",
        headers=headers,
        json={"client_id": client_id, "name": "Implementation", "is_active": True},
    )
    assert project_without_key.status_code == 400
    assert project_without_key.json()["code"] == "missing_idempotency_key"

    bu_without_key = await client.post(
        "/api/v1/business-units",
        headers=headers,
        json={"client_id": client_id, "name": "Consulting", "is_active": True},
    )
    assert bu_without_key.status_code == 400
    assert bu_without_key.json()["code"] == "missing_idempotency_key"


async def test_accounts_create_client_replays_cached_response(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)
    req_headers = {**headers, "Idempotency-Key": "accounts-client-replay"}
    payload = {"name": "Replay Co", "is_active": True}

    first = await client.post("/api/v1/clients", headers=req_headers, json=payload)
    second = await client.post("/api/v1/clients", headers=req_headers, json=payload)

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json() == first.json()

    listed = await client.get("/api/v1/clients", headers=headers)
    assert listed.status_code == 200
    assert len(listed.json()["items"]) == 1


async def test_accounts_create_client_rejects_payload_mismatch_for_same_key(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)
    req_headers = {**headers, "Idempotency-Key": "accounts-client-conflict"}

    first = await client.post("/api/v1/clients", headers=req_headers, json={"name": "First"})
    assert first.status_code == 200

    conflict = await client.post(
        "/api/v1/clients", headers=req_headers, json={"name": "Different Payload"}
    )
    assert conflict.status_code == 409
    assert conflict.json()["code"] == "idempotency_key_conflict"


async def test_accounts_create_client_rejects_duplicate_in_progress(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)
    key = "accounts-client-in-progress"
    payload = {"name": "In Progress", "is_active": True}

    db_session.add(
        IdempotencyRecord(
            tenant_id="tenant-test",
            actor_user_id=1,
            method="POST",
            route="/api/v1/clients",
            idempotency_key=key,
            request_hash=payload_hash_json(payload),
            status=IdempotencyStatus.in_progress,
            expires_at=datetime.now().replace(microsecond=0) + timedelta(hours=24),
        )
    )
    await db_session.commit()

    response = await client.post(
        "/api/v1/clients", headers={**headers, "Idempotency-Key": key}, json=payload
    )

    assert response.status_code == 409
    assert response.json()["code"] == "idempotency_request_in_progress"
