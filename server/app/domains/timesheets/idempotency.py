from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import and_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.core.observability import increment
from app.core.request_context import RequestContext
from app.platform.persistence.models import IdempotencyRecord, IdempotencyStatus

IDEMPOTENCY_TTL = timedelta(hours=24)


@dataclass(frozen=True)
class IdempotencyReplay:
    status_code: int
    body: dict[str, Any]


@dataclass(frozen=True)
class IdempotencyStartResult:
    record_id: object | None
    replay: IdempotencyReplay | None


def require_idempotency_key(idempotency_key: str | None) -> str:
    if idempotency_key is None or not idempotency_key.strip():
        raise AppError(
            "Idempotency-Key header is required",
            code="missing_idempotency_key",
            status_code=400,
        )
    return idempotency_key.strip()


def payload_hash(payload_bytes: bytes) -> str:
    return hashlib.sha256(payload_bytes).hexdigest()


def payload_hash_json(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return payload_hash(canonical)


async def start_request(
    session: AsyncSession,
    context: RequestContext,
    *,
    method: str,
    route: str,
    idempotency_key: str,
    request_hash: str,
) -> IdempotencyStartResult:
    now = datetime.now(UTC).replace(tzinfo=None)
    stmt = select(IdempotencyRecord).where(
        and_(
            IdempotencyRecord.tenant_id == context.tenant_id,
            IdempotencyRecord.actor_user_id == context.actor_user_id,
            IdempotencyRecord.method == method,
            IdempotencyRecord.route == route,
            IdempotencyRecord.idempotency_key == idempotency_key,
        )
    )
    existing = (await session.execute(stmt)).scalar_one_or_none()

    if existing is not None and existing.expires_at <= now:
        await session.delete(existing)
        await session.commit()
        existing = None

    if existing is None:
        record = IdempotencyRecord(
            tenant_id=context.tenant_id,
            actor_user_id=context.actor_user_id,
            method=method,
            route=route,
            idempotency_key=idempotency_key,
            request_hash=request_hash,
            status=IdempotencyStatus.in_progress,
            expires_at=now + IDEMPOTENCY_TTL,
        )
        session.add(record)
        try:
            await session.commit()
            return IdempotencyStartResult(record_id=record.id, replay=None)
        except IntegrityError as exc:
            # Another request for the same idempotency scope won the insert race.
            await session.rollback()
            existing = (await session.execute(stmt)).scalar_one_or_none()
            if existing is None:
                raise AppError(
                    "Failed to load idempotency record after duplicate insert",
                    code="idempotency_record_missing",
                    status_code=500,
                ) from exc

    if existing.request_hash != request_hash:
        increment("idempotency_conflicts_total")
        raise AppError(
            "Idempotency key was already used with a different payload",
            code="idempotency_key_conflict",
            status_code=409,
        )

    if existing.status == IdempotencyStatus.in_progress:
        increment("idempotency_in_progress_conflicts_total")
        raise AppError(
            "A matching request is already in progress. Retry later.",
            code="idempotency_request_in_progress",
            status_code=409,
        )

    if existing.response_status_code is None or existing.response_body is None:
        raise AppError(
            "Idempotency record is incomplete",
            code="idempotency_record_invalid",
            status_code=500,
        )

    increment("idempotency_replays_total")
    return IdempotencyStartResult(
        record_id=existing.id,
        replay=IdempotencyReplay(
            status_code=existing.response_status_code,
            body=json.loads(existing.response_body),
        ),
    )


async def complete_request(
    session: AsyncSession,
    *,
    record_id: object,
    status_code: int,
    body: dict[str, Any],
) -> None:
    record = await session.get(IdempotencyRecord, record_id)
    if record is None:
        return

    record.status = IdempotencyStatus.completed
    record.response_status_code = status_code
    record.response_body = json.dumps(body, sort_keys=True)
    await session.commit()


async def abandon_request(session: AsyncSession, *, record_id: object | None) -> None:
    if record_id is None:
        return
    record = await session.get(IdempotencyRecord, record_id)
    if record is None:
        return
    await session.delete(record)
    await session.commit()
