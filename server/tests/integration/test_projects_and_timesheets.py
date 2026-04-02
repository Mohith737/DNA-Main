from __future__ import annotations

from datetime import date, datetime, timedelta

from httpx import AsyncClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import IdempotencyRecord, IdempotencyStatus, TimesheetEntry, TimesheetWeek
from app.domains.timesheets.idempotency import payload_hash_json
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


async def test_projects_and_timesheets(client: AsyncClient, db_session: AsyncSession) -> None:
    await _seed(db_session)
    headers = await _login(client)

    resp = await client.get("/api/v1/projects", headers=headers)
    assert resp.status_code == 200

    resp = await client.post(
        "/api/v1/timesheets/entries",
        headers={**headers, "Idempotency-Key": "timesheet-create-1"},
        json={
            "project_id": 1,
            "work_date": date.today().isoformat(),
            "minutes": 60,
            "description": "Work",
        },
    )
    assert resp.status_code == 200
    entry_id = resp.json()["id"]

    resp = await client.get(f"/api/v1/timesheets/entries/{entry_id}", headers=headers)
    assert resp.status_code == 200

    resp = await client.patch(
        f"/api/v1/timesheets/entries/{entry_id}",
        headers={**headers, "Idempotency-Key": "timesheet-update-1"},
        json={"minutes": 90},
    )
    assert resp.status_code == 200

    resp = await client.delete(
        f"/api/v1/timesheets/entries/{entry_id}",
        headers={**headers, "Idempotency-Key": "timesheet-delete-1"},
    )
    assert resp.status_code == 200


async def test_projects_not_found(client: AsyncClient, db_session: AsyncSession) -> None:
    await _seed(db_session)
    headers = await _login(client)

    resp = await client.get("/api/v1/projects/999", headers=headers)
    assert resp.status_code == 404


async def test_timesheets_invalid_minutes(client: AsyncClient, db_session: AsyncSession) -> None:
    """Test that invalid minutes returns 422 validation error (not 400 from service layer)."""
    await _seed(db_session)
    headers = await _login(client)

    resp = await client.post(
        "/api/v1/timesheets/entries",
        headers={**headers, "Idempotency-Key": "timesheet-create-invalid"},
        json={
            "project_id": 1,
            "work_date": date.today().isoformat(),
            "minutes": 0,
            "description": "Bad",
        },
    )
    # Now Pydantic validates before service layer, so we get 422 instead of 400
    assert resp.status_code == 422


async def test_timesheet_create_requires_tenant_header(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)
    headers.pop("X-Tenant-Id")

    resp = await client.post(
        "/api/v1/timesheets/entries",
        headers=headers,
        json={
            "project_id": 1,
            "work_date": date.today().isoformat(),
            "minutes": 60,
            "description": "Work",
        },
    )

    assert resp.status_code == 400
    assert resp.json()["code"] == "missing_tenant_context"


async def test_timesheet_mutations_require_idempotency_key(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)

    create_resp = await client.post(
        "/api/v1/timesheets/entries",
        headers=headers,
        json={
            "project_id": 1,
            "work_date": date.today().isoformat(),
            "minutes": 60,
            "description": "Work",
        },
    )
    assert create_resp.status_code == 400
    assert create_resp.json()["code"] == "missing_idempotency_key"

    create_ok = await client.post(
        "/api/v1/timesheets/entries",
        headers={**headers, "Idempotency-Key": "timesheet-create-key"},
        json={
            "project_id": 1,
            "work_date": date.today().isoformat(),
            "minutes": 60,
            "description": "Work",
        },
    )
    assert create_ok.status_code == 200
    entry_id = create_ok.json()["id"]

    patch_resp = await client.patch(
        f"/api/v1/timesheets/entries/{entry_id}",
        headers=headers,
        json={"minutes": 90},
    )
    assert patch_resp.status_code == 400
    assert patch_resp.json()["code"] == "missing_idempotency_key"

    delete_resp = await client.delete(f"/api/v1/timesheets/entries/{entry_id}", headers=headers)
    assert delete_resp.status_code == 400
    assert delete_resp.json()["code"] == "missing_idempotency_key"

    submit_resp = await client.post(
        f"/api/v1/timesheets/weeks/{date.today().isoformat()}/submit", headers=headers
    )
    assert submit_resp.status_code == 400
    assert submit_resp.json()["code"] == "missing_idempotency_key"


async def test_timesheet_create_replays_cached_response_for_same_key_and_payload(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)
    req_headers = {**headers, "Idempotency-Key": "timesheet-create-replay"}
    payload = {
        "project_id": 1,
        "work_date": date.today().isoformat(),
        "minutes": 60,
        "description": "Work",
    }
    baseline = await client.get(
        f"/api/v1/timesheets/entries?from={date.today().isoformat()}&to={date.today().isoformat()}",
        headers=headers,
    )
    assert baseline.status_code == 200
    baseline_count = len(baseline.json())

    first = await client.post("/api/v1/timesheets/entries", headers=req_headers, json=payload)
    second = await client.post("/api/v1/timesheets/entries", headers=req_headers, json=payload)

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json() == first.json()

    list_resp = await client.get(
        f"/api/v1/timesheets/entries?from={date.today().isoformat()}&to={date.today().isoformat()}",
        headers=headers,
    )
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == baseline_count + 1


async def test_timesheet_create_returns_conflict_when_payload_differs_for_same_key(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)
    req_headers = {**headers, "Idempotency-Key": "timesheet-create-conflict"}
    payload = {
        "project_id": 1,
        "work_date": date.today().isoformat(),
        "minutes": 60,
        "description": "Work",
    }

    first = await client.post("/api/v1/timesheets/entries", headers=req_headers, json=payload)
    assert first.status_code == 200

    conflict = await client.post(
        "/api/v1/timesheets/entries",
        headers=req_headers,
        json={**payload, "minutes": 120},
    )
    assert conflict.status_code == 409
    assert conflict.json()["code"] == "idempotency_key_conflict"


async def test_timesheet_create_returns_conflict_when_duplicate_request_in_progress(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)
    key = "timesheet-create-in-progress"
    payload = {
        "project_id": 1,
        "work_date": date.today().isoformat(),
        "minutes": 60,
        "description": "Work",
    }

    db_session.add(
        IdempotencyRecord(
            tenant_id="tenant-test",
            actor_user_id=1,
            method="POST",
            route="/api/v1/timesheets/entries",
            idempotency_key=key,
            request_hash=payload_hash_json(payload),
            status=IdempotencyStatus.in_progress,
            expires_at=datetime.now().replace(microsecond=0) + timedelta(hours=24),
        )
    )
    await db_session.commit()

    resp = await client.post(
        "/api/v1/timesheets/entries",
        headers={**headers, "Idempotency-Key": key},
        json=payload,
    )
    assert resp.status_code == 409
    assert resp.json()["code"] == "idempotency_request_in_progress"
