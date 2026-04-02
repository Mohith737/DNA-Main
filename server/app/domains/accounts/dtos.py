from __future__ import annotations

import base64
import json

from pydantic import BaseModel, ConfigDict, Field


class ClientBase(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    is_active: bool = Field(default=True)


class ClientCreate(ClientBase):
    pass


class ClientUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    is_active: bool | None = Field(default=None)


class ClientOut(ClientBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


class ProjectBase(BaseModel):
    client_id: int = Field(gt=0)
    name: str = Field(min_length=1, max_length=200)
    is_active: bool = Field(default=True)


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    is_active: bool | None = Field(default=None)


class ProjectOut(ProjectBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


class BusinessUnitBase(BaseModel):
    client_id: int = Field(gt=0)
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    is_active: bool = Field(default=True)


class BusinessUnitCreate(BusinessUnitBase):
    pass


class BusinessUnitUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    is_active: bool | None = Field(default=None)


class BusinessUnitOut(BusinessUnitBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


class ListClientsQuery(BaseModel):
    cursor: str | None = None
    limit: int = Field(default=50, ge=1, le=200)


class ListProjectsQuery(BaseModel):
    client_id: int | None = None
    cursor: str | None = None
    limit: int = Field(default=50, ge=1, le=200)


class ListBusinessUnitsQuery(BaseModel):
    client_id: int | None = None
    cursor: str | None = None
    limit: int = Field(default=50, ge=1, le=200)


class ClientPageOut(BaseModel):
    items: list[ClientOut]
    next_cursor: str | None


class ProjectPageOut(BaseModel):
    items: list[ProjectOut]
    next_cursor: str | None


class BusinessUnitPageOut(BaseModel):
    items: list[BusinessUnitOut]
    next_cursor: str | None


class AccountsClientRow(BaseModel):
    tenant_id: str
    client_id: int
    name: str
    description: str | None
    is_active: bool


class ListAccountsClientRequest(BaseModel):
    tenant_id: str
    cursor: str | None = None
    limit: int = Field(default=50, ge=1, le=200)


class ListAccountsClientResponse(BaseModel):
    items: list[AccountsClientRow]
    next_cursor: str | None


class AccountsBusinessUnitRow(BaseModel):
    tenant_id: str
    business_unit_id: int
    client_id: int
    name: str
    description: str | None
    is_active: bool


class ListAccountsBusinessUnitRequest(BaseModel):
    tenant_id: str
    client_id: int | None = None
    cursor: str | None = None
    limit: int = Field(default=50, ge=1, le=200)


class ListAccountsBusinessUnitResponse(BaseModel):
    items: list[AccountsBusinessUnitRow]
    next_cursor: str | None


def encode_cursor(payload: dict[str, object]) -> str:
    return base64.urlsafe_b64encode(json.dumps(payload, sort_keys=True).encode()).decode()


def decode_cursor(cursor: str | None) -> dict[str, object] | None:
    if cursor is None:
        return None
    raw = base64.urlsafe_b64decode(cursor.encode()).decode()
    parsed = json.loads(raw)
    if not isinstance(parsed, dict):
        return None
    return parsed
