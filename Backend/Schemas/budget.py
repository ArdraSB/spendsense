"""Pydantic request and response models for personal budgets."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class BudgetCreate(BaseModel):
    """Fields required to create a budget for one user."""

    user_id: int = Field(gt=0)
    amount: int = Field(gt=0)
    period_type: Literal["daily", "weekly", "monthly"]
    start_date: date
    end_date: date | None = None

    @model_validator(mode="after")
    def validate_date_range(self) -> "BudgetCreate":
        """Reject an end date that occurs before the budget starts."""
        if self.end_date is not None and self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date")
        return self


class BudgetUpdate(BaseModel):
    """Optional budget fields accepted by the partial update endpoint."""

    amount: int | None = Field(default=None, gt=0)
    period_type: Literal["daily", "weekly", "monthly"] | None = None
    start_date: date | None = None
    end_date: date | None = None

    @model_validator(mode="after")
    def validate_update(self) -> "BudgetUpdate":
        """Require valid non-null changes and validate dates when both are given."""
        if not self.model_fields_set:
            raise ValueError("At least one budget field must be provided")
        for field in ("amount", "period_type", "start_date"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        if (
            self.start_date is not None
            and self.end_date is not None
            and self.end_date < self.start_date
        ):
            raise ValueError("end_date must be on or after start_date")
        return self


class BudgetResponse(BaseModel):
    """Budget data returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    budget_id: int
    user_id: int
    amount: int
    period_type: Literal["daily", "weekly", "monthly"]
    start_date: date
    end_date: date | None
    is_active: bool
    created_at: datetime
    updated_at: datetime
