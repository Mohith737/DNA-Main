from __future__ import annotations

from temporalio.client import Client
from temporalio.exceptions import WorkflowAlreadyStartedError as SDKWorkflowAlreadyStartedError

from app.core.temporal import TemporalClient, WorkflowAlreadyStartedError, WorkflowStartRequest


class TemporalSDKClient(TemporalClient):
    def __init__(self, client: Client) -> None:
        self._client = client

    @property
    def client(self) -> Client:
        return self._client

    @classmethod
    async def connect(cls, *, address: str, namespace: str) -> TemporalSDKClient:
        client = await Client.connect(address, namespace=namespace)
        return cls(client)

    async def start_workflow(self, request: WorkflowStartRequest) -> None:
        try:
            await self._client.start_workflow(
                request.workflow_name,
                request.payload,
                id=request.workflow_id,
                task_queue=request.task_queue,
            )
        except SDKWorkflowAlreadyStartedError as exc:
            raise WorkflowAlreadyStartedError(str(exc)) from exc
