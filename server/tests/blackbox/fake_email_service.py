from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel


class EmailRequest(BaseModel):
    tenant_id: str
    user_id: int
    channel: str
    template: str
    payload: dict[str, Any]
    idempotency_key: str
    outbox_event_id: int


@dataclass(frozen=True)
class EmailEvent:
    provider_message_id: str
    tenant_id: str
    user_id: int
    template: str
    outbox_event_id: int
    idempotency_key: str
    received_at: str


app = FastAPI(title="DNA Fake Email Service")
_events: list[EmailEvent] = []


@app.post("/send")
async def send_email(req: EmailRequest) -> dict[str, str]:
    provider_message_id = f"fake-email-{req.outbox_event_id}"
    _events.append(
        EmailEvent(
            provider_message_id=provider_message_id,
            tenant_id=req.tenant_id,
            user_id=req.user_id,
            template=req.template,
            outbox_event_id=req.outbox_event_id,
            idempotency_key=req.idempotency_key,
            received_at=datetime.now(UTC).isoformat(),
        )
    )
    return {"provider_message_id": provider_message_id}


@app.get("/events")
async def list_events() -> dict[str, list[dict[str, Any]]]:
    return {"events": [event.__dict__ for event in _events]}


@app.post("/reset")
async def reset_events() -> dict[str, str]:
    _events.clear()
    return {"status": "ok"}
