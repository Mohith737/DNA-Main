from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import and_, select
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
from app.domains.timesheets import dtos
from app.domains.timesheets.audit import record_audit_and_outbox
from app.domains.timesheets.models import TimesheetEntry, TimesheetStatus, TimesheetWeek


def _week_start(d: date) -> date:
    return d - timedelta(days=d.weekday())


async def _get_week(
    session: AsyncSession, tenant_id: str, user_id: int, week_start: date
) -> TimesheetWeek | None:
    result = await session.execute(
        select(TimesheetWeek).where(
            and_(
                TimesheetWeek.tenant_id == tenant_id,
                TimesheetWeek.user_id == user_id,
                TimesheetWeek.week_start == week_start,
            )
        )
    )
    return result.scalar_one_or_none()


async def _ensure_week_editable(
    session: AsyncSession, tenant_id: str, user_id: int, work_date: date
) -> None:
    week = await _get_week(session, tenant_id, user_id, _week_start(work_date))
    if week and _coerce_status(week.status) in {
        TimesheetStatus.submitted,
        TimesheetStatus.approved,
    }:
        raise AppError("Week is locked for editing", code="week_locked")


def _coerce_status(status: TimesheetStatus | str) -> TimesheetStatus:
    if isinstance(status, TimesheetStatus):
        return status
    return TimesheetStatus(status)


def _allowed_week_transition(current: TimesheetStatus | str, target: TimesheetStatus) -> bool:
    current_status = _coerce_status(current)
    transitions = {
        TimesheetStatus.draft: {TimesheetStatus.submitted},
        TimesheetStatus.submitted: {TimesheetStatus.approved, TimesheetStatus.rejected},
        TimesheetStatus.rejected: {TimesheetStatus.submitted},
        TimesheetStatus.approved: {TimesheetStatus.reopened},
        TimesheetStatus.reopened: {TimesheetStatus.submitted},
    }
    return target in transitions.get(current_status, set())


def _assert_transition(current: TimesheetStatus | str, target: TimesheetStatus) -> None:
    current_status = _coerce_status(current)
    if not _allowed_week_transition(current_status, target):
        raise AppError(
            f"Invalid week transition from {current_status.value} to {target.value}",
            code="invalid_week_transition",
            status_code=409,
        )


async def _assert_week_has_entries(
    session: AsyncSession, tenant_id: str, user_id: int, week_start: date
) -> None:
    week_end = week_start + timedelta(days=6)
    result = await session.execute(
        select(TimesheetEntry.id).where(
            and_(
                TimesheetEntry.tenant_id == tenant_id,
                TimesheetEntry.user_id == user_id,
                TimesheetEntry.work_date >= week_start,
                TimesheetEntry.work_date <= week_end,
            )
        )
    )
    if result.first() is None:
        raise AppError(
            "Cannot submit a week without entries",
            code="week_requires_entries",
            status_code=400,
        )


def _require_context(context: RequestContext, user_id: int) -> None:
    if context.actor_user_id != user_id:
        raise AppError(
            "Request context actor mismatch",
            code="invalid_request_context",
            status_code=403,
        )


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


async def list_entries(
    session: AsyncSession,
    context: RequestContext,
    policy_resolver: TenantPolicyResolver,
    query: dtos.ListEntriesQuery,
) -> list[TimesheetEntry]:
    user_id = query.user_id
    from_date = query.from_date
    to_date = query.to_date
    _require_context(context, user_id)
    policy_engine = _resolve_policy_engine(policy_resolver, context, session)
    decision = policy_engine.authorize_read_many(
        ReadManyAuthorizationRequest(
            actor_user_id=context.actor_user_id,
            tenant_id=context.tenant_id,
            resource_type="timesheet_entry",
            facts={
                "from_date": from_date.isoformat(),
                "to_date": to_date.isoformat(),
                "requested_user_id": user_id,
            },
        ),
        context,
    )
    if not decision.allowed:
        _raise_policy_denied(decision.reason_code)
    if decision.filter_user_ids is not None and user_id not in decision.filter_user_ids:
        return []

    result = await session.execute(
        select(TimesheetEntry).where(
            and_(
                TimesheetEntry.user_id == user_id,
                TimesheetEntry.tenant_id == context.tenant_id,
                TimesheetEntry.work_date >= from_date,
                TimesheetEntry.work_date <= to_date,
            )
        )
    )
    return list(result.scalars().all())


