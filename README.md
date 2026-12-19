# SpendSense

SpendSense is a personal-finance project with a Python backend for managing users, income and expense transactions, categories, and budgets. The current implementation is a REST API built with FastAPI, SQLAlchemy, and SQLite.

## Implemented

- User profile registration, retrieval, update, and deletion. Passwords are stored as salted hashes and are not returned in API responses.
- Income and expense transaction creation, retrieval, update, and deletion.
- User-owned and shared categories. Categories in use by transactions and shared default categories cannot be deleted.
- User-owned budgets with daily, weekly, or monthly periods, optional end dates, updates, and deactivation.
- SQLite persistence, SQLAlchemy models, and database constraints for the financial records.
- Interactive API documentation through FastAPI.
- API tests using an isolated in-memory SQLite database.

There is currently no frontend application, login/session authentication, financial-summary service, or AI integration in the codebase. Those items appear in the project notes as planned work, not implemented features.

## Project layout

```text
Backend/       FastAPI app, routes, schemas, password service, and API tests
DB/            SQLAlchemy models and SQLite connection setup
Docs/          Project diagrams
Notes/         Project notes
requirements.txt
```

## Requirements

- Python 3.10 or later
- Dependencies listed in `requirements.txt`

## Setup and run

From the project root, create and activate a virtual environment, then install the dependencies:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Create the SQLite tables and start the API:

```powershell
python -m Backend.init_db
uvicorn Backend.main:app --reload
```

The API is available at `http://127.0.0.1:8000`. Open `http://127.0.0.1:8000/docs` for the interactive Swagger UI or `http://127.0.0.1:8000/redoc` for ReDoc. The database is created at `DB/xpnd.sqlite3`.

## API endpoints

| Area | Available operations |
| --- | --- |
| Users | `POST /users`, `GET /users/{user_id}`, `PATCH /users/{user_id}`, `DELETE /users/{user_id}` |
| Categories | `POST /categories`, `GET /categories?user_id=...`, `GET /categories/{category_id}?user_id=...`, `DELETE /categories/{category_id}?user_id=...` |
| Budgets | `POST /budgets`, `GET /budgets?user_id=...`, `GET /budgets/{budget_id}?user_id=...`, `PATCH /budgets/{budget_id}?user_id=...`, `PATCH /budgets/{budget_id}/deactivate?user_id=...` |
| Transactions | `POST /transactions`, `GET /transactions`, `GET /transactions/{transaction_id}`, `PUT /transactions/{transaction_id}`, `DELETE /transactions/{transaction_id}` |

The root endpoint (`GET /`) returns a welcome message linking to the API documentation. Request and response schemas, validation rules, and status codes are available in `/docs`.

## Tests

Run the API test suite from the project root:

```powershell
python -m pytest Backend/Tests
```
