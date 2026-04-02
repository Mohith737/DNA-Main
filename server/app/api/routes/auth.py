from __future__ import annotations

from typing import cast

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session
from app.auth.api_tokens import ApiTokenIssuerUnavailable, issue_api_token
from app.auth.deps import require_api_user
from app.auth.google import fetch_google_profile, google_client
from app.auth.models import UserPrincipal
from app.core.config import get_settings
from app.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/login/google")
async def login_google(request: Request) -> RedirectResponse:
    settings = get_settings()
    redirect_url = f"{settings.resolved_base_url.rstrip('/')}/auth/oauth/callback"
    if not redirect_url:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google OAuth not configured",
        )
    client = google_client().create_client("google")
    if client is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google OAuth not configured",
        )
    return cast(RedirectResponse, await client.authorize_redirect(request, redirect_url))


@router.get("/oauth/callback")
async def oauth_callback(
    request: Request, session: AsyncSession = Depends(db_session)
) -> RedirectResponse:
    google_user = await fetch_google_profile(request)
    user = await auth_service.get_or_create_oauth_user(
        session=session,
        email=google_user.email,
        full_name=google_user.full_name,
        oauth_sub=google_user.sub,
    )
    principal = UserPrincipal(id=user.id, email=user.email, full_name=user.full_name)
    tenant_id = "tenant-test"
    try:
        token = issue_api_token(user=principal, tenant_id=tenant_id, subject="oauth")
    except ApiTokenIssuerUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc
    redirect_target = get_settings().post_login_redirect or "/"
    separator = "&" if "?" in redirect_target else "?"
    return RedirectResponse(
        url=(
            f"{redirect_target}{separator}access_token={token['access_token']}"
            f"&token_type={token['token_type']}&expires_in={token['expires_in']}"
            f"&tenant_id={token['tenant_id']}"
        ),
        status_code=307,
    )


@router.post("/logout")
async def logout() -> dict[str, str]:
    redirect_target = get_settings().post_logout_redirect or "/"
    return {"redirect": redirect_target}


@router.get("/me")
async def me(user: UserPrincipal = Depends(require_api_user)) -> UserPrincipal:
    return user
