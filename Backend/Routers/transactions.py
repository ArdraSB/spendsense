"""CRUD endpoints for income and expense transactions."""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from DB.Models.Category import Category
from DB.Models.Transaction import Transaction
from DB.Models.User import User
from DB.database import get_db
from Backend.Schemas.transaction import (
    TransactionCreate,
    TransactionResponse,
    TransactionUpdate,
)

router = APIRouter(prefix="/transactions", tags=["transactions"])


def _validate_references(
    user_id: int,
    category_id: int,
    transaction_type: str,
    db: Session,
) -> None:
    """Ensure the transaction's user and category exist and are compatible."""
    if db.get(User, user_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    category = db.get(Category, category_id)
    if category is None or category.user_id not in (None, user_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found",
        )
    if category.category_type != transaction_type:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Category type must match transaction type",
        )


@router.post(
    "",
    response_model=TransactionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_transaction(
    transaction_data: TransactionCreate,
    db: Session = Depends(get_db),
) -> Transaction:
    """Create a transaction after validating its user and category references."""
    _validate_references(
        transaction_data.user_id,
        transaction_data.category_id,
        transaction_data.transaction_type,
        db,
    )
    transaction = Transaction(**transaction_data.model_dump())
    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    return transaction


@router.get("", response_model=list[TransactionResponse])
def list_transactions(db: Session = Depends(get_db)) -> list[Transaction]:
    """Return all transactions in stable primary-key order."""
    return list(
        db.scalars(
            select(Transaction).order_by(Transaction.transaction_id)
        ).all()
    )


@router.get("/{transaction_id}", response_model=TransactionResponse)
def get_transaction(
    transaction_id: int,
    db: Session = Depends(get_db),
) -> Transaction:
    """Fetch one transaction by its database identifier."""
    transaction = db.get(Transaction, transaction_id)
    if transaction is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found",
        )
    return transaction


@router.put("/{transaction_id}", response_model=TransactionResponse)
def update_transaction(
    transaction_id: int,
    transaction_data: TransactionUpdate,
    db: Session = Depends(get_db),
) -> Transaction:
    """Replace a transaction after validating its updated references."""
    transaction = db.get(Transaction, transaction_id)
    if transaction is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found",
        )

    _validate_references(
        transaction_data.user_id,
        transaction_data.category_id,
        transaction_data.transaction_type,
        db,
    )
    for field, value in transaction_data.model_dump().items():
        setattr(transaction, field, value)
    db.commit()
    db.refresh(transaction)
    return transaction


@router.delete(
    "/{transaction_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_transaction(
    transaction_id: int,
    db: Session = Depends(get_db),
) -> Response:
    """Delete a transaction and return the standard empty 204 response."""
    transaction = db.get(Transaction, transaction_id)
    if transaction is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found",
        )
    db.delete(transaction)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
