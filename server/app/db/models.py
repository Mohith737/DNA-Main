"""ORM model registry.

This module re-exports domain-owned and platform-shared models so SQLAlchemy
metadata is assembled in one place for migrations and imports.
"""

from app.domains.accounts.models import BusinessUnit, Client, Project
from app.domains.platform.models import User
from app.domains.timesheets.models import TimesheetEntry, TimesheetStatus, TimesheetWeek
from app.platform.persistence.models import (
    AuditLog,
    IdempotencyRecord,
    IdempotencyStatus,
    NotificationDelivery,
    NotificationDeliveryStatus,
    OutboxEvent,
    OutboxStatus,
)

__all__ = [
    "AuditLog",
    "BusinessUnit",
    "Client",
    "IdempotencyRecord",
    "IdempotencyStatus",
    "NotificationDelivery",
    "NotificationDeliveryStatus",
    "OutboxEvent",
    "OutboxStatus",
    "Project",
    "TimesheetEntry",
    "TimesheetStatus",
    "TimesheetWeek",
    "User",
]
