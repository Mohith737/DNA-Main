from __future__ import annotations

from datetime import timedelta

from temporalio import workflow
from temporalio.common import RetryPolicy

from app.domains.timesheets.temporal_contracts import (
    TimesheetWorkflowInput,
    TimesheetWorkflowPayload,
)


@workflow.defn(name="TimesheetSubmissionFollowupWorkflow")
class TimesheetSubmissionFollowupWorkflow:
    @workflow.run
    async def run(self, payload: TimesheetWorkflowInput) -> None:
        workflow_payload = TimesheetWorkflowPayload(
            tenant_id=payload.tenant_id,
            user_id=payload.user_id,
            week_start=payload.week_start,
            source_event_name=payload.event_name,
            correlation_id=payload.correlation_id,
        )
        reminder_delay_seconds = payload.reminder_delay_seconds
        await workflow.sleep(timedelta(seconds=reminder_delay_seconds))
        await workflow.execute_activity(
            "enqueue_submission_reminder",
            workflow_payload,
            schedule_to_close_timeout=timedelta(seconds=30),
            retry_policy=RetryPolicy(maximum_attempts=3),
        )


@workflow.defn(name="TimesheetStatusTransitionWorkflow")
class TimesheetStatusTransitionWorkflow:
    @workflow.run
    async def run(self, payload: TimesheetWorkflowInput) -> None:
        workflow_payload = TimesheetWorkflowPayload(
            tenant_id=payload.tenant_id,
            user_id=payload.user_id,
            week_start=payload.week_start,
            source_event_name=payload.event_name,
            correlation_id=payload.correlation_id,
        )
        await workflow.execute_activity(
            "record_status_transition",
            workflow_payload,
            schedule_to_close_timeout=timedelta(seconds=30),
            retry_policy=RetryPolicy(maximum_attempts=3),
        )
