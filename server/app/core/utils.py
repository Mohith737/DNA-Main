from __future__ import annotations

# ruff: noqa: UP047
from typing import TypeVar

from app.core.exceptions import NotFoundError

T = TypeVar("T")


def require_found(obj: T | None, message: str) -> T:
    if obj is None:
        raise NotFoundError(message)
    return obj
