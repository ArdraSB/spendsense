"""Endpoints for managing and deactivating user budgets."""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from Backend.Routers.common import get_user_or_404
from Backend.Schemas.budget import BudgetCreate, BudgetResponse, BudgetUpdate
from DB.Models.Budget import Budget
from DB.database import get_db

router = APIRouter(prefix="/budgets", tags=["budgets"])


def _get_owned_budget(db: Session, budget_id: int, user_id: int) -> Budget:
    """Fetch a budget only if it exists and is owned by the supplied user."""
    budget = db.get(Budget, budget_id)
    if budget is None or budget.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Budget not found",
        )
    return budget


@router.post("", response_model=BudgetResponse, status_code=status.HTTP_201_CREATED)
def create_budget(
    budget_data: BudgetCreate,
    db: Session = Depends(get_db),
) -> Budget:
    """Create an active budget after validating its user and date range."""
    get_user_or_404(db, budget_data.user_id)
    budget = Budget(**budget_data.model_dump())
    db.add(budget)
    db.commit()
    db.refresh(budget)
    return budget


@router.get("", response_model=list[BudgetResponse])
def list_budgets(
    user_id: int,
    db: Session = Depends(get_db),
) -> list[Budget]:
    """List budgets belonging to the requested user."""
    get_user_or_404(db, user_id)
    return list(
        db.scalars(
            select(Budget)
            .where(Budget.user_id == user_id)
            .order_by(Budget.budget_id)
        ).all()
    )


@router.get("/{budget_id}", response_model=BudgetResponse)
def get_budget(
    budget_id: int,
    user_id: int,
    db: Session = Depends(get_db),
) -> Budget:
    """Return a budget only to its owning user."""
    get_user_or_404(db, user_id)
    return _get_owned_budget(db, budget_id, user_id)


@router.patch("/{budget_id}", response_model=BudgetResponse)
def update_budget(
    budget_id: int,
    user_id: int,
    budget_data: BudgetUpdate,
    db: Session = Depends(get_db),
) -> Budget:
    """Update selected budget fields while enforcing date-range consistency."""
    get_user_or_404(db, user_id)
    budget = _get_owned_budget(db, budget_id, user_id)
    changes = budget_data.model_dump(exclude_unset=True)
    start_date = changes.get("start_date", budget.start_date)
    end_date = changes.get("end_date", budget.end_date)
    if end_date is not None and end_date < start_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="end_date must be on or after start_date",
        )
    for field, value in changes.items():
        setattr(budget, field, value)
    db.commit()
    db.refresh(budget)
    return budget


@router.patch("/{budget_id}/deactivate", response_model=BudgetResponse)
def deactivate_budget(
    budget_id: int,
    user_id: int,
    db: Session = Depends(get_db),
) -> Budget:
    """Mark a budget inactive while retaining its history."""
    get_user_or_404(db, user_id)
    budget = _get_owned_budget(db, budget_id, user_id)
    budget.is_active = False
    db.commit()
    db.refresh(budget)
    return budget
