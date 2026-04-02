"""
Integration tests for API validation.

Tests that the API correctly validates input and returns appropriate
HTTP 422 Unprocessable Entity responses with validation error details.
"""

from __future__ import annotations

from datetime import date, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.api_tokens import ApiTokenIssuerUnavailable
from app.db.models import IdempotencyRecord, TimesheetEntry, TimesheetWeek
from tests.admin_jwt import make_admin_jwt, make_api_jwt
from tests.utils import seed_client, seed_project, seed_user


async def _seed_user_and_project(session: AsyncSession) -> None:
    """Seed database with test user and project."""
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
async def test_admin_impersonate_returns_bearer_token(client: AsyncClient) -> None:
    """Admin impersonate returns a bearer token payload."""
    response = await client.post(
        "/api/admin/impersonate",
        headers={"Authorization": f"Bearer {make_admin_jwt()}"},
        json={"email": "intern@dna.example.com", "full_name": "Intern User"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["token_type"] == "Bearer"
    assert isinstance(data["access_token"], str) and data["access_token"]
    assert data["tenant_id"] == "tenant-test"


@pytest.mark.asyncio
async def test_admin_impersonate_configuration_error_includes_env_guidance(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def _raise_unavailable(*, user, tenant_id, subject=None):
        _ = (user, tenant_id, subject)
        raise ApiTokenIssuerUnavailable("API token issuing is not configured.")

    monkeypatch.setattr("app.api.routes.admin.issue_api_token", _raise_unavailable)

    response = await client.post(
        "/api/admin/impersonate",
        headers={"Authorization": f"Bearer {make_admin_jwt()}"},
        json={"email": "intern@dna.example.com", "full_name": "Intern User"},
    )
    assert response.status_code == 503
    assert "API_JWT_PRIVATE_KEY_B64" in response.text
    assert "API_JWT_PRIVATE_KEY_KID" in response.text


@pytest.mark.asyncio
async def test_create_timesheet_invalid_minutes_zero_returns_422(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test that minutes=0 returns 422."""
    await _seed_user_and_project(db_session)
    headers = await _login(client)

    response = await client.post(
        "/api/v1/timesheets/entries",
        json={
            "project_id": 1,
            "work_date": str(date.today()),
            "minutes": 0,
            "description": "Test",
        },
        headers=headers,
    )
    assert response.status_code == 422
    assert "minutes" in response.json()["detail"][0]["loc"]


@pytest.mark.asyncio
async def test_create_timesheet_invalid_minutes_negative_returns_422(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test that negative minutes returns 422."""
    await _seed_user_and_project(db_session)
    headers = await _login(client)

    response = await client.post(
        "/api/v1/timesheets/entries",
        json={
            "project_id": 1,
            "work_date": str(date.today()),
            "minutes": -10,
            "description": "Test",
        },
        headers=headers,
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_timesheet_invalid_minutes_too_large_returns_422(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test that minutes > 1440 returns 422."""
    await _seed_user_and_project(db_session)
    headers = await _login(client)

    response = await client.post(
        "/api/v1/timesheets/entries",
        json={
            "project_id": 1,
            "work_date": str(date.today()),
            "minutes": 1441,
            "description": "Test",
        },
        headers=headers,
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_timesheet_invalid_project_id_zero_returns_422(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test that project_id=0 returns 422."""
    await _seed_user_and_project(db_session)
    headers = await _login(client)

    response = await client.post(
        "/api/v1/timesheets/entries",
        json={
            "project_id": 0,
            "work_date": str(date.today()),
            "minutes": 480,
            "description": "Test",
        },
        headers=headers,
    )
    assert response.status_code == 422
    assert "project_id" in response.json()["detail"][0]["loc"]


@pytest.mark.asyncio
async def test_create_timesheet_future_work_date_returns_422(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test that future work_date returns 422."""
    await _seed_user_and_project(db_session)
    headers = await _login(client)

    future_date = date.today() + timedelta(days=1)
    response = await client.post(
        "/api/v1/timesheets/entries",
        json={
            "project_id": 1,
            "work_date": str(future_date),
            "minutes": 480,
            "description": "Test",
        },
        headers=headers,
    )
    assert response.status_code == 422
    assert "work_date" in response.json()["detail"][0]["loc"]


@pytest.mark.asyncio
async def test_create_timesheet_description_with_leading_space_returns_422(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test that description with leading space returns 422."""
    await _seed_user_and_project(db_session)
    headers = await _login(client)

    response = await client.post(
        "/api/v1/timesheets/entries",
        json={
            "project_id": 1,
            "work_date": str(date.today()),
            "minutes": 480,
            "description": " Invalid description",
        },
        headers=headers,
    )
    assert response.status_code == 422
    assert "description" in response.json()["detail"][0]["loc"]


@pytest.mark.asyncio
async def test_create_timesheet_description_too_long_returns_422(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test that description > 500 chars returns 422."""
    await _seed_user_and_project(db_session)
    headers = await _login(client)

    response = await client.post(
        "/api/v1/timesheets/entries",
        json={
            "project_id": 1,
            "work_date": str(date.today()),
            "minutes": 480,
            "description": "a" * 501,
        },
        headers=headers,
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_client_empty_name_returns_422(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test that empty client name returns 422."""
    await _seed_user_and_project(db_session)
    headers = await _login(client)

    response = await client.post(
        "/api/v1/clients",
        json={"name": "", "is_active": True},
        headers=headers,
    )
    assert response.status_code == 422
    assert "name" in response.json()["detail"][0]["loc"]


@pytest.mark.asyncio
async def test_create_client_name_too_long_returns_422(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test that client name > 200 chars returns 422."""
    await _seed_user_and_project(db_session)
    headers = await _login(client)

    response = await client.post(
        "/api/v1/clients",
        json={"name": "a" * 201, "is_active": True},
        headers=headers,
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_project_invalid_client_id_zero_returns_422(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test that project with client_id=0 returns 422."""
    await _seed_user_and_project(db_session)
    headers = await _login(client)

    response = await client.post(
        "/api/v1/projects",
        json={"client_id": 0, "name": "Test Project", "is_active": True},
        headers=headers,
    )
    assert response.status_code == 422
    assert "client_id" in response.json()["detail"][0]["loc"]


@pytest.mark.asyncio
async def test_create_project_empty_name_returns_422(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test that empty project name returns 422."""
    await _seed_user_and_project(db_session)
    headers = await _login(client)

    response = await client.post(
        "/api/v1/projects",
        json={"client_id": 1, "name": "", "is_active": True},
        headers=headers,
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_valid_timesheet_entry_passes_validation(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test that valid timesheet entry passes validation (may fail at service layer)."""
    await _seed_user_and_project(db_session)
    headers = await _login(client)

    response = await client.post(
        "/api/v1/timesheets/entries",
        json={
            "project_id": 1,
            "work_date": str(date.today()),
            "minutes": 480,
            "description": "Valid entry",
        },
        headers={**headers, "Idempotency-Key": "validation-valid-timesheet-entry"},
    )
    # Should succeed (timesheet entry created)
    assert response.status_code in [200, 201]


@pytest.mark.asyncio
async def test_valid_project_passes_validation(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test that valid project passes validation."""
    await _seed_user_and_project(db_session)
    headers = await _login(client)

    response = await client.post(
        "/api/v1/projects",
        json={"client_id": 1, "name": "Valid Project", "is_active": True},
        headers=headers,
    )
    # Should pass validation (may fail at db layer with duplicate)
    assert response.status_code != 422
