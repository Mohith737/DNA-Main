from __future__ import annotations

import base64
from datetime import UTC, datetime, timedelta

import jwt

from app.auth.models import UserPrincipal
from app.core.config import Settings, get_settings


class ApiTokenIssuerUnavailable(RuntimeError):
    pass


def _looks_like_private_pem(value: str) -> bool:
    return "BEGIN PRIVATE KEY" in value and "END PRIVATE KEY" in value


def validate_api_token_issuer_config(settings: Settings) -> None:
    private_key = settings.api_jwt_private_key
    if private_key is not None and not private_key.strip():
        private_key = None
    if private_key and not _looks_like_private_pem(private_key):
        raise ApiTokenIssuerUnavailable("API_JWT_PRIVATE_KEY does not look like a PEM private key.")
    if private_key is None and settings.api_jwt_private_key_b64:
        try:
            private_key = base64.b64decode(settings.api_jwt_private_key_b64).decode("utf-8")
        except (ValueError, UnicodeDecodeError) as exc:
            raise ApiTokenIssuerUnavailable(
                "API_JWT_PRIVATE_KEY_B64 is invalid base64 PEM data. "
                "Set API_JWT_PRIVATE_KEY_B64 to base64-encoded PEM, or use API_JWT_PRIVATE_KEY."
            ) from exc
        if not _looks_like_private_pem(private_key):
            raise ApiTokenIssuerUnavailable(
                "API_JWT_PRIVATE_KEY_B64 is invalid base64 PEM data. "
                "Set API_JWT_PRIVATE_KEY_B64 to base64-encoded PEM, or use API_JWT_PRIVATE_KEY."
            )

    if not private_key or not settings.api_jwt_private_key_kid:
        raise ApiTokenIssuerUnavailable(
            "API token issuing is not configured. Set API_JWT_PRIVATE_KEY_B64 "
            "(or API_JWT_PRIVATE_KEY) and API_JWT_PRIVATE_KEY_KID."
        )


def issue_api_token(
    *, user: UserPrincipal, tenant_id: str, subject: str | None = None
) -> dict[str, object]:
    settings = get_settings()
    validate_api_token_issuer_config(settings)
    private_key = settings.api_jwt_private_key
    if private_key is None and settings.api_jwt_private_key_b64:
        private_key = base64.b64decode(settings.api_jwt_private_key_b64).decode("utf-8")

    now = datetime.now(UTC)
    expires_at = now + timedelta(seconds=settings.api_jwt_ttl_seconds)
    payload = {
        "sub": subject or user.email,
        "user_id": user.id,
        "tenant_id": tenant_id,
        "email": user.email,
        "full_name": user.full_name,
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(
        payload,
        private_key,
        algorithm="RS256",
        headers={"kid": settings.api_jwt_private_key_kid},
    )
    return {
        "access_token": token,
        "token_type": "Bearer",
        "expires_in": settings.api_jwt_ttl_seconds,
        "tenant_id": tenant_id,
    }
