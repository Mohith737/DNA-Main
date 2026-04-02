from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any, cast

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import build_request_context, db_session, get_tenant_policy_resolver
from app.api.utils import to_model
from app.auth.models import UserPrincipal
from app.core.policy import TenantPolicyResolver
from app.core.request_context import RequestContext
from app.domains.accounts import dtos, service
from app.domains.timesheets import idempotency as idempotency_service

router = APIRouter()


async def _idempotent_mutation(
    *,
    request: Request,
    session: AsyncSession,
    context: RequestContext,
    request_hash: str,
    mutation: Callable[[], Awaitable[dict[str, Any]]],
) -> JSONResponse:
    idempotency_key = idempotency_service.require_idempotency_key(
        request.headers.get("Idempotency-Key")
    )
    start = await idempotency_service.start_request(
        session,
        context,
        method=request.method,
        route=request.url.path,
        idempotency_key=idempotency_key,
        request_hash=request_hash,
    )
    if start.replay is not None:
        return JSONResponse(status_code=start.replay.status_code, content=start.replay.body)

    try:
        response_body = await mutation()
        await idempotency_service.complete_request(
            session, record_id=start.record_id, status_code=200, body=response_body
        )
        return JSONResponse(status_code=200, content=response_body)
    except Exception:
        await session.rollback()
        await idempotency_service.abandon_request(session, record_id=start.record_id)
        raise


@router.get("/clients", response_model=dtos.ClientPageOut)
async def list_clients(
    request: Request,
    cursor: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    session: AsyncSession = Depends(db_session),
    policy_resolver: TenantPolicyResolver = Depends(get_tenant_policy_resolver),
) -> dtos.ClientPageOut:
    user = cast(UserPrincipal, request.state.user)
    context = build_request_context(request, user, session)
    return await service.list_clients(
        session,
        context,
        policy_resolver,
        dtos.ListClientsQuery(cursor=cursor, limit=limit),
    )


@router.post("/clients", response_model=dtos.ClientOut)
async def create_client(
    payload: dtos.ClientCreate,
    request: Request,
    session: AsyncSession = Depends(db_session),
    policy_resolver: TenantPolicyResolver = Depends(get_tenant_policy_resolver),
) -> JSONResponse:
    user = cast(UserPrincipal, request.state.user)
    context = build_request_context(request, user, session)

    async def _mutation() -> dict[str, Any]:
        created = await service.create_client(
            session, context, policy_resolver, payload.name, payload.is_active
        )
        return to_model(dtos.ClientOut, created).model_dump(mode="json")

    return await _idempotent_mutation(
        request=request,
        session=session,
        context=context,
        request_hash=idempotency_service.payload_hash_json(payload.model_dump(mode="json")),
        mutation=_mutation,
    )


@router.get("/clients/{client_id}", response_model=dtos.ClientOut)
async def get_client(
    client_id: int,
    request: Request,
    session: AsyncSession = Depends(db_session),
    policy_resolver: TenantPolicyResolver = Depends(get_tenant_policy_resolver),
) -> dtos.ClientOut:
    user = cast(UserPrincipal, request.state.user)
    context = build_request_context(request, user, session)
    return to_model(
        dtos.ClientOut, await service.get_client(session, context, policy_resolver, client_id)
    )


@router.patch("/clients/{client_id}", response_model=dtos.ClientOut)
async def update_client(
    client_id: int,
    payload: dtos.ClientUpdate,
    request: Request,
    session: AsyncSession = Depends(db_session),
    policy_resolver: TenantPolicyResolver = Depends(get_tenant_policy_resolver),
) -> JSONResponse:
    user = cast(UserPrincipal, request.state.user)
    context = build_request_context(request, user, session)

    async def _mutation() -> dict[str, Any]:
        updated = await service.update_client(
            session, context, policy_resolver, client_id, payload.name, payload.is_active
        )
        return to_model(dtos.ClientOut, updated).model_dump(mode="json")

    return await _idempotent_mutation(
        request=request,
        session=session,
        context=context,
        request_hash=idempotency_service.payload_hash_json(payload.model_dump(mode="json")),
        mutation=_mutation,
    )


@router.get("/projects", response_model=dtos.ProjectPageOut)
async def list_projects(
    request: Request,
    client_id: int | None = Query(default=None),
    cursor: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    session: AsyncSession = Depends(db_session),
    policy_resolver: TenantPolicyResolver = Depends(get_tenant_policy_resolver),
) -> dtos.ProjectPageOut:
    user = cast(UserPrincipal, request.state.user)
    context = build_request_context(request, user, session)
    return await service.list_projects(
        session,
        context,
        policy_resolver,
        dtos.ListProjectsQuery(client_id=client_id, cursor=cursor, limit=limit),
    )


