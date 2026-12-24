import os

# Tests must never load the developer's local .env file.
os.environ["APP_ENV"] = "test"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from backend.app.config import get_settings
from backend.app.database import Base
from backend.app.dependencies import get_db
from backend.app.main import create_app
from backend.app.services.user_service import create_user
from backend.app.schemas.user import UserCreate


@pytest.fixture
def client():
    with TestClient(create_app()) as test_client:
        yield test_client


@pytest.fixture
def api_client(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "jwt_secret", "test-secret-with-at-least-32-characters")
    monkeypatch.setattr(settings, "allow_registration", True)
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)

    @event.listens_for(engine, "connect")
    def foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)

    def test_db():
        with Session(engine, expire_on_commit=False) as session:
            yield session

    app = create_app()
    app.state.test_session_factory = lambda: Session(engine, expire_on_commit=False)
    app.dependency_overrides[get_db] = test_db
    with TestClient(app) as test_client:
        yield test_client
    engine.dispose()


@pytest.fixture
def auth(api_client):
    credentials = {"email": "test@example.com", "password": "a-long-test-password"}
    with api_client.app.state.test_session_factory() as session:
        create_user(session, UserCreate(**credentials), role="admin")
    response = api_client.post("/api/auth/login", json=credentials)
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def product_data(api_client, auth):
    category = api_client.post("/api/categories", headers=auth, json={"name": "Office"})
    assert category.status_code == 201
    return {"sku": "P-001", "name": "Pen", "category_id": category.json()["id"],
            "cost_price": "1.25", "selling_price": "2.50", "reorder_level": 2}
