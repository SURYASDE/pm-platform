"""Fixtures for API tests: an in-memory SQLite database and helpers to create signed-in users."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401  (registers tables)
from app.database import Base, get_db
from app.main import app

API = "/api/v1"


@pytest.fixture
def client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    testing_session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db():
        db = testing_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    engine.dispose()


@pytest.fixture
def signup(client):
    """signup("alice") registers alice, logs her in and returns her id and auth headers."""

    def _signup(name: str) -> dict:
        email = f"{name}@example.com"
        response = client.post(
            f"{API}/auth/register",
            json={"email": email, "full_name": name.title(), "password": "password123"},
        )
        assert response.status_code == 201, response.text
        response = client.post(f"{API}/auth/login", json={"email": email, "password": "password123"})
        assert response.status_code == 200, response.text
        data = response.json()["data"]
        return {
            "id": data["user"]["id"],
            "email": email,
            "headers": {"Authorization": f"Bearer {data['access_token']}"},
        }

    return _signup
