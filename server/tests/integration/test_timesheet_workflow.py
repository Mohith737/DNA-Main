from __future__ import annotations

from datetime import date, timedelta

from httpx import AsyncClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import IdempotencyRecord, TimesheetEntry, TimesheetWeek
from tests.admin_jwt import make_api_jwt
from tests.utils import seed_client, seed_project, seed_user


async def _seed(session: AsyncSession) -> None:
    await session.execute(delete(TimesheetEntry))
    await session.execute(delete(TimesheetWeek))
    await session.execute(delete(IdempotencyRecord))
    await seed_user(session)
    client = await seed_client(session)
    await seed_project(session, client)
    await session.commit()


async def _login(client: AsyncClient) -> dict[str, str]:
    _ = client
    return {"Authorization": f"Bearer {make_api_jwt()}", "X-Tenant-Id": "tenant-test"}


async def _create_entry(client: AsyncClient, headers: dict[str, str], work_date: date) -> None:
    resp = await client.post(
        "/api/v1/timesheets/entries",
        headers={**headers, "Idempotency-Key": f"entry-{work_date.isoformat()}"},
        json={
            "project_id": 1,
            "work_date": work_date.isoformat(),
            "minutes": 60,
            "description": "Work",
        },
    )
    assert resp.status_code == 200


async def test_workflow_submit_approve_reopen_submit(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)
    week_start = date.today() - timedelta(days=date.today().weekday())

    await _create_entry(client, headers, week_start)

    submit = await client.post(
        f"/api/v1/timesheets/weeks/{week_start.isoformat()}/submit",
        headers={**headers, "Idempotency-Key": "wk-submit-1"},
    )
    assert submit.status_code == 200
    assert submit.json()["status"] == "submitted"

    approve = await client.post(
        f"/api/v1/timesheets/weeks/{week_start.isoformat()}/approve",
        headers={**headers, "Idempotency-Key": "wk-approve-1"},
    )
    assert approve.status_code == 200
    assert approve.json()["status"] == "approved"

    reopen = await client.post(
        f"/api/v1/timesheets/weeks/{week_start.isoformat()}/reopen",
        headers={**headers, "Idempotency-Key": "wk-reopen-1"},
        json={"reason": "Correction needed"},
    )
    assert reopen.status_code == 200
    assert reopen.json()["status"] == "reopened"

    resubmit = await client.post(
        f"/api/v1/timesheets/weeks/{week_start.isoformat()}/submit",
        headers={**headers, "Idempotency-Key": "wk-submit-2"},
    )
    assert resubmit.status_code == 200
    assert resubmit.json()["status"] == "submitted"


async def test_workflow_submit_without_entries_rejected(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)
    week_start = date.today() - timedelta(days=date.today().weekday())

    submit = await client.post(
        f"/api/v1/timesheets/weeks/{week_start.isoformat()}/submit",
        headers={**headers, "Idempotency-Key": "wk-submit-no-entry"},
    )
    assert submit.status_code == 400
    assert submit.json()["code"] == "week_requires_entries"


async def test_workflow_invalid_transition_reject_after_approved(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)
    week_start = date.today() - timedelta(days=date.today().weekday())

    await _create_entry(client, headers, week_start)

    submit = await client.post(
        f"/api/v1/timesheets/weeks/{week_start.isoformat()}/submit",
        headers={**headers, "Idempotency-Key": "wk-submit-3"},
    )
    assert submit.status_code == 200

    approve = await client.post(
        f"/api/v1/timesheets/weeks/{week_start.isoformat()}/approve",
        headers={**headers, "Idempotency-Key": "wk-approve-2"},
    )
    assert approve.status_code == 200

    reject = await client.post(
        f"/api/v1/timesheets/weeks/{week_start.isoformat()}/reject",
        headers={**headers, "Idempotency-Key": "wk-reject-invalid"},
        json={"reason": "Too late"},
    )
    assert reject.status_code == 409
    assert reject.json()["code"] == "invalid_week_transition"
