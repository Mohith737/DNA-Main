from __future__ import annotations

from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session, with_loader_criteria

from app.db.base import Base

_TENANT_ID_KEY = "tenant_id"
_listeners_registered = False


def set_session_tenant(session: AsyncSession, tenant_id: str | None) -> None:
    if tenant_id is None or not tenant_id.strip():
        session.sync_session.info.pop(_TENANT_ID_KEY, None)
        session.sync_session.expunge_all()
        return
    session.sync_session.info[_TENANT_ID_KEY] = tenant_id.strip()
    session.sync_session.expunge_all()


def register_tenant_scope_events() -> None:
    global _listeners_registered
    if _listeners_registered:
        return

    @event.listens_for(Session, "do_orm_execute")
    def _inject_tenant_filter(orm_execute_state) -> None:  # type: ignore[no-untyped-def]
        if not orm_execute_state.is_select:
            return

        tenant_id = orm_execute_state.session.info.get(_TENANT_ID_KEY)
        if not isinstance(tenant_id, str) or not tenant_id:
            return

        statement = orm_execute_state.statement
        for mapper in Base.registry.mappers:
            model_class = mapper.class_
            if not hasattr(model_class, "tenant_id"):
                continue
            statement = statement.options(
                with_loader_criteria(
                    model_class,
                    lambda cls: cls.tenant_id == tenant_id,
                    include_aliases=True,
                )
            )
        orm_execute_state.statement = statement

    @event.listens_for(Session, "before_flush")
    def _enforce_tenant_on_writes(session, flush_context, instances) -> None:  # type: ignore[no-untyped-def]
        _ = flush_context, instances
        tenant_id = session.info.get(_TENANT_ID_KEY)
        if not isinstance(tenant_id, str) or not tenant_id:
            return

        for obj in session.new:
            if not hasattr(obj, "tenant_id"):
                continue
            value = obj.tenant_id
            if value is None or value == "":
                obj.tenant_id = tenant_id
                continue
            if value != tenant_id:
                raise ValueError("Tenant-scoped insert used mismatched tenant_id")

        for obj in session.dirty:
            if hasattr(obj, "tenant_id") and obj.tenant_id != tenant_id:
                raise ValueError("Tenant-scoped update used mismatched tenant_id")

        for obj in session.deleted:
            if hasattr(obj, "tenant_id") and obj.tenant_id != tenant_id:
                raise ValueError("Tenant-scoped delete used mismatched tenant_id")

    _listeners_registered = True