async def get_entry(
    session: AsyncSession,
    context: RequestContext,
    policy_resolver: TenantPolicyResolver,
    query: dtos.GetEntryQuery,
) -> TimesheetEntry:
    user_id = query.user_id
    entry_id = query.entry_id
    _require_context(context, user_id)
    policy_engine = _resolve_policy_engine(policy_resolver, context, session)
    entry = await session.get(TimesheetEntry, entry_id)
    entry = require_found(entry, "Timesheet entry not found")
    if entry.user_id != user_id or entry.tenant_id != context.tenant_id:
        raise NotFoundError("Timesheet entry not found")
    decision = policy_engine.authorize_read_one(
        ReadOneAuthorizationRequest(
            actor_user_id=context.actor_user_id,
            tenant_id=context.tenant_id,
            resource_type="timesheet_entry",
            resource_id=str(entry.id),
            facts={"entry_user_id": entry.user_id, "project_id": entry.project_id},
        ),
        context,
    )
    if not decision.allowed:
        _raise_policy_denied(decision.reason_code)
    return entry


async def create_entry(
    session: AsyncSession,
    context: RequestContext,
    policy_resolver: TenantPolicyResolver,
    command: dtos.CreateEntryCommand,
) -> TimesheetEntry:
    user_id = command.user_id
    project_id = command.project_id
    work_date = command.work_date
    minutes = command.minutes
    description = command.description
    _require_context(context, user_id)
    policy_engine = _resolve_policy_engine(policy_resolver, context, session)
    decision = policy_engine.authorize_action(
        ActionAuthorizationRequest(
            actor_user_id=context.actor_user_id,
            tenant_id=context.tenant_id,
            action="timesheet_entry.create",
            resource_type="timesheet_entry",
            facts={
                "user_id": user_id,
                "project_id": project_id,
                "work_date": work_date.isoformat(),
            },
        ),
        context,
    )
    if not decision.allowed:
        _raise_policy_denied(decision.reason_code)
    await _ensure_week_editable(session, context.tenant_id, user_id, work_date)

    entry = TimesheetEntry(
        tenant_id=context.tenant_id,
        user_id=user_id,
        project_id=project_id,
        work_date=work_date,
        minutes=minutes,
        description=description,
    )
    session.add(entry)
    await session.flush()
    await record_audit_and_outbox(
        session,
        context,
        action="timesheet.entry.created",
        target_type="timesheet_entry",
        target_id=str(entry.id),
        event_name="time.timesheet.entry.created.v1",
        payload={
            "entry_id": entry.id,
            "user_id": entry.user_id,
            "project_id": entry.project_id,
            "work_date": entry.work_date.isoformat(),
            "minutes": entry.minutes,
        },
    )
    await session.commit()
    await session.refresh(entry)
    return entry


async def update_entry(
    session: AsyncSession,
    context: RequestContext,
    policy_resolver: TenantPolicyResolver,
    command: dtos.UpdateEntryCommand,
) -> TimesheetEntry:
    user_id = command.user_id
    entry_id = command.entry_id
    minutes = command.minutes
    description = command.description
    _require_context(context, user_id)
    policy_engine = _resolve_policy_engine(policy_resolver, context, session)
    entry = await get_entry(
        session, context, policy_resolver, dtos.GetEntryQuery(user_id=user_id, entry_id=entry_id)
    )
    decision = policy_engine.authorize_action(
        ActionAuthorizationRequest(
            actor_user_id=context.actor_user_id,
            tenant_id=context.tenant_id,
            action="timesheet_entry.update",
            resource_type="timesheet_entry",
            resource_id=str(entry.id),
            facts={"entry_user_id": entry.user_id, "project_id": entry.project_id},
        ),
        context,
    )
    if not decision.allowed:
        _raise_policy_denied(decision.reason_code)
    await _ensure_week_editable(session, context.tenant_id, user_id, entry.work_date)

    if minutes is not None:
        entry.minutes = minutes
    if description is not None:
        entry.description = description
    await record_audit_and_outbox(
        session,
        context,
        action="timesheet.entry.updated",
        target_type="timesheet_entry",
        target_id=str(entry.id),
        event_name="time.timesheet.entry.updated.v1",
        payload={"entry_id": entry.id, "minutes": entry.minutes, "description": entry.description},
    )
    await session.commit()
    await session.refresh(entry)
    return entry


