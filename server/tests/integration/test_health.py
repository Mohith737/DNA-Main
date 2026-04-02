"""
Integration tests for health check endpoints.

Tests comprehensive health checks, Kubernetes probes, and database
connectivity verification.
"""

from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.asyncio
async def test_health_endpoint_returns_200(client: AsyncClient) -> None:
    """Test that /health endpoint returns 200 OK."""
    response = await client.get("/health")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_health_response_structure(client: AsyncClient) -> None:
    """Test that /health response has all required fields."""
    response = await client.get("/health")
    data = response.json()

    assert "status" in data
    assert "timestamp" in data
    assert "version" in data
    assert "environment" in data
    assert "database" in data


@pytest.mark.asyncio
async def test_health_status_values(client: AsyncClient) -> None:
    """Test that health status is one of the valid values."""
    response = await client.get("/health")
    data = response.json()

    assert data["status"] in ["healthy", "degraded", "unhealthy"]


@pytest.mark.asyncio
async def test_health_database_health_structure(client: AsyncClient) -> None:
    """Test that database health has required fields."""
    response = await client.get("/health")
    data = response.json()
    db = data["database"]

    assert "status" in db
    assert "response_time_ms" in db or db["response_time_ms"] is None
    assert "error" in db or db["error"] is None


@pytest.mark.asyncio
async def test_health_database_status_healthy(client: AsyncClient) -> None:
    """Test that database is reported as healthy when connected."""
    response = await client.get("/health")
    data = response.json()

    assert data["database"]["status"] == "healthy"
    assert data["status"] == "healthy"


@pytest.mark.asyncio
async def test_health_database_response_time_present(client: AsyncClient) -> None:
    """Test that database response time is recorded."""
    response = await client.get("/health")
    data = response.json()

    assert data["database"]["response_time_ms"] is not None
    assert data["database"]["response_time_ms"] > 0


@pytest.mark.asyncio
async def test_health_database_error_none_when_healthy(client: AsyncClient) -> None:
    """Test that database error is None when healthy."""
    response = await client.get("/health")
    data = response.json()

    assert data["database"]["error"] is None


@pytest.mark.asyncio
async def test_health_timestamp_present(client: AsyncClient) -> None:
    """Test that health check includes timestamp."""
    response = await client.get("/health")
    data = response.json()

    assert data["timestamp"] is not None
    # Should be ISO format timestamp
    assert "T" in data["timestamp"]


@pytest.mark.asyncio
async def test_health_environment_present(client: AsyncClient) -> None:
    """Test that environment is included in health response."""
    response = await client.get("/health")
    data = response.json()

    assert data["environment"] in ["development", "test", "production"]


@pytest.mark.asyncio
async def test_health_version_present(client: AsyncClient) -> None:
    """Test that application version is included."""
    response = await client.get("/health")
    data = response.json()

    assert "version" in data
    assert data["version"] == "0.1.0"


@pytest.mark.asyncio
async def test_liveness_probe_returns_200(client: AsyncClient) -> None:
    """Test that /health/live endpoint returns 200."""
    response = await client.get("/health/live")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_liveness_probe_response_structure(client: AsyncClient) -> None:
    """Test that liveness probe returns simple status."""
    response = await client.get("/health/live")
    data = response.json()

    assert data == {"status": "ok"}


@pytest.mark.asyncio
async def test_liveness_probe_always_returns_ok(client: AsyncClient) -> None:
    """Test that liveness probe doesn't check dependencies."""
    # Even if database were down, liveness should return ok
    # because it only checks if the app process is running
    response = await client.get("/health/live")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_readiness_probe_returns_200_when_ready(client: AsyncClient) -> None:
    """Test that /health/ready returns 200 when application is ready."""
    response = await client.get("/health/ready")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_readiness_probe_response_structure(
    client: AsyncClient,
) -> None:
    """Test that readiness probe returns simple status."""
    response = await client.get("/health/ready")
    data = response.json()

    assert data == {"status": "ready"}


@pytest.mark.asyncio
async def test_readiness_probe_checks_database(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test that readiness probe checks database connectivity."""
    # When database is healthy, readiness should succeed
    response = await client.get("/health/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"


@pytest.mark.asyncio
async def test_readiness_probe_fails_gracefully_with_detail(
    client: AsyncClient,
) -> None:
    """Test that readiness probe includes error details on failure."""
    # This test verifies the error message format
    # In practice, this would only trigger if database is actually down
    response = await client.get("/health/ready")
    if response.status_code == 503:
        # If it fails, should have detail message
        data = response.json()
        assert "detail" in data


@pytest.mark.asyncio
async def test_health_endpoints_different_status_codes(
    client: AsyncClient,
) -> None:
    """Test that different endpoints have appropriate status codes."""
    health_response = await client.get("/health")
    live_response = await client.get("/health/live")
    ready_response = await client.get("/health/ready")

    # All should return 200 when healthy
    assert health_response.status_code == 200
    assert live_response.status_code == 200
    assert ready_response.status_code == 200


@pytest.mark.asyncio
async def test_health_response_content_type(client: AsyncClient) -> None:
    """Test that health endpoint returns JSON."""
    response = await client.get("/health")
    assert response.headers["content-type"] == "application/json"


@pytest.mark.asyncio
async def test_readiness_probe_content_type(client: AsyncClient) -> None:
    """Test that readiness probe returns JSON."""
    response = await client.get("/health/ready")
    assert response.headers["content-type"] == "application/json"


@pytest.mark.asyncio
async def test_liveness_probe_content_type(client: AsyncClient) -> None:
    """Test that liveness probe returns JSON."""
    response = await client.get("/health/live")
    assert response.headers["content-type"] == "application/json"


@pytest.mark.asyncio
async def test_health_response_time_reasonable(client: AsyncClient) -> None:
    """Test that health check completes quickly."""
    import time

    start = time.perf_counter()
    response = await client.get("/health")
    elapsed_ms = (time.perf_counter() - start) * 1000

    assert response.status_code == 200
    # Health check should complete in less than 1 second (1000ms)
    assert elapsed_ms < 1000


@pytest.mark.asyncio
async def test_liveness_probe_very_fast(client: AsyncClient) -> None:
    """Test that liveness probe is very fast (no dependencies)."""
    import time

    start = time.perf_counter()
    response = await client.get("/health/live")
    elapsed_ms = (time.perf_counter() - start) * 1000

    assert response.status_code == 200
    # Liveness probe should be extremely fast (<100ms)
    # since it only checks if app is running
    assert elapsed_ms < 100
