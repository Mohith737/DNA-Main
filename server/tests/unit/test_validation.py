"""
Unit tests for Pydantic validators.

Tests custom validators and Field constraints to ensure
validation logic works correctly in isolation.
"""

from __future__ import annotations

from datetime import date, timedelta

import pytest
from pydantic import BaseModel, EmailStr, Field, ValidationError

from app.core.validators import (
    validate_description_no_leading_trailing_spaces,
    validate_work_date_not_future,
)


class TestWorkDateValidator:
    """Tests for work date validation."""

    def test_work_date_today_is_valid(self) -> None:
        """Test that today's date is valid."""
        result = validate_work_date_not_future(date.today())
        assert result == date.today()

    def test_work_date_past_is_valid(self) -> None:
        """Test that past dates are valid."""
        past_date = date.today() - timedelta(days=7)
        result = validate_work_date_not_future(past_date)
        assert result == past_date

    def test_work_date_future_raises_error(self) -> None:
        """Test that future dates raise ValueError."""
        future_date = date.today() + timedelta(days=1)
        with pytest.raises(ValueError, match="cannot be in the future"):
            validate_work_date_not_future(future_date)


class TestDescriptionValidator:
    """Tests for description validation."""

    def test_description_none_is_valid(self) -> None:
        """Test that None description is valid."""
        result = validate_description_no_leading_trailing_spaces(None)
        assert result is None

    def test_description_no_spaces_is_valid(self) -> None:
        """Test that description without leading/trailing spaces is valid."""
        desc = "Valid description"
        result = validate_description_no_leading_trailing_spaces(desc)
        assert result == desc

    def test_description_leading_space_raises_error(self) -> None:
        """Test that leading spaces raise ValueError."""
        desc = " Invalid description"
        with pytest.raises(ValueError, match="leading or trailing spaces"):
            validate_description_no_leading_trailing_spaces(desc)

    def test_description_trailing_space_raises_error(self) -> None:
        """Test that trailing spaces raise ValueError."""
        desc = "Invalid description "
        with pytest.raises(ValueError, match="leading or trailing spaces"):
            validate_description_no_leading_trailing_spaces(desc)

    def test_description_both_spaces_raise_error(self) -> None:
        """Test that both leading and trailing spaces raise ValueError."""
        desc = " Invalid description "
        with pytest.raises(ValueError, match="leading or trailing spaces"):
            validate_description_no_leading_trailing_spaces(desc)


class TestEmailValidation:
    """Tests for email field validation."""

    class LoginModel(BaseModel):
        email: EmailStr

    def test_valid_email_passes(self) -> None:
        """Test that valid email is accepted."""
        model = self.LoginModel(email="user@example.com")
        assert model.email == "user@example.com"

    def test_invalid_email_no_at_sign_fails(self) -> None:
        """Test that email without @ sign fails."""
        with pytest.raises(ValidationError):
            self.LoginModel(email="userexample.com")

    def test_invalid_email_no_domain_fails(self) -> None:
        """Test that email without domain fails."""
        with pytest.raises(ValidationError):
            self.LoginModel(email="user@")

    def test_invalid_email_no_local_part_fails(self) -> None:
        """Test that email without local part fails."""
        with pytest.raises(ValidationError):
            self.LoginModel(email="@example.com")


class TestPasswordValidation:
    """Tests for password field validation."""

    class LoginModel(BaseModel):
        password: str = Field(min_length=8, max_length=128)

    def test_valid_password_passes(self) -> None:
        """Test that valid password is accepted."""
        model = self.LoginModel(password="securepass123")
        assert model.password == "securepass123"

    def test_password_too_short_fails(self) -> None:
        """Test that password less than 8 chars fails."""
        with pytest.raises(ValidationError, match="at least 8 characters"):
            self.LoginModel(password="short")

    def test_password_empty_fails(self) -> None:
        """Test that empty password fails."""
        with pytest.raises(ValidationError):
            self.LoginModel(password="")

    def test_password_too_long_fails(self) -> None:
        """Test that password more than 128 chars fails."""
        with pytest.raises(ValidationError, match="at most 128 characters"):
            self.LoginModel(password="a" * 129)


class TestMinutesValidation:
    """Tests for minutes field validation."""

    class TimesheetModel(BaseModel):
        minutes: int = Field(ge=1, le=1440)

    def test_valid_minutes_1_passes(self) -> None:
        """Test that 1 minute is valid."""
        model = self.TimesheetModel(minutes=1)
        assert model.minutes == 1

    def test_valid_minutes_480_passes(self) -> None:
        """Test that 480 minutes (8 hours) is valid."""
        model = self.TimesheetModel(minutes=480)
        assert model.minutes == 480

    def test_valid_minutes_1440_passes(self) -> None:
        """Test that 1440 minutes (24 hours) is valid."""
        model = self.TimesheetModel(minutes=1440)
        assert model.minutes == 1440

    def test_minutes_0_fails(self) -> None:
        """Test that 0 minutes fails."""
        with pytest.raises(ValidationError, match="greater than or equal to 1"):
            self.TimesheetModel(minutes=0)

    def test_minutes_negative_fails(self) -> None:
        """Test that negative minutes fails."""
        with pytest.raises(ValidationError):
            self.TimesheetModel(minutes=-1)

    def test_minutes_too_large_fails(self) -> None:
        """Test that minutes > 1440 fails."""
        with pytest.raises(ValidationError, match="less than or equal to 1440"):
            self.TimesheetModel(minutes=1441)


class TestNameValidation:
    """Tests for name field validation."""

    class ClientModel(BaseModel):
        name: str = Field(min_length=1, max_length=200)

    def test_valid_name_passes(self) -> None:
        """Test that valid name is accepted."""
        model = self.ClientModel(name="Acme Inc")
        assert model.name == "Acme Inc"

    def test_name_max_length_passes(self) -> None:
        """Test that name at max length is accepted."""
        long_name = "a" * 200
        model = self.ClientModel(name=long_name)
        assert model.name == long_name

    def test_name_empty_fails(self) -> None:
        """Test that empty name fails."""
        with pytest.raises(ValidationError, match="at least 1 character"):
            self.ClientModel(name="")

    def test_name_too_long_fails(self) -> None:
        """Test that name exceeding max length fails."""
        with pytest.raises(ValidationError, match="at most 200 characters"):
            self.ClientModel(name="a" * 201)


class TestProjectIDValidation:
    """Tests for project ID field validation."""

    class ProjectModel(BaseModel):
        project_id: int = Field(gt=0)

    def test_valid_project_id_passes(self) -> None:
        """Test that positive project ID is accepted."""
        model = self.ProjectModel(project_id=1)
        assert model.project_id == 1

    def test_project_id_0_fails(self) -> None:
        """Test that project ID 0 fails (must be > 0)."""
        with pytest.raises(ValidationError, match="greater than 0"):
            self.ProjectModel(project_id=0)

    def test_project_id_negative_fails(self) -> None:
        """Test that negative project ID fails."""
        with pytest.raises(ValidationError):
            self.ProjectModel(project_id=-1)
