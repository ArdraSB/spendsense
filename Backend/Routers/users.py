"""User registration and profile endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from Backend.Routers.common import get_user_or_404
from Backend.Schemas.user import UserCreate, UserResponse, UserUpdate
from Backend.Services.passwords import hash_password
from DB.Models.User import User
from DB.database import get_db

router = APIRouter(prefix="/users", tags=["users"])


def _is_duplicate_email_error(error: IntegrityError) -> bool:
    return str(error.orig) == "UNIQUE constraint failed: users.email"


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(user_data: UserCreate, db: Session = Depends(get_db)) -> User:
    """Register a user and persist only a salted password hash."""
    user = User(
        name=user_data.name,
        email=str(user_data.email).lower(),
        password_hash=hash_password(user_data.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        if _is_duplicate_email_error(error):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A user with this email already exists",
            ) from error
        raise
    db.refresh(user)
    return user


@router.get("/{user_id}", response_model=UserResponse)
def get_user(user_id: int, db: Session = Depends(get_db)) -> User:
    """Return one user's public profile."""
    return get_user_or_404(db, user_id)


@router.patch("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    user_data: UserUpdate,
    db: Session = Depends(get_db),
) -> User:
    """Apply the supplied profile changes, hashing a replacement password."""
    user = get_user_or_404(db, user_id)
    changes = user_data.model_dump(exclude_unset=True)
    if "password" in changes:
        changes["password_hash"] = hash_password(changes.pop("password"))
    if "email" in changes:
        changes["email"] = str(changes["email"]).lower()

    for field, value in changes.items():
        setattr(user, field, value)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        if _is_duplicate_email_error(error):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A user with this email already exists",
            ) from error
        raise
    db.refresh(user)
    return user


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id: int, db: Session = Depends(get_db)) -> Response:
    """Delete an unused user; dependent records prevent accidental data loss."""
    user = get_user_or_404(db, user_id)
    db.delete(user)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User cannot be deleted while related records exist",
        ) from error
    return Response(status_code=status.HTTP_204_NO_CONTENT)
