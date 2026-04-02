from __future__ import annotations

import json
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.request_context import RequestContext
from app.platform.persistence.models import AuditLog, OutboxEvent, OutboxStatus


async def record_audit_and_outbox(
    session: AsyncSession,
    context: RequestContext,
    *,
    action: str,
    target_type: str,
    target_id: str,
    event_name: str,
    payload: dict[str, Any],
) -> None:
    serialized_payload = json.dumps(payload, sort_keys=True)

    session.add(
        AuditLog(
            tenant_id=context.tenant_id,
            actor_user_id=context.actor_user_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            correlation_id=context.correlation_id,
            payload=serialized_payload,
        )
    )
    session.add(
        OutboxEvent(
            tenant_id=context.tenant_id,
            event_name=event_name,
            correlation_id=context.correlation_id,
            payload=serialized_payload,
            status=OutboxStatus.pending,
        )
    )
