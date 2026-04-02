from __future__ import annotations

from pydantic import BaseModel


class UserPrincipal(BaseModel):
    id: int
    email: str
    full_name: str
