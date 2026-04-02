from __future__ import annotations

import json
from datetime import UTC, datetime

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.observability import increment
from app.core.temporal import TemporalClient, WorkflowAlreadyStartedError, WorkflowStartRequest
from app.platform.persistence.models import OutboxEvent, OutboxStatus


def _workflow_name_for_event(event_name: str) -> str | None:
    if event_name == "time.timesheet.submitted.v1":
        return "TimesheetSubmissionFollowupWorkflow"
    if event_name in {
        "time.timesheet.approved.v1",
        "time.timesheet.rejected.v1",
        "time.timesheet.reopened.v1",
    }:
        return "TimesheetStatusTransitionWorkflow"
    return None


async def relay_outbox_to_temporal(
    session: AsyncSession,
    temporal_client: TemporalClient,
    *,
    limit: int = 100,
    max_attempts: int = 3,
) -> int:
    pending = (
        (
            await session.execute(
                select(OutboxEvent)
                .where(
                    or_(
                        OutboxEvent.status == OutboxStatus.pending,
                        OutboxEvent.status == OutboxStatus.failed_retryable,
                    )
                )
                .order_by(OutboxEvent.id.asc())
                .limit(limit)
            )
        )
        .scalars()
        .all()
    )

    started = 0
    settings = get_settings()
    for event in pending:
        workflow_name = _workflow_name_for_event(event.event_name)
        if workflow_name is None:
            event.status = OutboxStatus.completed
            event.last_error = "workflow_not_configured"
            continue

        event.attempts += 1
        event.status = OutboxStatus.processing
        workflow_id = f"{event.tenant_id}:{event.event_name}:{event.id}"

        try:
            payload = json.loads(event.payload)
            payload.update(
                {
                    "tenant_id": event.tenant_id,
                    "event_name": event.event_name,
                    "correlation_id": event.correlation_id,
                    "outbox_event_id": event.id,
                    "reminder_delay_seconds": settings.temporal_submission_reminder_delay_seconds,
                }
            )
            await temporal_client.start_workflow(
                WorkflowStartRequest(
                    workflow_name=workflow_name,
                    workflow_id=workflow_id,
                    task_queue=settings.temporal_task_queue,
                    payload=payload,
                )
            )
            event.status = OutboxStatus.completed
            event.sent_at = datetime.now(UTC).replace(tzinfo=None)
            event.last_error = None
            started += 1
            increment("outbox_workflows_started_total")
        except WorkflowAlreadyStartedError:
            event.status = OutboxStatus.completed
            event.sent_at = datetime.now(UTC).replace(tzinfo=None)
            event.last_error = None
            started += 1
            increment("outbox_workflows_started_total")
        except Exception as exc:
            event.last_error = str(exc)
            if event.attempts >= max_attempts:
                event.status = OutboxStatus.dead_letter
                increment("outbox_dead_letter_total")
            else:
                event.status = OutboxStatus.failed_retryable
                increment("outbox_retryable_failures_total")

    await session.commit()
    return started
