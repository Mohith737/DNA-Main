"""
Custom Pydantic validators for the application.

This module demonstrates validation best practices for interns:
- Field constraints (min/max length, ranges)
- Custom validators using field_validator
- Regex patterns for structured data
- Business rule validation

Validators are reusable across multiple schemas and can be imported
from any model that needs them.
"""

from __future__ import annotations

from datetime import date


def validate_work_date_not_future(v: date) -> date:
    """
    Validates that work date is not in the future.

    Business rule: Cannot log time for future dates.

    Args:
        v: The date to validate

    Returns:
        The validated date

    Raises:
        ValueError: If date is in the future
    """
    if v > date.today():
        raise ValueError("Work date cannot be in the future")
    return v


def validate_description_no_leading_trailing_spaces(v: str | None) -> str | None:
    """
    Validates description doesn't have leading/trailing spaces.

    Data quality rule: Trim whitespace to maintain clean data.

    Args:
        v: The description string to validate

    Returns:
        The validated description

    Raises:
        ValueError: If description has leading or trailing spaces
    """
    if v is not None and v != v.strip():
        raise ValueError("Description should not have leading or trailing spaces")
    return v
