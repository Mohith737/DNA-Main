from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, NotFoundError
from app.core.observability import increment
from app.core.policy import (
    ActionAuthorizationRequest,
    PolicyEngine,
    ReadManyAuthorizationRequest,
    ReadOneAuthorizationRequest,
    TenantPolicyResolver,
)
from app.core.request_context import RequestContext
from app.core.utils import require_found
from app.domains.accounts import dtos
from app.domains.accounts.models import BusinessUnit, Client, Project


def _resolve_policy_engine(
    resolver: TenantPolicyResolver, context: RequestContext, session: AsyncSession
) -> PolicyEngine:
    if context.session is not session:
        increment("request_context_mismatch_total")
        raise AppError(
            "Request context session mismatch",
            code="invalid_request_context",
            status_code=403,
        )
    engine = resolver.resolve(context.tenant_id)
    if engine is None:
        increment("policy_unresolved_tenant_total")
        raise AppError(
            "Tenant policy could not be resolved",
            code="policy_engine_unresolved_tenant",
            status_code=403,
        )
    return engine


def _raise_policy_denied(reason_code: str) -> None:
    increment("policy_denied_total")
    raise AppError(
        f"Access denied by policy ({reason_code})",
        code="policy_denied",
        status_code=403,
    )


async def list_clients(
    session: AsyncSession,
    context: RequestContext,
    policy_resolver: TenantPolicyResolver,
    query: dtos.ListClientsQuery,
) -> dtos.ClientPageOut:
    policy_engine = _resolve_policy_engine(policy_resolver, context, session)
    decision = policy_engine.authorize_read_many(
        ReadManyAuthorizationRequest(
            actor_user_id=context.actor_user_id,
            tenant_id=context.tenant_id,
            resource_type="accounts_client",
            facts={},
        ),
        context,
    )
    if not decision.allowed:
        _raise_policy_denied(decision.reason_code)

    stmt = select(Client).where(Client.tenant_id == context.tenant_id)
    cursor_payload = dtos.decode_cursor(query.cursor)
    if cursor_payload is not None:
        stmt = stmt.where(Client.id > int(cursor_payload["id"]))
    rows = (
        (await session.execute(stmt.order_by(Client.id.asc()).limit(query.limit + 1)))
        .scalars()
        .all()
    )
    page_rows = rows[: query.limit]
    next_cursor = None
    if len(rows) > query.limit:
        next_cursor = dtos.encode_cursor({"id": page_rows[-1].id})
    return dtos.ClientPageOut(
        items=[dtos.ClientOut.model_validate(row) for row in page_rows],
        next_cursor=next_cursor,
    )


async def get_client(
    session: AsyncSession,
    context: RequestContext,
    policy_resolver: TenantPolicyResolver,
    client_id: int,
) -> Client:
    client = await session.get(Client, client_id)
    if client is None or client.tenant_id != context.tenant_id:
        raise NotFoundError("Client not found")
    policy_engine = _resolve_policy_engine(policy_resolver, context, session)
    decision = policy_engine.authorize_read_one(
        ReadOneAuthorizationRequest(
            actor_user_id=context.actor_user_id,
            tenant_id=context.tenant_id,
            resource_type="accounts_client",
            resource_id=str(client_id),
            facts={},
        ),
        context,
    )
    if not decision.allowed:
        _raise_policy_denied(decision.reason_code)
    return require_found(client, "Client not found")


async def create_client(
    session: AsyncSession,
    context: RequestContext,
    policy_resolver: TenantPolicyResolver,
    name: str,
    is_active: bool,
) -> Client:
    policy_engine = _resolve_policy_engine(policy_resolver, context, session)
    decision = policy_engine.authorize_action(
        ActionAuthorizationRequest(
            actor_user_id=context.actor_user_id,
            tenant_id=context.tenant_id,
            action="accounts_client.create",
            resource_type="accounts_client",
            facts={"name": name, "is_active": is_active},
        ),
        context,
    )
    if not decision.allowed:
        _raise_policy_denied(decision.reason_code)

    client = Client(tenant_id=context.tenant_id, name=name, is_active=is_active)
    session.add(client)
    await session.commit()
    await session.refresh(client)
    return client


