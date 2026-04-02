from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class WorkflowStartRequest:
    workflow_name: str
    workflow_id: str
    task_queue: str
    payload: dict[str, object]


class WorkflowAlreadyStartedError(Exception):
    pass


class TemporalClient(Protocol):
    async def start_workflow(self, request: WorkflowStartRequest) -> None: ...
