"""FastAPI application setup and registration of the backend's API routers."""

from fastapi import FastAPI

from DB.Models.Budget import Budget  # noqa: F401
from DB.Models.Category import Category  # noqa: F401
from DB.Models.Transaction import Transaction  # noqa: F401
from DB.Models.User import User  # noqa: F401
from Backend.Routers.budgets import router as budgets_router
from Backend.Routers.categories import router as categories_router
from Backend.Routers.transactions import router as transactions_router
from Backend.Routers.users import router as users_router

app = FastAPI(title="Xpnd API")
app.include_router(users_router)
app.include_router(categories_router)
app.include_router(budgets_router)
app.include_router(transactions_router)


@app.get("/")
def home() -> dict[str, str]:
    """Provide a simple health message and point developers to the API docs."""
    return {"message": "Welcome! Go to /docs to test the API."}