async def update_client(
    session: AsyncSession,
    context: RequestContext,
    policy_resolver: TenantPolicyResolver,
    client_id: int,
    name: str | None,
    is_active: bool | None,
) -> Client:
    client = await get_client(session, context, policy_resolver, client_id)
    policy_engine = _resolve_policy_engine(policy_resolver, context, session)
    decision = policy_engine.authorize_action(
        ActionAuthorizationRequest(
            actor_user_id=context.actor_user_id,
            tenant_id=context.tenant_id,
            action="accounts_client.update",
            resource_type="accounts_client",
            resource_id=str(client_id),
            facts={},
        ),
        context,
    )
    if not decision.allowed:
        _raise_policy_denied(decision.reason_code)

    if name is not None:
        client.name = name
    if is_active is not None:
        client.is_active = is_active
    await session.commit()
    await session.refresh(client)
    return client


async def list_projects(
    session: AsyncSession,
    context: RequestContext,
    policy_resolver: TenantPolicyResolver,
    query: dtos.ListProjectsQuery,
) -> dtos.ProjectPageOut:
    policy_engine = _resolve_policy_engine(policy_resolver, context, session)
    decision = policy_engine.authorize_read_many(
        ReadManyAuthorizationRequest(
            actor_user_id=context.actor_user_id,
            tenant_id=context.tenant_id,
            resource_type="accounts_project",
            facts={"client_id": query.client_id},
        ),
        context,
    )
    if not decision.allowed:
        _raise_policy_denied(decision.reason_code)

    stmt = select(Project).where(Project.tenant_id == context.tenant_id)
    if query.client_id is not None:
        stmt = stmt.where(Project.client_id == query.client_id)
    cursor_payload = dtos.decode_cursor(query.cursor)
    if cursor_payload is not None:
        stmt = stmt.where(Project.id > int(cursor_payload["id"]))
    rows = (
        (await session.execute(stmt.order_by(Project.id.asc()).limit(query.limit + 1)))
        .scalars()
        .all()
    )
    page_rows = rows[: query.limit]
    next_cursor = None
    if len(rows) > query.limit:
        next_cursor = dtos.encode_cursor({"id": page_rows[-1].id})
    return dtos.ProjectPageOut(
        items=[dtos.ProjectOut.model_validate(row) for row in page_rows],
        next_cursor=next_cursor,
    )


async def get_project(
    session: AsyncSession,
    context: RequestContext,
    policy_resolver: TenantPolicyResolver,
    project_id: int,
) -> Project:
    project = await session.get(Project, project_id)
    if project is None or project.tenant_id != context.tenant_id:
        raise NotFoundError("Project not found")
    policy_engine = _resolve_policy_engine(policy_resolver, context, session)
    decision = policy_engine.authorize_read_one(
        ReadOneAuthorizationRequest(
            actor_user_id=context.actor_user_id,
            tenant_id=context.tenant_id,
            resource_type="accounts_project",
            resource_id=str(project_id),
            facts={"client_id": project.client_id},
        ),
        context,
    )
    if not decision.allowed:
        _raise_policy_denied(decision.reason_code)
    return require_found(project, "Project not found")


async def create_project(
    session: AsyncSession,
    context: RequestContext,
    policy_resolver: TenantPolicyResolver,
    client_id: int,
    name: str,
    is_active: bool,
) -> Project:
    policy_engine = _resolve_policy_engine(policy_resolver, context, session)
    decision = policy_engine.authorize_action(
        ActionAuthorizationRequest(
            actor_user_id=context.actor_user_id,
            tenant_id=context.tenant_id,
            action="accounts_project.create",
            resource_type="accounts_project",
            facts={"client_id": client_id, "name": name, "is_active": is_active},
        ),
        context,
    )
    if not decision.allowed:
        _raise_policy_denied(decision.reason_code)

    _ = await get_client(session, context, policy_resolver, client_id)
    project = Project(
        tenant_id=context.tenant_id,
        client_id=client_id,
        name=name,
        is_active=is_active,
    )
    session.add(project)
    await session.commit()
    await session.refresh(project)
    return project


async def update_project(
    session: AsyncSession,
    context: RequestContext,
    policy_resolver: TenantPolicyResolver,
    project_id: int,
    name: str | None,
    is_active: bool | None,
) -> Project:
    project = await get_project(session, context, policy_resolver, project_id)
    policy_engine = _resolve_policy_engine(policy_resolver, context, session)
    decision = policy_engine.authorize_action(
        ActionAuthorizationRequest(
            actor_user_id=context.actor_user_id,
            tenant_id=context.tenant_id,
            action="accounts_project.update",
            resource_type="accounts_project",
            resource_id=str(project_id),
            facts={"client_id": project.client_id},
        ),
        context,
    )
    if not decision.allowed:
        _raise_policy_denied(decision.reason_code)

    if name is not None:
        project.name = name
    if is_active is not None:
        project.is_active = is_active
    await session.commit()
    await session.refresh(project)
    return project


