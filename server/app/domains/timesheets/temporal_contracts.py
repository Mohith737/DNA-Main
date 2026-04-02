from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TimesheetWorkflowInput:
    tenant_id: str
    user_id: int
    week_start: str
    event_name: str
    correlation_id: str
    reminder_delay_seconds: int = 300


@dataclass(frozen=True)
class TimesheetWorkflowPayload:
    tenant_id: str
    user_id: int
    week_start: str
    source_event_name: str
    correlation_id: str
