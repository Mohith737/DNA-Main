from __future__ import annotations

import base64
from dataclasses import dataclass

import jwt
from fastapi import Header, HTTPException, status
from jwt import InvalidTokenError

from app.core.config import get_settings


@dataclass(frozen=True)
class AdminPrincipal:
    subject: str | None
    kid: str


def _load_public_keys() -> dict[str, str]:
    settings = get_settings()
    key_map: dict[str, str] = {}
    for entry in settings.admin_jwt_public_keys:
        try:
            decoded = base64.b64decode(entry.key)
            key_map[entry.kid] = decoded.decode("utf-8")
        except (ValueError, UnicodeDecodeError) as exc:
            raise RuntimeError(f"Invalid ADMIN_JWT_PUBLIC_KEYS entry for kid={entry.kid}") from exc
    return key_map


def require_admin_jwt(authorization: str | None = Header(default=None)) -> AdminPrincipal:
    settings = get_settings()
    if not settings.allow_impersonate:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing admin token",
        )

    token = authorization.split(" ", 1)[1].strip()
    try:
        header = jwt.get_unverified_header(token)
    except InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token"
        ) from exc

    kid = header.get("kid")
    if not isinstance(kid, str) or not kid:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing kid")

    key_map = _load_public_keys()
    public_key = key_map.get(kid)
    if not public_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unknown kid")

    try:
        payload = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            options={"require": ["exp"]},
        )
    except InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token"
        ) from exc

    subject = payload.get("sub")
    if subject is not None and not isinstance(subject, str):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid subject")

    return AdminPrincipal(subject=subject, kid=kid)