async def delete_entry(
    session: AsyncSession,
    context: RequestContext,
    policy_resolver: TenantPolicyResolver,
    command: dtos.DeleteEntryCommand,
) -> None:
    user_id = command.user_id
    entry_id = command.entry_id
    _require_context(context, user_id)
    policy_engine = _resolve_policy_engine(policy_resolver, context, session)
    entry = await get_entry(
        session, context, policy_resolver, dtos.GetEntryQuery(user_id=user_id, entry_id=entry_id)
    )
    decision = policy_engine.authorize_action(
        ActionAuthorizationRequest(
            actor_user_id=context.actor_user_id,
            tenant_id=context.tenant_id,
            action="timesheet_entry.delete",
            resource_type="timesheet_entry",
            resource_id=str(entry.id),
            facts={"entry_user_id": entry.user_id, "project_id": entry.project_id},
        ),
        context,
    )
    if not decision.allowed:
        _raise_policy_denied(decision.reason_code)
    await _ensure_week_editable(session, context.tenant_id, user_id, entry.work_date)

    await session.delete(entry)
    await record_audit_and_outbox(
        session,
        context,
        action="timesheet.entry.deleted",
        target_type="timesheet_entry",
        target_id=str(entry.id),
        event_name="time.timesheet.entry.deleted.v1",
        payload={"entry_id": entry.id},
    )
    await session.commit()


async def list_weeks(
    session: AsyncSession,
    context: RequestContext,
    policy_resolver: TenantPolicyResolver,
    query: dtos.ListWeeksQuery,
) -> list[TimesheetWeek]:
    user_id = query.user_id
    from_date = query.from_date
    to_date = query.to_date
    _require_context(context, user_id)
    policy_engine = _resolve_policy_engine(policy_resolver, context, session)
    decision = policy_engine.authorize_read_many(
        ReadManyAuthorizationRequest(
            actor_user_id=context.actor_user_id,
            tenant_id=context.tenant_id,
            resource_type="timesheet_week",
            facts={
                "from_date": from_date.isoformat(),
                "to_date": to_date.isoformat(),
                "requested_user_id": user_id,
            },
        ),
        context,
    )
    if not decision.allowed:
        _raise_policy_denied(decision.reason_code)
    if decision.filter_user_ids is not None and user_id not in decision.filter_user_ids:
        return []

    result = await session.execute(
        select(TimesheetWeek).where(
            and_(
                TimesheetWeek.user_id == user_id,
                TimesheetWeek.tenant_id == context.tenant_id,
                TimesheetWeek.week_start >= from_date,
                TimesheetWeek.week_start <= to_date,
            )
        )
    )
    return list(result.scalars().all())


async def submit_week(
    session: AsyncSession,
    context: RequestContext,
    policy_resolver: TenantPolicyResolver,
    command: dtos.WeekTransitionCommand,
) -> TimesheetWeek:
    user_id = command.user_id
    week_start = command.week_start
    _require_context(context, user_id)
    policy_engine = _resolve_policy_engine(policy_resolver, context, session)
    decision = policy_engine.authorize_action(
        ActionAuthorizationRequest(
            actor_user_id=context.actor_user_id,
            tenant_id=context.tenant_id,
            action="timesheet_week.submit",
            resource_type="timesheet_week",
            resource_id=week_start.isoformat(),
            facts={"user_id": user_id, "week_start": week_start.isoformat()},
        ),
        context,
    )
    if not decision.allowed:
        _raise_policy_denied(decision.reason_code)
    week = await _get_week(session, context.tenant_id, user_id, week_start)
    if week is None:
        week = TimesheetWeek(
            tenant_id=context.tenant_id,
            user_id=user_id,
            week_start=week_start,
            status=TimesheetStatus.draft,
        )
        session.add(week)
    await _assert_week_has_entries(session, context.tenant_id, user_id, week_start)
    _assert_transition(week.status, TimesheetStatus.submitted)
    week.status = TimesheetStatus.submitted
    await record_audit_and_outbox(
        session,
        context,
        action="timesheet.week.submitted",
        target_type="timesheet_week",
        target_id=week_start.isoformat(),
        event_name="time.timesheet.submitted.v1",
        payload={"user_id": user_id, "week_start": week_start.isoformat(), "status": week.status},
    )
    await session.commit()
    await session.refresh(week)
    return week