@router.post("/projects", response_model=dtos.ProjectOut)
async def create_project(
    payload: dtos.ProjectCreate,
    request: Request,
    session: AsyncSession = Depends(db_session),
    policy_resolver: TenantPolicyResolver = Depends(get_tenant_policy_resolver),
) -> JSONResponse:
    user = cast(UserPrincipal, request.state.user)
    context = build_request_context(request, user, session)

    async def _mutation() -> dict[str, Any]:
        created = await service.create_project(
            session, context, policy_resolver, payload.client_id, payload.name, payload.is_active
        )
        return to_model(dtos.ProjectOut, created).model_dump(mode="json")

    return await _idempotent_mutation(
        request=request,
        session=session,
        context=context,
        request_hash=idempotency_service.payload_hash_json(payload.model_dump(mode="json")),
        mutation=_mutation,
    )


@router.get("/projects/{project_id}", response_model=dtos.ProjectOut)
async def get_project(
    project_id: int,
    request: Request,
    session: AsyncSession = Depends(db_session),
    policy_resolver: TenantPolicyResolver = Depends(get_tenant_policy_resolver),
) -> dtos.ProjectOut:
    user = cast(UserPrincipal, request.state.user)
    context = build_request_context(request, user, session)
    return to_model(
        dtos.ProjectOut, await service.get_project(session, context, policy_resolver, project_id)
    )


@router.patch("/projects/{project_id}", response_model=dtos.ProjectOut)
async def update_project(
    project_id: int,
    payload: dtos.ProjectUpdate,
    request: Request,
    session: AsyncSession = Depends(db_session),
    policy_resolver: TenantPolicyResolver = Depends(get_tenant_policy_resolver),
) -> JSONResponse:
    user = cast(UserPrincipal, request.state.user)
    context = build_request_context(request, user, session)

    async def _mutation() -> dict[str, Any]:
        updated = await service.update_project(
            session, context, policy_resolver, project_id, payload.name, payload.is_active
        )
        return to_model(dtos.ProjectOut, updated).model_dump(mode="json")

    return await _idempotent_mutation(
        request=request,
        session=session,
        context=context,
        request_hash=idempotency_service.payload_hash_json(payload.model_dump(mode="json")),
        mutation=_mutation,
    )


@router.get("/business-units", response_model=dtos.BusinessUnitPageOut)
async def list_business_units(
    request: Request,
    client_id: int | None = Query(default=None),
    cursor: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    session: AsyncSession = Depends(db_session),
    policy_resolver: TenantPolicyResolver = Depends(get_tenant_policy_resolver),
) -> dtos.BusinessUnitPageOut:
    user = cast(UserPrincipal, request.state.user)
    context = build_request_context(request, user, session)
    return await service.list_business_units(
        session,
        context,
        policy_resolver,
        dtos.ListBusinessUnitsQuery(client_id=client_id, cursor=cursor, limit=limit),
    )


@router.post("/business-units", response_model=dtos.BusinessUnitOut)
async def create_business_unit(
    payload: dtos.BusinessUnitCreate,
    request: Request,
    session: AsyncSession = Depends(db_session),
    policy_resolver: TenantPolicyResolver = Depends(get_tenant_policy_resolver),
) -> JSONResponse:
    user = cast(UserPrincipal, request.state.user)
    context = build_request_context(request, user, session)

    async def _mutation() -> dict[str, Any]:
        created = await service.create_business_unit(
            session,
            context,
            policy_resolver,
            payload.client_id,
            payload.name,
            payload.description,
            payload.is_active,
        )
        return to_model(dtos.BusinessUnitOut, created).model_dump(mode="json")

    return await _idempotent_mutation(
        request=request,
        session=session,
        context=context,
        request_hash=idempotency_service.payload_hash_json(payload.model_dump(mode="json")),
        mutation=_mutation,
    )


@router.get("/business-units/{business_unit_id}", response_model=dtos.BusinessUnitOut)
async def get_business_unit(
    business_unit_id: int,
    request: Request,
    session: AsyncSession = Depends(db_session),
    policy_resolver: TenantPolicyResolver = Depends(get_tenant_policy_resolver),
) -> dtos.BusinessUnitOut:
    user = cast(UserPrincipal, request.state.user)
    context = build_request_context(request, user, session)
    return to_model(
        dtos.BusinessUnitOut,
        await service.get_business_unit(session, context, policy_resolver, business_unit_id),
    )


@router.patch("/business-units/{business_unit_id}", response_model=dtos.BusinessUnitOut)
async def update_business_unit(
    business_unit_id: int,
    payload: dtos.BusinessUnitUpdate,
    request: Request,
    session: AsyncSession = Depends(db_session),
    policy_resolver: TenantPolicyResolver = Depends(get_tenant_policy_resolver),
) -> JSONResponse:
    user = cast(UserPrincipal, request.state.user)
    context = build_request_context(request, user, session)

    async def _mutation() -> dict[str, Any]:
        updated = await service.update_business_unit(
            session,
            context,
            policy_resolver,
            business_unit_id,
            payload.name,
            payload.description,
            payload.is_active,
        )
        return to_model(dtos.BusinessUnitOut, updated).model_dump(mode="json")

    return await _idempotent_mutation(
        request=request,
        session=session,
        context=context,
        request_hash=idempotency_service.payload_hash_json(payload.model_dump(mode="json")),
        mutation=_mutation,
    )
