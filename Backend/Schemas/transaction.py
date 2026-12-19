"""Pydantic request and response models for transactions."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class TransactionCreate(BaseModel):
    """Fields required to record an income or expense transaction."""

    user_id: int
    category_id: int
    transaction_type: Literal["income", "expense"]
    amount: int = Field(gt=0)
    description: str
    transaction_date: date
    payment_method: Literal["UPI", "Cash", "Card"]
    notes: str | None = None


class TransactionUpdate(TransactionCreate):
    """Fields required to replace an existing transaction."""


class TransactionResponse(TransactionCreate):
    model_config = ConfigDict(from_attributes=True) 

    transaction_id: int
    created_at: datetime
    updated_at: datetime
