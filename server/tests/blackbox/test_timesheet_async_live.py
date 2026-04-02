from __future__ import annotations

import time
import uuid
from collections.abc import Callable

import httpx

from tests.blackbox.conftest import RuntimeContext


def _eventually(assertion: Callable[[], None], *, timeout_seconds: float = 12.0) -> None:
    deadline = time.time() + timeout_seconds
    last_error: Exception | None = None
    while time.time() < deadline:
        try:
            assertion()
            return
        except Exception as exc:  # pragma: no cover - assertion loop behavior
            last_error = exc
            time.sleep(0.25)
    if last_error is not None:
        raise last_error


def test_timesheet_submit_approve_reaches_fake_email_service(
    blackbox_runtime: RuntimeContext,
) -> None:
    headers = {
        "Authorization": f"Bearer {blackbox_runtime.token}",
        "X-Tenant-Id": blackbox_runtime.tenant_id,
        "Content-Type": "application/json",
    }

    httpx.post(f"{blackbox_runtime.fake_email_base_url}/reset", timeout=2.0).raise_for_status()

    unique = uuid.uuid4().hex[:8]
    client = httpx.post(
        f"{blackbox_runtime.api_base_url}/api/v1/clients",
        headers={**headers, "Idempotency-Key": f"bb-client-{unique}"},
        json={"name": f"BB Acme {unique}"},
        timeout=5.0,
    )
    client.raise_for_status()
    client_id = int(client.json()["id"])

    project = httpx.post(
        f"{blackbox_runtime.api_base_url}/api/v1/projects",
        headers={**headers, "Idempotency-Key": f"bb-project-{unique}"},
        json={"name": f"BB Project {unique}", "client_id": client_id},
        timeout=5.0,
    )
    project.raise_for_status()
    project_id = int(project.json()["id"])

    entry = httpx.post(
        f"{blackbox_runtime.api_base_url}/api/v1/timesheets/entries",
        headers={**headers, "Idempotency-Key": f"bb-entry-{unique}"},
        json={
            "project_id": project_id,
            "work_date": "2026-03-09",
            "minutes": 60,
            "description": "Blackbox runtime test",
        },
        timeout=5.0,
    )
    entry.raise_for_status()

    submit = httpx.post(
        f"{blackbox_runtime.api_base_url}/api/v1/timesheets/weeks/2026-03-09/submit",
        headers={**headers, "Idempotency-Key": f"bb-submit-{unique}"},
        timeout=5.0,
    )
    submit.raise_for_status()

    approve = httpx.post(
        f"{blackbox_runtime.api_base_url}/api/v1/timesheets/weeks/2026-03-09/approve",
        headers={**headers, "Idempotency-Key": f"bb-approve-{unique}"},
        timeout=5.0,
    )
    approve.raise_for_status()

    assert submit.json()["status"] == "submitted"
    assert approve.json()["status"] == "approved"

    def _assert_email_events() -> None:
        response = httpx.get(f"{blackbox_runtime.fake_email_base_url}/events", timeout=2.0)
        response.raise_for_status()
        templates = {event["template"] for event in response.json()["events"]}
        assert "timesheet-submitted" in templates
        assert "timesheet-approved" in templates

    _eventually(_assert_email_events)
