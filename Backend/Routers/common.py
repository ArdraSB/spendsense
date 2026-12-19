"""Small shared database lookups used by API routers."""

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from DB.Models.User import User


def get_user_or_404(db: Session, user_id: int) -> User:
    """Fetch a user by primary key or return a consistent API 404."""
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return user
