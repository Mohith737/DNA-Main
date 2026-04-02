from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


@dataclass(frozen=True)
class RequestContext:
    tenant_id: str
    correlation_id: str
    actor_user_id: int
    subject: str
    source_ip: str | None
    session: AsyncSession | None
