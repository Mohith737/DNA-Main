"""
Health check endpoints for monitoring application and infrastructure.

This module demonstrates health check best practices for interns:
- Comprehensive health checks with component status
- Kubernetes liveness and readiness probes
- Database connectivity verification
- Performance monitoring (response times)

Endpoints:
- /health - Full health check with detailed component status
- /health/live - Kubernetes liveness probe (is app running?)
- /health/ready - Kubernetes readiness probe (is app ready for traffic?)
"""

from __future__ import annotations

import time
from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session
from app.core.config import get_settings

router = APIRouter()


class DatabaseHealth(BaseModel):
    """Database connectivity and performance health details."""

    status: Literal["healthy", "unhealthy"] = Field(description="Database connection status")
    response_time_ms: float | None = Field(
        default=None,
        description="Database query response time in milliseconds",
    )
    error: str | None = Field(
        default=None,
        description="Error message if database check failed",
    )


class HealthResponse(BaseModel):
    """
    Application health check response.

    Returns overall status and component-level details.
    Used by load balancers, monitoring systems, and ops teams.

    Status levels:
    - healthy: All systems operational
    - degraded: Some non-critical components failing (not used in current implementation)
    - unhealthy: Critical components failing
    """

    status: Literal["healthy", "degraded", "unhealthy"] = Field(
        description="Overall application health status"
    )
    timestamp: datetime = Field(description="Time of health check")
    version: str = Field(default="0.1.0", description="Application version")
    environment: str = Field(description="Deployment environment (dev/test/production)")
    database: DatabaseHealth = Field(description="Database health details")


async def check_database_health(session: AsyncSession) -> DatabaseHealth:
    """
    Check database connectivity and performance.

    Executes a simple query to verify:
    - Connection is established and not stale
    - Database is responsive
    - Query execution time is reasonable

    This is a lightweight check suitable for health endpoints.
    For more detailed diagnostics, query the database schema or run specific queries.

    Args:
        session: AsyncSession for database operations

    Returns:
        DatabaseHealth with status and timing information
    """
    try:
        start = time.perf_counter()
        await session.execute(text("SELECT 1"))
        elapsed_ms = (time.perf_counter() - start) * 1000

        return DatabaseHealth(status="healthy", response_time_ms=round(elapsed_ms, 2))
    except Exception as e:
        return DatabaseHealth(status="unhealthy", error=str(e))


@router.get("/health", response_model=HealthResponse)
async def health(session: AsyncSession = Depends(db_session)) -> HealthResponse:
    """
    Comprehensive health check endpoint.

    Returns overall application status and component-level details.
    Useful for monitoring dashboards, alerting systems, and manual inspection.

    Status determination:
    - If database is unhealthy: overall status is 'unhealthy'
    - Otherwise: overall status is 'healthy'

    Returns:
        HealthResponse with full details including database status,
        application version, environment, and timestamp.
    """
    settings = get_settings()
    db_health = await check_database_health(session)

    # Determine overall status based on component health
    overall_status: Literal["healthy", "degraded", "unhealthy"]
    if db_health.status == "unhealthy":
        overall_status = "unhealthy"
    else:
        overall_status = "healthy"

    return HealthResponse(
        status=overall_status,
        timestamp=datetime.now(UTC),
        environment=settings.env,
        database=db_health,
    )


@router.get("/health/live")
async def liveness() -> dict[str, str]:
    """
    Kubernetes liveness probe endpoint.

    Returns HTTP 200 if application process is running.
    Does not check external dependencies.

    Use case: Container orchestration systems (Kubernetes, Docker Swarm)
    - Determines if container should be restarted
    - If this endpoint fails: container is killed and restarted
    - Should be cheap to call and fast to respond

    Returns:
        {"status": "ok"} with HTTP 200

    Raises:
        HTTPException: Only if the application is truly broken (rare)
    """
    return {"status": "ok"}


@router.get("/health/ready")
async def readiness(session: AsyncSession = Depends(db_session)) -> dict[str, str]:
    """
    Kubernetes readiness probe endpoint.

    Returns HTTP 200 if application is ready to serve traffic.
    Checks critical dependencies like database connectivity.

    Use case: Container orchestration and load balancers
    - Determines if traffic should be routed to this instance
    - If this endpoint fails: traffic is removed but container keeps running
    - Instance will be retested later and re-added when ready

    HTTP 503 (Service Unavailable) means:
    - Application is running but temporarily unable to serve requests
    - Load balancer should route traffic to healthy instances
    - Instance will recover and rejoin the pool automatically

    Returns:
        {"status": "ready"} with HTTP 200 if application is ready

    Raises:
        HTTPException(503): If database is unavailable (critical dependency)
    """
    db_health = await check_database_health(session)

    if db_health.status == "unhealthy":
        raise HTTPException(
            status_code=503,
            detail="Database unavailable - application not ready to serve requests",
        )

    return {"status": "ready"}
