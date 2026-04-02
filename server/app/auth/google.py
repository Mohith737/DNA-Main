from __future__ import annotations

from functools import lru_cache

from authlib.integrations.starlette_client import OAuth, OAuthError
from fastapi import HTTPException, Request, status
from loguru import logger
from pydantic import BaseModel

from app.core.config import get_settings


class GoogleProfile(BaseModel):
    email: str
    full_name: str
    sub: str


@lru_cache
def _oauth() -> OAuth:
    settings = get_settings()
    if not settings.google_client_id or not settings.google_client_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google OAuth not configured",
        )
    oauth = OAuth()
    oauth.register(
        name="google",
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret,
        server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
        client_kwargs={"scope": "openid email profile"},
    )
    return oauth


def google_client() -> OAuth:
    return _oauth()


async def fetch_google_profile(request: Request) -> GoogleProfile:
    client = google_client().create_client("google")
    if client is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google OAuth not configured",
        )
    try:
        token = await client.authorize_access_token(request)
    except OAuthError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"OAuth exchange failed: {exc.error}",
        ) from exc
    token_keys = list(token.keys()) if hasattr(token, "keys") else []
    logger.info("Google OAuth token response keys={keys}", keys=token_keys)

    # Starlette OAuth2 client already parses id_token into token["userinfo"] when present.
    profile = token.get("userinfo")
    if profile is None:
        # Fallback to userinfo when id_token is missing from the token response.
        try:
            profile = await client.userinfo(token=token)
        except Exception as exc:  # pragma: no cover - defensive fallback
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to fetch profile (userinfo)",
            ) from exc

    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to fetch profile",
        )
    return GoogleProfile(
        email=profile.get("email", ""),
        full_name=profile.get("name", ""),
        sub=profile.get("sub", profile.get("email", "")),
    )
