from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import date
from typing import Any, cast

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import build_request_context, db_session, get_tenant_policy_resolver
from app.api.utils import to_model, to_models
from app.auth.models import UserPrincipal
from app.core.policy import TenantPolicyResolver
from app.core.request_context import RequestContext
from app.domains.timesheets import commands as timesheet_commands
from app.domains.timesheets import dtos
from app.domains.timesheets import idempotency as idempotency_service
from app.domains.timesheets import queries as timesheet_queries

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


@router.get("/entries", response_model=list[dtos.TimesheetEntryOut])
async def list_entries(
    request: Request,
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    session: AsyncSession = Depends(db_session),
    policy_resolver: TenantPolicyResolver = Depends(get_tenant_policy_resolver),
) -> list[dtos.TimesheetEntryOut]:
    user = cast(UserPrincipal, request.state.user)
    context = build_request_context(request, user, session)
    entries = await timesheet_queries.list_entries(
        session,
        context,
        policy_resolver,
        dtos.ListEntriesQuery(user_id=user.id, from_date=from_date, to_date=to_date),
    )
    return to_models(dtos.TimesheetEntryOut, entries)


@router.post("/entries", response_model=dtos.TimesheetEntryOut)
async def create_entry(
    payload: dtos.TimesheetEntryCreate,
    request: Request,
    session: AsyncSession = Depends(db_session),
    policy_resolver: TenantPolicyResolver = Depends(get_tenant_policy_resolver),
) -> JSONResponse:
    user = cast(UserPrincipal, request.state.user)
    context = build_request_context(request, user, session)

    async def _mutation() -> dict[str, Any]:
        entry = await timesheet_commands.create_entry(
            session,
            context,
            policy_resolver,
            dtos.CreateEntryCommand(
                user_id=user.id,
                project_id=payload.project_id,
                work_date=payload.work_date,
                minutes=payload.minutes,
                description=payload.description,
            ),
        )
        return to_model(dtos.TimesheetEntryOut, entry).model_dump(mode="json")

    return await _idempotent_mutation(
        request=request,
        session=session,
        context=context,
        request_hash=idempotency_service.payload_hash_json(payload.model_dump(mode="json")),
        mutation=_mutation,
    )


@router.get("/entries/{entry_id}", response_model=dtos.TimesheetEntryOut)
async def get_entry(
    entry_id: int,
    request: Request,
    session: AsyncSession = Depends(db_session),
    policy_resolver: TenantPolicyResolver = Depends(get_tenant_policy_resolver),
) -> dtos.TimesheetEntryOut:
    user = cast(UserPrincipal, request.state.user)
    context = build_request_context(request, user, session)
    entry = await timesheet_queries.get_entry(
        session,
        context,
        policy_resolver,
        dtos.GetEntryQuery(user_id=user.id, entry_id=entry_id),
    )
    return to_model(dtos.TimesheetEntryOut, entry)


@router.patch("/entries/{entry_id}", response_model=dtos.TimesheetEntryOut)
async def update_entry(
    entry_id: int,
    payload: dtos.TimesheetEntryUpdate,
    request: Request,
    session: AsyncSession = Depends(db_session),
    policy_resolver: TenantPolicyResolver = Depends(get_tenant_policy_resolver),
) -> JSONResponse:
    user = cast(UserPrincipal, request.state.user)
    context = build_request_context(request, user, session)

    async def _mutation() -> dict[str, Any]:
        entry = await timesheet_commands.update_entry(
            session,
            context,
            policy_resolver,
            dtos.UpdateEntryCommand(
                user_id=user.id,
                entry_id=entry_id,
                minutes=payload.minutes,
                description=payload.description,
            ),
        )
        return to_model(dtos.TimesheetEntryOut, entry).model_dump(mode="json")

    return await _idempotent_mutation(
        request=request,
        session=session,
        context=context,
        request_hash=idempotency_service.payload_hash_json(payload.model_dump(mode="json")),
        mutation=_mutation,
    )


@router.delete("/entries/{entry_id}")
async def delete_entry(
    entry_id: int,
    request: Request,
    session: AsyncSession = Depends(db_session),
    policy_resolver: TenantPolicyResolver = Depends(get_tenant_policy_resolver),
) -> JSONResponse:
    user = cast(UserPrincipal, request.state.user)
    context = build_request_context(request, user, session)

    async def _mutation() -> dict[str, str]:
        await timesheet_commands.delete_entry(
            session,
            context,
            policy_resolver,
            dtos.DeleteEntryCommand(user_id=user.id, entry_id=entry_id),
        )
        return {"status": "deleted"}

    return await _idempotent_mutation(
        request=request,
        session=session,
        context=context,
        request_hash=idempotency_service.payload_hash_json({}),
        mutation=_mutation,
    )


