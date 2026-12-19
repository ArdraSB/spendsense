"""Focused API tests for user, category, and budget behavior."""

from collections.abc import Iterator
import sqlite3

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from Backend.main import app
from DB.database import Base, get_db


@pytest.fixture
def client() -> Iterator[TestClient]:
    """Run each API test against an isolated in-memory SQLite database."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection: object, _record: object) -> None:
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    test_session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db() -> Iterator[Session]:
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def register_user(client: TestClient, email: str = "person@example.com") -> int:
    """Create a test user and return its generated database identifier."""
    response = client.post(
        "/users",
        json={"name": "Test User", "email": email, "password": "secure-pass-123"},
    )
    assert response.status_code == 201
    return response.json()["user_id"]


def test_user_registration_never_returns_or_stores_plaintext(client: TestClient) -> None:
    """The public response must not expose the hash or submitted password."""
    response = client.post(
        "/users",
        json={
            "name": "Test User",
            "email": "person@example.com",
            "password": "secure-pass-123",
        },
    )

    assert response.status_code == 201
    assert "password_hash" not in response.json()
    assert "password" not in response.json()
    assert client.post(
        "/users",
        json={
            "name": "Duplicate",
            "email": "PERSON@example.com",
            "password": "secure-pass-123",
        },
    ).status_code == 409


def test_user_registration_reraises_unrelated_integrity_errors(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Unrelated database constraints must not be reported as duplicate emails."""
    error = IntegrityError(
        "INSERT INTO users ...",
        {},
        sqlite3.IntegrityError("NOT NULL constraint failed: users.name"),
    )

    def fail_commit(_session: Session) -> None:
        raise error

    monkeypatch.setattr(Session, "commit", fail_commit)

    with pytest.raises(IntegrityError) as raised:
        client.post(
            "/users",
            json={
                "name": "Test User",
                "email": "person@example.com",
                "password": "secure-pass-123",
            },
        )

    assert raised.value is error


def test_category_in_use_by_transaction_cannot_be_deleted(
    client: TestClient,
) -> None:
    """A category referenced by a transaction is preserved."""
    user_id = register_user(client)
    category_response = client.post(
        "/categories",
        json={"user_id": user_id, "name": "Food", "category_type": "expense"},
    )
    assert category_response.status_code == 201
    category_id = category_response.json()["category_id"]

    transaction_response = client.post(
        "/transactions",
        json={
            "user_id": user_id,
            "category_id": category_id,
            "transaction_type": "expense",
            "amount": 250,
            "description": "Groceries",
            "transaction_date": "2026-12-17",
            "payment_method": "UPI",
        },
    )
    assert transaction_response.status_code == 201

    delete_response = client.delete(
        f"/categories/{category_id}",
        params={"user_id": user_id},
    )
    assert delete_response.status_code == 409
    assert client.get(
        f"/categories/{category_id}",
        params={"user_id": user_id},
    ).status_code == 200


def test_budget_is_user_scoped_and_can_be_deactivated(client: TestClient) -> None:
    """Budget retrieval enforces ownership and deactivation keeps the record."""
    owner_id = register_user(client, "owner@example.com")
    other_user_id = register_user(client, "other@example.com")
    create_response = client.post(
        "/budgets",
        json={
            "user_id": owner_id,
            "amount": 5000,
            "period_type": "monthly",
            "start_date": "2026-12-01",
        },
    )
    assert create_response.status_code == 201
    budget_id = create_response.json()["budget_id"]

    assert client.get(
        f"/budgets/{budget_id}",
        params={"user_id": other_user_id},
    ).status_code == 404
    deactivate_response = client.patch(
        f"/budgets/{budget_id}/deactivate",
        params={"user_id": owner_id},
    )
    assert deactivate_response.status_code == 200
    assert deactivate_response.json()["is_active"] is False
