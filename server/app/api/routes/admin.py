from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session
from app.api.utils import to_model, to_models
from app.auth.admin_jwt import require_admin_jwt
from app.auth.api_tokens import ApiTokenIssuerUnavailable, issue_api_token
from app.auth.models import UserPrincipal
from app.core.config import get_settings
from app.services import auth as auth_service
from app.services import users as user_service

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_admin_jwt)])


class AdminUserCreate(BaseModel):
    email: EmailStr
    full_name: str | None = None


class AdminUserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    full_name: str
    is_active: bool


class AdminImpersonate(BaseModel):
    email: EmailStr
    full_name: str | None = None


class AdminImpersonateOut(BaseModel):
    access_token: str
    token_type: str
    expires_in: int
    tenant_id: str


def _require_test_domain(email: str) -> None:
    domain = get_settings().test_user_domain.strip().lower()
    if not domain:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Test user domain is not configured",
        )
    if not email.lower().endswith(f"@{domain}"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email domain not allowed for test users",
        )


@router.get("/users", response_model=list[AdminUserOut])
async def list_users(session: AsyncSession = Depends(db_session)) -> list[AdminUserOut]:
    domain = get_settings().test_user_domain.strip().lower()
    users = await user_service.list_users_by_domain(session, domain)
    return to_models(AdminUserOut, users)


@router.post("/users", response_model=AdminUserOut)
async def create_user(
    payload: AdminUserCreate, session: AsyncSession = Depends(db_session)
) -> AdminUserOut:
    _require_test_domain(str(payload.email))
    user = await auth_service.get_or_create_email_user(
        session=session,
        email=str(payload.email),
        full_name=payload.full_name,
    )
    return to_model(AdminUserOut, user)


@router.post("/impersonate", response_model=AdminImpersonateOut)
async def impersonate(
    payload: AdminImpersonate,
    session: AsyncSession = Depends(db_session),
) -> AdminImpersonateOut:
    _require_test_domain(str(payload.email))
    user = await auth_service.get_or_create_email_user(
        session=session,
        email=str(payload.email),
        full_name=payload.full_name,
    )
    principal = UserPrincipal(id=user.id, email=user.email, full_name=user.full_name)
    tenant_id = "tenant-test"
    try:
        token = issue_api_token(user=principal, tenant_id=tenant_id, subject="admin-impersonate")
    except ApiTokenIssuerUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                f"{exc} Required env vars: API_JWT_PRIVATE_KEY_B64 (or API_JWT_PRIVATE_KEY) "
                "and API_JWT_PRIVATE_KEY_KID."
            ),
        ) from exc
    return AdminImpersonateOut(**token)
