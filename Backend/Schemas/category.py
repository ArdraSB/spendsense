"""Pydantic request and response models for transaction categories."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CategoryCreate(BaseModel):
    """Fields for creating a category owned by an existing user."""

    user_id: int = Field(gt=0)
    name: str = Field(min_length=1, max_length=80)
    category_type: Literal["income", "expense"]


class CategoryResponse(BaseModel):
    """Category data exposed by the API."""

    model_config = ConfigDict(from_attributes=True)

    category_id: int
    user_id: int | None
    name: str
    category_type: Literal["income", "expense"]
    is_default: bool
    created_at: datetime
