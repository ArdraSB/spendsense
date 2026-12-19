"""Create the SQLite tables declared by the SQLAlchemy model modules."""

from DB.Models.Budget import Budget  # noqa: F401
from DB.Models.Category import Category  # noqa: F401
from DB.Models.Transaction import Transaction  # noqa: F401
from DB.Models.User import User  # noqa: F401
from DB.database import Base, engine


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


if __name__ == "__main__":
    init_db()
