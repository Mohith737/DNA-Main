from __future__ import annotations

from datetime import date

import pytest
from httpx import AsyncClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import IdempotencyRecord, TimesheetEntry, TimesheetWeek
from tests.admin_jwt import make_api_jwt
from tests.utils import seed_client, seed_project, seed_user


async def _seed_user_and_project(session: AsyncSession) -> None:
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


@pytest.mark.asyncio
async def test_time_api_validation_error_uses_problem_details_envelope(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    await _seed_user_and_project(db_session)
    headers = await _login(client)
    headers["X-Correlation-Id"] = "corr-contract-1"

    response = await client.post(
        "/api/v1/timesheets/entries",
        json={
            "project_id": 1,
            "work_date": date.today().isoformat(),
            "minutes": 0,
            "description": "invalid",
        },
        headers=headers,
    )

    body = response.json()
    assert response.status_code == 422
    assert body["code"] == "validation_failed"
    assert body["correlation_id"] == "corr-contract-1"
    assert "remediation_hint" in body
    assert isinstance(body["detail"], list)
    assert isinstance(body["errors"], list)
    assert response.headers["X-Correlation-Id"] == "corr-contract-1"


@pytest.mark.asyncio
async def test_time_api_business_error_uses_problem_details_envelope(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    await _seed_user_and_project(db_session)
    headers = await _login(client)
    headers["X-Correlation-Id"] = "corr-contract-2"

    response = await client.get(
        "/api/v1/timesheets/entries/999999",
        headers=headers,
    )

    body = response.json()
    assert response.status_code == 404
    assert body["code"] == "not_found"
    assert body["correlation_id"] == "corr-contract-2"
    assert body["title"] == "Application Error"
    assert response.headers["X-Correlation-Id"] == "corr-contract-2"


@pytest.mark.asyncio
async def test_openapi_contract_includes_timesheet_entry_schema(client: AsyncClient) -> None:
    response = await client.get("/openapi.json")
    assert response.status_code == 200
    body = response.json()

    schemas = body["components"]["schemas"]
    assert "TimesheetEntryCreate" in schemas
    props = schemas["TimesheetEntryCreate"]["properties"]
    assert set(["project_id", "work_date", "minutes", "description"]).issubset(props.keys())