async def list_business_units(
    session: AsyncSession,
    context: RequestContext,
    policy_resolver: TenantPolicyResolver,
    query: dtos.ListBusinessUnitsQuery,
) -> dtos.BusinessUnitPageOut:
    policy_engine = _resolve_policy_engine(policy_resolver, context, session)
    decision = policy_engine.authorize_read_many(
        ReadManyAuthorizationRequest(
            actor_user_id=context.actor_user_id,
            tenant_id=context.tenant_id,
            resource_type="accounts_business_unit",
            facts={"client_id": query.client_id},
        ),
        context,
    )
    if not decision.allowed:
        _raise_policy_denied(decision.reason_code)

    stmt = select(BusinessUnit).where(BusinessUnit.tenant_id == context.tenant_id)
    if query.client_id is not None:
        stmt = stmt.where(BusinessUnit.client_id == query.client_id)
    cursor_payload = dtos.decode_cursor(query.cursor)
    if cursor_payload is not None:
        stmt = stmt.where(BusinessUnit.id > int(cursor_payload["id"]))
    rows = (
        (await session.execute(stmt.order_by(BusinessUnit.id.asc()).limit(query.limit + 1)))
        .scalars()
        .all()
    )
    page_rows = rows[: query.limit]
    next_cursor = None
    if len(rows) > query.limit:
        next_cursor = dtos.encode_cursor({"id": page_rows[-1].id})
    return dtos.BusinessUnitPageOut(
        items=[dtos.BusinessUnitOut.model_validate(row) for row in page_rows],
        next_cursor=next_cursor,
    )


async def get_business_unit(
    session: AsyncSession,
    context: RequestContext,
    policy_resolver: TenantPolicyResolver,
    business_unit_id: int,
) -> BusinessUnit:
    business_unit = await session.get(BusinessUnit, business_unit_id)
    if business_unit is None or business_unit.tenant_id != context.tenant_id:
        raise NotFoundError("Business unit not found")
    policy_engine = _resolve_policy_engine(policy_resolver, context, session)
    decision = policy_engine.authorize_read_one(
        ReadOneAuthorizationRequest(
            actor_user_id=context.actor_user_id,
            tenant_id=context.tenant_id,
            resource_type="accounts_business_unit",
            resource_id=str(business_unit_id),
            facts={"client_id": business_unit.client_id},
        ),
        context,
    )
    if not decision.allowed:
        _raise_policy_denied(decision.reason_code)
    return business_unit


async def create_business_unit(
    session: AsyncSession,
    context: RequestContext,
    policy_resolver: TenantPolicyResolver,
    client_id: int,
    name: str,
    description: str | None,
    is_active: bool,
) -> BusinessUnit:
    policy_engine = _resolve_policy_engine(policy_resolver, context, session)
    decision = policy_engine.authorize_action(
        ActionAuthorizationRequest(
            actor_user_id=context.actor_user_id,
            tenant_id=context.tenant_id,
            action="accounts_business_unit.create",
            resource_type="accounts_business_unit",
            facts={
                "client_id": client_id,
                "name": name,
                "description": description,
                "is_active": is_active,
            },
        ),
        context,
    )
    if not decision.allowed:
        _raise_policy_denied(decision.reason_code)

    _ = await get_client(session, context, policy_resolver, client_id)
    business_unit = BusinessUnit(
        tenant_id=context.tenant_id,
        client_id=client_id,
        name=name,
        description=description,
        is_active=is_active,
    )
    session.add(business_unit)
    await session.commit()
    await session.refresh(business_unit)
    return business_unit


async def update_business_unit(
    session: AsyncSession,
    context: RequestContext,
    policy_resolver: TenantPolicyResolver,
    business_unit_id: int,
    name: str | None,
    description: str | None,
    is_active: bool | None,
) -> BusinessUnit:
    business_unit = await get_business_unit(session, context, policy_resolver, business_unit_id)
    policy_engine = _resolve_policy_engine(policy_resolver, context, session)
    decision = policy_engine.authorize_action(
        ActionAuthorizationRequest(
            actor_user_id=context.actor_user_id,
            tenant_id=context.tenant_id,
            action="accounts_business_unit.update",
            resource_type="accounts_business_unit",
            resource_id=str(business_unit_id),
            facts={"client_id": business_unit.client_id},
        ),
        context,
    )
    if not decision.allowed:
        _raise_policy_denied(decision.reason_code)

    if name is not None:
        business_unit.name = name
    if description is not None:
        business_unit.description = description
    if is_active is not None:
        business_unit.is_active = is_active
    await session.commit()
    await session.refresh(business_unit)
    return business_unit
