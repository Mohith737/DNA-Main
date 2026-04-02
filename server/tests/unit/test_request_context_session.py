from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.core.policy import AllowAllPolicyEngine, StaticTenantPolicyResolver
from app.core.request_context import RequestContext
from app.domains.accounts import dtos as accounts_dtos
from app.domains.accounts import service as accounts_service
from app.domains.timesheets import dtos as timesheet_dtos
from app.domains.timesheets import service as timesheet_service


@pytest.mark.asyncio
async def test_accounts_service_fails_closed_on_session_mismatch(db_session: AsyncSession) -> None:
    context = RequestContext(
        tenant_id="tenant-test",
        correlation_id="corr-1",
        actor_user_id=1,
        subject="intern@dna.example.com",
        source_ip=None,
        session=None,
    )
    resolver = StaticTenantPolicyResolver({"tenant-test": AllowAllPolicyEngine()})

    with pytest.raises(AppError, match="session mismatch") as exc_info:
        await accounts_service.list_clients(
            db_session,
            context,
            resolver,
            accounts_dtos.ListClientsQuery(cursor=None, limit=10),
        )

    assert exc_info.value.code == "invalid_request_context"


@pytest.mark.asyncio
async def test_timesheets_service_fails_closed_on_session_mismatch(
    db_session: AsyncSession,
) -> None:
    context = RequestContext(
        tenant_id="tenant-test",
        correlation_id="corr-2",
        actor_user_id=1,
        subject="intern@dna.example.com",
        source_ip=None,
        session=None,
    )
    resolver = StaticTenantPolicyResolver({"tenant-test": AllowAllPolicyEngine()})

    with pytest.raises(AppError, match="session mismatch") as exc_info:
        await timesheet_service.list_entries(
            db_session,
            context,
            resolver,
            timesheet_dtos.ListEntriesQuery(
                user_id=1,
                from_date=date.today(),
                to_date=date.today(),
            ),
        )

    assert exc_info.value.code == "invalid_request_context"
