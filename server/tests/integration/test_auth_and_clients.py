from __future__ import annotations

from datetime import UTC, datetime, timedelta

import jwt
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.api_jwt_keys import ApiJwtKeyProviderUnavailable
from tests.admin_jwt import TEST_ADMIN_KID, TEST_ADMIN_PRIVATE_KEY, make_admin_jwt, make_api_jwt
from tests.utils import seed_client, seed_user


async def _seed_user_and_client(session: AsyncSession) -> None:
    await seed_user(session)
    await seed_client(session)
    await session.commit()


async def _login(client: AsyncClient) -> dict[str, str]:
    _ = client
    return {
        "Authorization": f"Bearer {make_api_jwt()}",
        "X-Tenant-Id": "tenant-test",
    }


async def test_auth_required(client: AsyncClient, db_session: AsyncSession) -> None:
    await _seed_user_and_client(db_session)

    resp = await client.get("/api/v1/clients")
    assert resp.status_code == 401


async def test_api_auth_rejects_invalid_bearer_token(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed_user_and_client(db_session)

    response = await client.get(
        "/api/v1/clients",
        headers={"Authorization": "Bearer invalid-token", "X-Tenant-Id": "tenant-test"},
    )

    assert response.status_code == 401
    assert response.json()["code"] == "invalid_token"


async def test_api_auth_rejects_tenant_mismatch(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed_user_and_client(db_session)

    response = await client.get(
        "/api/v1/clients",
        headers={
            "Authorization": f"Bearer {make_api_jwt(tenant_id='tenant-test')}",
            "X-Tenant-Id": "tenant-other",
        },
    )

    assert response.status_code == 403
    assert response.json()["code"] == "tenant_context_mismatch"


async def test_api_auth_rejects_missing_sub_claim(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed_user_and_client(db_session)
    now = datetime.now(UTC)
    token = jwt.encode(
        {
            "user_id": 1,
            "tenant_id": "tenant-test",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=5)).timestamp()),
        },
        TEST_ADMIN_PRIVATE_KEY,
        algorithm="RS256",
        headers={"kid": TEST_ADMIN_KID},
    )

    response = await client.get(
        "/api/v1/clients",
        headers={"Authorization": f"Bearer {token}", "X-Tenant-Id": "tenant-test"},
    )

    assert response.status_code == 401
    assert response.json()["code"] == "invalid_token"


async def test_api_auth_rejects_non_positive_user_id_claim(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed_user_and_client(db_session)
    now = datetime.now(UTC)
    token = jwt.encode(
        {
            "sub": "test-user",
            "user_id": 0,
            "tenant_id": "tenant-test",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=5)).timestamp()),
        },
        TEST_ADMIN_PRIVATE_KEY,
        algorithm="RS256",
        headers={"kid": TEST_ADMIN_KID},
    )

    response = await client.get(
        "/api/v1/clients",
        headers={"Authorization": f"Bearer {token}", "X-Tenant-Id": "tenant-test"},
    )

    assert response.status_code == 401
    assert response.json()["code"] == "invalid_token"


async def test_api_auth_rejects_whitespace_padded_tenant_claim(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed_user_and_client(db_session)
    now = datetime.now(UTC)
    token = jwt.encode(
        {
            "sub": "test-user",
            "user_id": 1,
            "tenant_id": " tenant-test ",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=5)).timestamp()),
        },
        TEST_ADMIN_PRIVATE_KEY,
        algorithm="RS256",
        headers={"kid": TEST_ADMIN_KID},
    )

    response = await client.get(
        "/api/v1/clients",
        headers={"Authorization": f"Bearer {token}", "X-Tenant-Id": "tenant-test"},
    )

    assert response.status_code == 401
    assert response.json()["code"] == "invalid_token"


@pytest.mark.asyncio
async def test_api_auth_fails_closed_when_key_provider_unavailable(
    client: AsyncClient, db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    await _seed_user_and_client(db_session)

    class _FailingProvider:
        async def get_key(self, kid: str) -> None:
            _ = kid
            raise ApiJwtKeyProviderUnavailable("unavailable")

    monkeypatch.setattr("app.auth.deps.get_api_jwt_key_provider", lambda: _FailingProvider())

    response = await client.get(
        "/api/v1/clients",
        headers={
            "Authorization": f"Bearer {make_api_jwt()}",
            "X-Tenant-Id": "tenant-test",
        },
    )

    assert response.status_code == 401
    assert response.json()["code"] == "auth_key_provider_unavailable"


async def test_clients_happy_path(client: AsyncClient, db_session: AsyncSession) -> None:
    await _seed_user_and_client(db_session)
    headers = await _login(client)

    resp = await client.get("/api/v1/clients", headers=headers)
    assert resp.status_code == 200
    assert isinstance(resp.json()["items"], list)

    resp = await client.post(
        "/api/v1/clients",
        headers={**headers, "Idempotency-Key": "accounts-client-create-happy"},
        json={"name": "X"},
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == "X"


async def test_clients_not_found(client: AsyncClient, db_session: AsyncSession) -> None:
    await _seed_user_and_client(db_session)
    headers = await _login(client)

    resp = await client.get("/api/v1/clients/999", headers=headers)
    assert resp.status_code == 404


async def test_clients_list_supports_cursor_pagination(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed_user_and_client(db_session)
    headers = await _login(client)

    first_create = await client.post(
        "/api/v1/clients",
        headers={**headers, "Idempotency-Key": "accounts-client-page-1"},
        json={"name": "Client A"},
    )
    assert first_create.status_code == 200

    second_create = await client.post(
        "/api/v1/clients",
        headers={**headers, "Idempotency-Key": "accounts-client-page-2"},
        json={"name": "Client B"},
    )
    assert second_create.status_code == 200

    first_page = await client.get("/api/v1/clients?limit=1", headers=headers)
    assert first_page.status_code == 200
    assert len(first_page.json()["items"]) == 1
    assert first_page.json()["next_cursor"] is not None

    second_page = await client.get(
        f"/api/v1/clients?limit=1&cursor={first_page.json()['next_cursor']}",
        headers=headers,
    )
    assert second_page.status_code == 200
    assert len(second_page.json()["items"]) == 1
    assert second_page.json()["items"][0]["id"] != first_page.json()["items"][0]["id"]


async def test_admin_create_and_list_users(client: AsyncClient, db_session: AsyncSession) -> None:
    await _seed_user_and_client(db_session)
    token = make_admin_jwt()

    resp = await client.post(
        "/api/admin/users",
        headers={"Authorization": f"Bearer {token}"},
        json={"email": "newuser@dna.example.com", "full_name": "New User"},
    )
    assert resp.status_code == 200
    assert resp.json()["email"] == "newuser@dna.example.com"

    resp = await client.get("/api/admin/users", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    emails = {user["email"] for user in resp.json()}
    assert "newuser@dna.example.com" in emails
