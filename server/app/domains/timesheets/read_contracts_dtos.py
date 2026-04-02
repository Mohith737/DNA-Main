from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field


class TimeTimesheetStatusRow(BaseModel):
    user_id: int
    week_start: date
    status: str
    total_minutes: int
    entry_count: int


class ListTimeTimesheetStatusRequest(BaseModel):
    tenant_id: str
    user_id: int | None = None
    cursor: str | None = None
    limit: int = Field(default=50, ge=1, le=200)


class ListTimeTimesheetStatusResponse(BaseModel):
    items: list[TimeTimesheetStatusRow]
    next_cursor: str | None


class TimeTimesheetEntryRollupRow(BaseModel):
    user_id: int
    week_start: date
    project_id: int
    total_minutes: int
    entry_count: int


class ListTimeTimesheetEntryRollupRequest(BaseModel):
    tenant_id: str
    user_id: int | None = None
    cursor: str | None = None
    limit: int = Field(default=50, ge=1, le=200)


class ListTimeTimesheetEntryRollupResponse(BaseModel):
    items: list[TimeTimesheetEntryRollupRow]
    next_cursor: str | None
