from __future__ import annotations

# ruff: noqa: UP047
from collections.abc import Iterable
from typing import TypeVar

from pydantic import BaseModel

TModel = TypeVar("TModel", bound=BaseModel)


def to_model(model: type[TModel], obj: object) -> TModel:
    return model.model_validate(obj)


def to_models(model: type[TModel], objs: Iterable[object]) -> list[TModel]:
    return [model.model_validate(obj) for obj in objs]
