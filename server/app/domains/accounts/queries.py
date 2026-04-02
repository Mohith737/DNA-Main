from __future__ import annotations

import base64
import json
from typing import Any, cast

from sqlalchemy import and_, column, or_, select, table
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.accounts.dtos import (
    AccountsBusinessUnitRow,
    AccountsClientRow,
    ListAccountsBusinessUnitRequest,
    ListAccountsBusinessUnitResponse,
    ListAccountsClientRequest,
    ListAccountsClientResponse,
)


def _encode_cursor(payload: dict[str, object]) -> str:
    return base64.urlsafe_b64encode(json.dumps(payload, sort_keys=True).encode()).decode()


def _decode_cursor(cursor: str | None) -> dict[str, object] | None:
    if cursor is None:
        return None
    raw = base64.urlsafe_b64decode(cursor.encode()).decode()
    parsed = json.loads(raw)
    if not isinstance(parsed, dict):
        return None
    return cast(dict[str, object], parsed)


def _to_int(value: object) -> int:
    if isinstance(value, int):
        return value
    return int(str(value))


def _client_view() -> Any:
    return table(
        "vw_accounts_client_v1",
        column("tenant_id"),
        column("client_id"),
        column("name"),
        column("description"),
        column("is_active"),
    )


def _business_unit_view() -> Any:
    return table(
        "vw_accounts_business_unit_v1",
        column("tenant_id"),
        column("business_unit_id"),
        column("client_id"),
        column("name"),
        column("description"),
        column("is_active"),
    )


def _build_client_query(request: ListAccountsClientRequest) -> Any:
    view = _client_view().c
    query = select(
        view.tenant_id,
        view.client_id,
        view.name,
        view.description,
        view.is_active,
    ).where(view.tenant_id == request.tenant_id)

    cursor = _decode_cursor(request.cursor)
    if cursor is not None:
        query = query.where(view.client_id > _to_int(cursor["client_id"]))

    return query.order_by(view.client_id.asc()).limit(request.limit + 1)


def _build_business_unit_query(request: ListAccountsBusinessUnitRequest) -> Any:
    view = _business_unit_view().c
    query = select(
        view.tenant_id,
        view.business_unit_id,
        view.client_id,
        view.name,
        view.description,
        view.is_active,
    ).where(view.tenant_id == request.tenant_id)

    if request.client_id is not None:
        query = query.where(view.client_id == request.client_id)

    cursor = _decode_cursor(request.cursor)
    if cursor is not None:
        query = query.where(
            or_(
                view.client_id > _to_int(cursor["client_id"]),
                and_(
                    view.client_id == _to_int(cursor["client_id"]),
                    view.business_unit_id > _to_int(cursor["business_unit_id"]),
                ),
            )
        )

    return query.order_by(view.client_id.asc(), view.business_unit_id.asc()).limit(
        request.limit + 1
    )


async def list_accounts_client_contract(
    session: AsyncSession,
    request: ListAccountsClientRequest,
) -> ListAccountsClientResponse:
    rows = (await session.execute(_build_client_query(request))).all()
    page_rows = rows[: request.limit]

    items = [
        AccountsClientRow(
            tenant_id=row.tenant_id,
            client_id=row.client_id,
            name=row.name,
            description=row.description,
            is_active=row.is_active,
        )
        for row in page_rows
    ]

    next_cursor = None
    if len(rows) > request.limit:
        next_cursor = _encode_cursor({"client_id": page_rows[-1].client_id})

    return ListAccountsClientResponse(items=items, next_cursor=next_cursor)


async def list_accounts_business_unit_contract(
    session: AsyncSession,
    request: ListAccountsBusinessUnitRequest,
) -> ListAccountsBusinessUnitResponse:
    rows = (await session.execute(_build_business_unit_query(request))).all()
    page_rows = rows[: request.limit]

    items = [
        AccountsBusinessUnitRow(
            tenant_id=row.tenant_id,
            business_unit_id=row.business_unit_id,
            client_id=row.client_id,
            name=row.name,
            description=row.description,
            is_active=row.is_active,
        )
        for row in page_rows
    ]

    next_cursor = None
    if len(rows) > request.limit:
        last = page_rows[-1]
        next_cursor = _encode_cursor(
            {"client_id": last.client_id, "business_unit_id": last.business_unit_id}
        )

    return ListAccountsBusinessUnitResponse(items=items, next_cursor=next_cursor)


__all__ = [
    "_build_business_unit_query",
    "_build_client_query",
    "list_accounts_business_unit_contract",
    "list_accounts_client_contract",
]