async def approve_week(
    session: AsyncSession,
    context: RequestContext,
    policy_resolver: TenantPolicyResolver,
    command: dtos.WeekTransitionCommand,
) -> TimesheetWeek:
    user_id = command.user_id
    week_start = command.week_start
    _require_context(context, user_id)
    policy_engine = _resolve_policy_engine(policy_resolver, context, session)
    decision = policy_engine.authorize_action(
        ActionAuthorizationRequest(
            actor_user_id=context.actor_user_id,
            tenant_id=context.tenant_id,
            action="timesheet_week.approve",
            resource_type="timesheet_week",
            resource_id=week_start.isoformat(),
            facts={"user_id": user_id, "week_start": week_start.isoformat()},
        ),
        context,
    )
    if not decision.allowed:
        _raise_policy_denied(decision.reason_code)

    week = await _get_week(session, context.tenant_id, user_id, week_start)
    if week is None:
        raise NotFoundError("Timesheet week not found")
    _assert_transition(week.status, TimesheetStatus.approved)
    week.status = TimesheetStatus.approved
    await record_audit_and_outbox(
        session,
        context,
        action="timesheet.week.approved",
        target_type="timesheet_week",
        target_id=week_start.isoformat(),
        event_name="time.timesheet.approved.v1",
        payload={"user_id": user_id, "week_start": week_start.isoformat(), "status": week.status},
    )
    await session.commit()
    await session.refresh(week)
    return week


async def reject_week(
    session: AsyncSession,
    context: RequestContext,
    policy_resolver: TenantPolicyResolver,
    command: dtos.WeekTransitionCommand,
) -> TimesheetWeek:
    user_id = command.user_id
    week_start = command.week_start
    _require_context(context, user_id)
    policy_engine = _resolve_policy_engine(policy_resolver, context, session)
    decision = policy_engine.authorize_action(
        ActionAuthorizationRequest(
            actor_user_id=context.actor_user_id,
            tenant_id=context.tenant_id,
            action="timesheet_week.reject",
            resource_type="timesheet_week",
            resource_id=week_start.isoformat(),
            facts={"user_id": user_id, "week_start": week_start.isoformat()},
        ),
        context,
    )
    if not decision.allowed:
        _raise_policy_denied(decision.reason_code)

    week = await _get_week(session, context.tenant_id, user_id, week_start)
    if week is None:
        raise NotFoundError("Timesheet week not found")
    _assert_transition(week.status, TimesheetStatus.rejected)
    week.status = TimesheetStatus.rejected
    await record_audit_and_outbox(
        session,
        context,
        action="timesheet.week.rejected",
        target_type="timesheet_week",
        target_id=week_start.isoformat(),
        event_name="time.timesheet.rejected.v1",
        payload={"user_id": user_id, "week_start": week_start.isoformat(), "status": week.status},
    )
    await session.commit()
    await session.refresh(week)
    return week


async def reopen_week(
    session: AsyncSession,
    context: RequestContext,
    policy_resolver: TenantPolicyResolver,
    command: dtos.WeekTransitionCommand,
) -> TimesheetWeek:
    user_id = command.user_id
    week_start = command.week_start
    _require_context(context, user_id)
    policy_engine = _resolve_policy_engine(policy_resolver, context, session)
    decision = policy_engine.authorize_action(
        ActionAuthorizationRequest(
            actor_user_id=context.actor_user_id,
            tenant_id=context.tenant_id,
            action="timesheet_week.reopen",
            resource_type="timesheet_week",
            resource_id=week_start.isoformat(),
            facts={"user_id": user_id, "week_start": week_start.isoformat()},
        ),
        context,
    )
    if not decision.allowed:
        _raise_policy_denied(decision.reason_code)

    week = await _get_week(session, context.tenant_id, user_id, week_start)
    if week is None:
        raise NotFoundError("Timesheet week not found")
    _assert_transition(week.status, TimesheetStatus.reopened)
    week.status = TimesheetStatus.reopened
    await record_audit_and_outbox(
        session,
        context,
        action="timesheet.week.reopened",
        target_type="timesheet_week",
        target_id=week_start.isoformat(),
        event_name="time.timesheet.reopened.v1",
        payload={"user_id": user_id, "week_start": week_start.isoformat(), "status": week.status},
    )
    await session.commit()
    await session.refresh(week)
    return week
