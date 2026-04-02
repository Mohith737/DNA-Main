from __future__ import annotations

from types import SimpleNamespace
from typing import cast

import pytest
from fastapi import Request

from app.api.deps import build_request_context
from app.auth.models import UserPrincipal
from app.core.exceptions import AppError


def _request_with_headers(headers: dict[str, str]) -> Request:
    return cast(Request, SimpleNamespace(headers=headers, state=SimpleNamespace()))


def test_build_request_context_requires_tenant_header() -> None:
    request = _request_with_headers({})
    user = UserPrincipal(id=1, email="intern@dna.example.com", full_name="Intern User")

    with pytest.raises(AppError) as exc_info:
        build_request_context(request, user)

    assert exc_info.value.code == "missing_tenant_context"


def test_build_request_context_uses_provided_headers() -> None:
    request = _request_with_headers({"X-Tenant-Id": "tenant-alpha", "X-Correlation-Id": "corr-123"})
    user = UserPrincipal(id=7, email="intern@dna.example.com", full_name="Intern User")

    context = build_request_context(request, user)

    assert context.tenant_id == "tenant-alpha"
    assert context.correlation_id == "corr-123"
    assert context.actor_user_id == 7
    assert context.subject == "intern@dna.example.com"
    assert context.source_ip is None
    assert context.session is None
