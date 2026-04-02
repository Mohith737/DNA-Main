from __future__ import annotations

import json
from datetime import date

from sqlalchemy import and_, select
from temporalio import activity

from app.db import models as _db_models  # noqa: F401
from app.db.session import get_sessionmaker
from app.domains.timesheets.models import TimesheetStatus, TimesheetWeek
from app.domains.timesheets.temporal_contracts import TimesheetWorkflowPayload
from app.platform.persistence.models import OutboxEvent, OutboxStatus


@activity.defn(name="enqueue_submission_reminder")
async def enqueue_submission_reminder(payload: TimesheetWorkflowPayload) -> bool:
    sessionmaker = get_sessionmaker()
    async with sessionmaker() as session:
        week_start = date.fromisoformat(payload.week_start)
        week = (
            await session.execute(
                select(TimesheetWeek).where(
                    and_(
                        TimesheetWeek.tenant_id == payload.tenant_id,
                        TimesheetWeek.user_id == payload.user_id,
                        TimesheetWeek.week_start == week_start,
                    )
                )
            )
        ).scalar_one_or_none()

        # Reminder should only be sent while waiting for approval.
        if week is None or TimesheetStatus(week.status) != TimesheetStatus.submitted:
            return False

        reminder_payload = {
            "user_id": payload.user_id,
            "week_start": payload.week_start,
            "status": "submitted",
            "source_event": payload.source_event_name,
        }
        reminder_payload_json = json.dumps(reminder_payload, sort_keys=True)

        existing = (
            await session.execute(
                select(OutboxEvent).where(
                    and_(
                        OutboxEvent.tenant_id == payload.tenant_id,
                        OutboxEvent.event_name == "time.timesheet.submission.reminder.v1",
                        OutboxEvent.correlation_id == payload.correlation_id,
                        OutboxEvent.payload == reminder_payload_json,
                    )
                )
            )
        ).scalar_one_or_none()
        if existing is not None:
            return False

        session.add(
            OutboxEvent(
                tenant_id=payload.tenant_id,
                event_name="time.timesheet.submission.reminder.v1",
                correlation_id=payload.correlation_id,
                payload=reminder_payload_json,
                status=OutboxStatus.completed,
            )
        )
        await session.commit()
        return True


@activity.defn(name="record_status_transition")
async def record_status_transition(payload: TimesheetWorkflowPayload) -> bool:
    sessionmaker = get_sessionmaker()
    async with sessionmaker() as session:
        activity_payload = {
            "user_id": payload.user_id,
            "week_start": payload.week_start,
            "source_event": payload.source_event_name,
        }
        activity_payload_json = json.dumps(activity_payload, sort_keys=True)

        existing = (
            await session.execute(
                select(OutboxEvent).where(
                    and_(
                        OutboxEvent.tenant_id == payload.tenant_id,
                        OutboxEvent.event_name == "time.timesheet.workflow.transition.processed.v1",
                        OutboxEvent.correlation_id == payload.correlation_id,
                        OutboxEvent.payload == activity_payload_json,
                    )
                )
            )
        ).scalar_one_or_none()
        if existing is not None:
            return False

        session.add(
            OutboxEvent(
                tenant_id=payload.tenant_id,
                event_name="time.timesheet.workflow.transition.processed.v1",
                correlation_id=payload.correlation_id,
                payload=activity_payload_json,
                status=OutboxStatus.completed,
            )
        )
        await session.commit()
        return True
