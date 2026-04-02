from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.routes import admin, auth, health
from app.auth.deps import require_api_user
from app.domains.accounts import api as accounts_api
from app.domains.timesheets import api as timesheets_api

public_router = APIRouter()
public_router.include_router(health.router)
public_router.include_router(auth.router)

api_router = APIRouter(prefix="/api/v1", dependencies=[Depends(require_api_user)])
api_router.include_router(accounts_api.router, tags=["accounts"])
api_router.include_router(timesheets_api.router, prefix="/timesheets", tags=["timesheets"])

root_router = APIRouter()
root_router.include_router(public_router)
root_router.include_router(admin.router)
root_router.include_router(api_router)
