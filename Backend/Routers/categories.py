"""Endpoints for creating, listing, retrieving, and deleting categories."""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from Backend.Routers.common import get_user_or_404
from Backend.Schemas.category import CategoryCreate, CategoryResponse
from DB.Models.Category import Category
from DB.Models.Transaction import Transaction
from DB.database import get_db

router = APIRouter(prefix="/categories", tags=["categories"])


@router.post("", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
def create_category(
    category_data: CategoryCreate,
    db: Session = Depends(get_db),
) -> Category:
    """Create a user-owned category after validating its owner."""
    get_user_or_404(db, category_data.user_id)
    category = Category(**category_data.model_dump())
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


@router.get("", response_model=list[CategoryResponse])
def list_categories(
    user_id: int,
    db: Session = Depends(get_db),
) -> list[Category]:
    """List a user's categories together with shared default categories."""
    get_user_or_404(db, user_id)
    return list(
        db.scalars(
            select(Category)
            .where((Category.user_id == user_id) | (Category.user_id.is_(None)))
            .order_by(Category.category_id)
        ).all()
    )


@router.get("/{category_id}", response_model=CategoryResponse)
def get_category(
    category_id: int,
    user_id: int,
    db: Session = Depends(get_db),
) -> Category:
    """Return a category only when it is shared or belongs to the requesting user."""
    get_user_or_404(db, user_id)
    category = db.get(Category, category_id)
    if category is None or category.user_id not in (None, user_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found",
        )
    return category


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(
    category_id: int,
    user_id: int,
    db: Session = Depends(get_db),
) -> Response:
    """Delete an unused user-owned category without affecting shared defaults."""
    category = get_category(category_id, user_id, db)
    if category.user_id is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Default categories cannot be deleted",
        )
    if db.scalar(
        select(Transaction.transaction_id)
        .where(Transaction.category_id == category_id)
        .limit(1)
    ) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Category cannot be deleted while transactions use it",
        )
    db.delete(category)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Category cannot be deleted while transactions use it",
        ) from error
    return Response(status_code=status.HTTP_204_NO_CONTENT)