@router.get("/weeks", response_model=list[dtos.TimesheetWeekOut])
async def list_weeks(
    request: Request,
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    session: AsyncSession = Depends(db_session),
    policy_resolver: TenantPolicyResolver = Depends(get_tenant_policy_resolver),
) -> list[dtos.TimesheetWeekOut]:
    user = cast(UserPrincipal, request.state.user)
    context = build_request_context(request, user, session)
    weeks = await timesheet_queries.list_weeks(
        session,
        context,
        policy_resolver,
        dtos.ListWeeksQuery(user_id=user.id, from_date=from_date, to_date=to_date),
    )
    return to_models(dtos.TimesheetWeekOut, weeks)


@router.post("/weeks/{week_start}/submit", response_model=dtos.TimesheetWeekOut)
async def submit_week(
    week_start: date,
    request: Request,
    session: AsyncSession = Depends(db_session),
    policy_resolver: TenantPolicyResolver = Depends(get_tenant_policy_resolver),
) -> JSONResponse:
    user = cast(UserPrincipal, request.state.user)
    context = build_request_context(request, user, session)

    async def _mutation() -> dict[str, Any]:
        week = await timesheet_commands.submit_week(
            session,
            context,
            policy_resolver,
            dtos.WeekTransitionCommand(user_id=user.id, week_start=week_start),
        )
        return to_model(dtos.TimesheetWeekOut, week).model_dump(mode="json")

    return await _idempotent_mutation(
        request=request,
        session=session,
        context=context,
        request_hash=idempotency_service.payload_hash_json({}),
        mutation=_mutation,
    )


@router.post("/weeks/{week_start}/approve", response_model=dtos.TimesheetWeekOut)
async def approve_week(
    week_start: date,
    request: Request,
    session: AsyncSession = Depends(db_session),
    policy_resolver: TenantPolicyResolver = Depends(get_tenant_policy_resolver),
) -> JSONResponse:
    user = cast(UserPrincipal, request.state.user)
    context = build_request_context(request, user, session)

    async def _mutation() -> dict[str, Any]:
        week = await timesheet_commands.approve_week(
            session,
            context,
            policy_resolver,
            dtos.WeekTransitionCommand(user_id=user.id, week_start=week_start),
        )
        return to_model(dtos.TimesheetWeekOut, week).model_dump(mode="json")

    return await _idempotent_mutation(
        request=request,
        session=session,
        context=context,
        request_hash=idempotency_service.payload_hash_json({}),
        mutation=_mutation,
    )


@router.post("/weeks/{week_start}/reject", response_model=dtos.TimesheetWeekOut)
async def reject_week(
    week_start: date,
    payload: dtos.WeekTransitionPayload,
    request: Request,
    session: AsyncSession = Depends(db_session),
    policy_resolver: TenantPolicyResolver = Depends(get_tenant_policy_resolver),
) -> JSONResponse:
    user = cast(UserPrincipal, request.state.user)
    context = build_request_context(request, user, session)

    async def _mutation() -> dict[str, Any]:
        _ = payload
        week = await timesheet_commands.reject_week(
            session,
            context,
            policy_resolver,
            dtos.WeekTransitionCommand(user_id=user.id, week_start=week_start),
        )
        return to_model(dtos.TimesheetWeekOut, week).model_dump(mode="json")

    return await _idempotent_mutation(
        request=request,
        session=session,
        context=context,
        request_hash=idempotency_service.payload_hash_json(payload.model_dump(mode="json")),
        mutation=_mutation,
    )


@router.post("/weeks/{week_start}/reopen", response_model=dtos.TimesheetWeekOut)
async def reopen_week(
    week_start: date,
    payload: dtos.WeekTransitionPayload,
    request: Request,
    session: AsyncSession = Depends(db_session),
    policy_resolver: TenantPolicyResolver = Depends(get_tenant_policy_resolver),
) -> JSONResponse:
    user = cast(UserPrincipal, request.state.user)
    context = build_request_context(request, user, session)

    async def _mutation() -> dict[str, Any]:
        _ = payload
        week = await timesheet_commands.reopen_week(
            session,
            context,
            policy_resolver,
            dtos.WeekTransitionCommand(user_id=user.id, week_start=week_start),
        )
        return to_model(dtos.TimesheetWeekOut, week).model_dump(mode="json")

    return await _idempotent_mutation(
        request=request,
        session=session,
        context=context,
        request_hash=idempotency_service.payload_hash_json(payload.model_dump(mode="json")),
        mutation=_mutation,
    )
