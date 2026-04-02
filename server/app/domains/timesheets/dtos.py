from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.validators import (
    validate_description_no_leading_trailing_spaces,
    validate_work_date_not_future,
)
from app.domains.timesheets.read_contracts_dtos import (
    ListTimeTimesheetEntryRollupRequest,
    ListTimeTimesheetEntryRollupResponse,
    ListTimeTimesheetStatusRequest,
    ListTimeTimesheetStatusResponse,
    TimeTimesheetEntryRollupRow,
    TimeTimesheetStatusRow,
)


class TimesheetEntryBase(BaseModel):
    project_id: int = Field(gt=0, description="Project ID (must be positive)")
    work_date: date = Field(description="Date of work (cannot be in future)")
    minutes: int = Field(ge=1, le=1440, description="Duration in minutes (1-1440)")
    description: str | None = Field(default=None, min_length=1, max_length=500)

    @field_validator("work_date")
    @classmethod
    def validate_work_date(cls, v: date) -> date:
        return validate_work_date_not_future(v)

    @field_validator("description")
    @classmethod
    def validate_description(cls, v: str | None) -> str | None:
        return validate_description_no_leading_trailing_spaces(v)


class TimesheetEntryCreate(TimesheetEntryBase):
    pass


class TimesheetEntryUpdate(BaseModel):
    minutes: int | None = Field(default=None, ge=1, le=1440)
    description: str | None = Field(default=None, min_length=1, max_length=500)

    @field_validator("description")
    @classmethod
    def validate_description(cls, v: str | None) -> str | None:
        return validate_description_no_leading_trailing_spaces(v)


class TimesheetEntryOut(TimesheetEntryBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int


class TimesheetWeekOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    week_start: date
    status: str


class WeekTransitionPayload(BaseModel):
    reason: str | None = Field(default=None, min_length=1, max_length=500)


class ListEntriesQuery(BaseModel):
    user_id: int = Field(gt=0)
    from_date: date
    to_date: date


class GetEntryQuery(BaseModel):
    user_id: int = Field(gt=0)
    entry_id: int = Field(gt=0)


class CreateEntryCommand(BaseModel):
    user_id: int = Field(gt=0)
    project_id: int = Field(gt=0)
    work_date: date
    minutes: int = Field(ge=1, le=1440)
    description: str | None = Field(default=None, min_length=1, max_length=500)

    @field_validator("work_date")
    @classmethod
    def validate_work_date_cmd(cls, v: date) -> date:
        return validate_work_date_not_future(v)

    @field_validator("description")
    @classmethod
    def validate_description_cmd(cls, v: str | None) -> str | None:
        return validate_description_no_leading_trailing_spaces(v)


class UpdateEntryCommand(BaseModel):
    user_id: int = Field(gt=0)
    entry_id: int = Field(gt=0)
    minutes: int | None = Field(default=None, ge=1, le=1440)
    description: str | None = Field(default=None, min_length=1, max_length=500)

    @field_validator("description")
    @classmethod
    def validate_description_update_cmd(cls, v: str | None) -> str | None:
        return validate_description_no_leading_trailing_spaces(v)


class DeleteEntryCommand(BaseModel):
    user_id: int = Field(gt=0)
    entry_id: int = Field(gt=0)


class ListWeeksQuery(BaseModel):
    user_id: int = Field(gt=0)
    from_date: date
    to_date: date


class WeekTransitionCommand(BaseModel):
    user_id: int = Field(gt=0)
    week_start: date


__all__ = [
    "CreateEntryCommand",
    "DeleteEntryCommand",
    "GetEntryQuery",
    "ListEntriesQuery",
    "ListWeeksQuery",
    "ListTimeTimesheetEntryRollupRequest",
    "ListTimeTimesheetEntryRollupResponse",
    "ListTimeTimesheetStatusRequest",
    "ListTimeTimesheetStatusResponse",
    "TimeTimesheetEntryRollupRow",
    "TimeTimesheetStatusRow",
    "TimesheetEntryBase",
    "TimesheetEntryCreate",
    "TimesheetEntryOut",
    "TimesheetEntryUpdate",
    "TimesheetWeekOut",
    "UpdateEntryCommand",
    "WeekTransitionCommand",
    "WeekTransitionPayload",
]
