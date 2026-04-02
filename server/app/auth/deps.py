from __future__ import annotations

import jwt
from fastapi import Request
from jwt import InvalidTokenError

from app.auth.api_jwt_keys import ApiJwtKeyProviderUnavailable, get_api_jwt_key_provider
from app.auth.models import UserPrincipal
from app.core.exceptions import AppError


async def require_api_user(request: Request) -> UserPrincipal:
    authorization = request.headers.get("Authorization")
    if authorization is None or not authorization.startswith("Bearer "):
        raise AppError("Not authenticated", code="not_authenticated", status_code=401)

    token = authorization.split(" ", 1)[1].strip()
    try:
        header = jwt.get_unverified_header(token)
    except InvalidTokenError as exc:
        raise AppError("Invalid token", code="invalid_token", status_code=401) from exc

    kid = header.get("kid")
    if not isinstance(kid, str) or not kid:
        raise AppError("Missing token kid", code="invalid_token", status_code=401)

    try:
        public_key = await get_api_jwt_key_provider().get_key(kid)
    except ApiJwtKeyProviderUnavailable as exc:
        raise AppError(
            "Token verification key provider unavailable",
            code="auth_key_provider_unavailable",
            status_code=401,
        ) from exc

    if public_key is None:
        raise AppError("Unknown token kid", code="invalid_token", status_code=401)

    try:
        payload = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            options={"require": ["sub", "exp", "tenant_id", "user_id"]},
        )
    except InvalidTokenError as exc:
        raise AppError("Invalid token", code="invalid_token", status_code=401) from exc

    tenant_id_claim = payload.get("tenant_id")
    if not isinstance(tenant_id_claim, str):
        raise AppError("Invalid tenant claim", code="invalid_token", status_code=401)
    tenant_id_claim = tenant_id_claim.strip()
    if not tenant_id_claim:
        raise AppError("Invalid tenant claim", code="invalid_token", status_code=401)
    if tenant_id_claim != payload.get("tenant_id"):
        raise AppError("Invalid tenant claim", code="invalid_token", status_code=401)

    tenant_header = request.headers.get("X-Tenant-Id")
    if tenant_header is None or not tenant_header.strip():
        raise AppError("Missing tenant context", code="missing_tenant_context", status_code=400)
    if tenant_header.strip() != tenant_id_claim:
        raise AppError(
            "Tenant header does not match token tenant",
            code="tenant_context_mismatch",
            status_code=403,
        )

    user_id_claim = payload.get("user_id")
    if isinstance(user_id_claim, str) and user_id_claim.isdigit():
        user_id = int(user_id_claim)
    elif isinstance(user_id_claim, int):
        user_id = user_id_claim
    else:
        raise AppError("Invalid user_id claim", code="invalid_token", status_code=401)
    if user_id <= 0:
        raise AppError("Invalid user_id claim", code="invalid_token", status_code=401)

    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject.strip():
        raise AppError("Invalid subject claim", code="invalid_token", status_code=401)
    subject = subject.strip()
    email = payload.get("email")
    full_name = payload.get("full_name")
    principal = UserPrincipal(
        id=user_id,
        email=email if isinstance(email, str) and email else f"{subject}@token.local",
        full_name=full_name if isinstance(full_name, str) and full_name else subject,
    )
    request.state.user = principal
    return principal
