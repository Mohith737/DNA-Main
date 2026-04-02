from __future__ import annotations

from collections.abc import AsyncGenerator
from functools import lru_cache
from uuid import uuid4

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.requests import Request

from app.auth.models import UserPrincipal
from app.core.exceptions import AppError
from app.core.policy import (
    AllowAllPolicyEngine,
    ConfigBackedTenantPolicyResolver,
    StaticTenantConfigService,
    TenantConfig,
    TenantPolicyConfig,
    TenantPolicyResolver,
)
from app.core.request_context import RequestContext
from app.db.session import get_db_session
from app.db.tenant_scope import set_session_tenant


async def db_session(
    request: Request, session: AsyncSession = Depends(get_db_session)
) -> AsyncGenerator[AsyncSession, None]:
    set_session_tenant(session, request.headers.get("X-Tenant-Id"))
    try:
        yield session
    finally:
        set_session_tenant(session, None)


def build_request_context(
    request: Request, user: UserPrincipal, session: AsyncSession | None = None
) -> RequestContext:
    tenant_id = request.headers.get("X-Tenant-Id")
    if tenant_id is None or not tenant_id.strip():
        raise AppError("Missing tenant context", code="missing_tenant_context", status_code=400)

    correlation_id = request.headers.get("X-Correlation-Id")
    if correlation_id is None or not correlation_id.strip():
        correlation_id = str(uuid4())

    return RequestContext(
        tenant_id=tenant_id.strip(),
        correlation_id=correlation_id.strip(),
        actor_user_id=user.id,
        subject=user.email,
        source_ip=getattr(getattr(request, "client", None), "host", None),
        session=session,
    )


@lru_cache
def _tenant_config_service() -> StaticTenantConfigService:
    default_config = TenantConfig(policy=TenantPolicyConfig(policy_engine="allow_all"))
    overrides = {
        "tenant-test": TenantConfig(policy=TenantPolicyConfig(policy_engine="allow_all")),
    }
    return StaticTenantConfigService(default_config=default_config, overrides=overrides)


@lru_cache
def get_tenant_policy_resolver() -> TenantPolicyResolver:
    engines = {"allow_all": AllowAllPolicyEngine()}
    return ConfigBackedTenantPolicyResolver(_tenant_config_service(), engines)
