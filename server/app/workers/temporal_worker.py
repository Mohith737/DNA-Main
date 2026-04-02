from __future__ import annotations

import asyncio

from temporalio.worker import Worker

from app.core.config import get_settings
from app.db import models as _db_models  # noqa: F401
from app.db.session import get_sessionmaker
from app.domains.timesheets.temporal_activities import (
    enqueue_submission_reminder,
    record_status_transition,
)
from app.domains.timesheets.temporal_workflows import (
    TimesheetStatusTransitionWorkflow,
    TimesheetSubmissionFollowupWorkflow,
)
from app.integrations.temporal import TemporalSDKClient


async def run_worker() -> None:
    settings = get_settings()
    if not settings.temporal_enabled:
        raise RuntimeError("TEMPORAL_ENABLED must be true to run the Temporal worker")

    # Ensure DB engine/sessionmaker is initialized before activity execution.
    get_sessionmaker()

    while True:
        try:
            client = await TemporalSDKClient.connect(
                address=settings.temporal_address,
                namespace=settings.temporal_namespace,
            )
            break
        except Exception:
            await asyncio.sleep(2)

    worker = Worker(
        client=client.client,
        task_queue=settings.temporal_task_queue,
        workflows=[TimesheetSubmissionFollowupWorkflow, TimesheetStatusTransitionWorkflow],
        activities=[enqueue_submission_reminder, record_status_transition],
    )
    await worker.run()


def main() -> None:
    asyncio.run(run_worker())


if __name__ == "__main__":
    main()
