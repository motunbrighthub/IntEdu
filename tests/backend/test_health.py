import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.database.session import get_db
from app.main import app


@pytest.fixture
def client(engine):
    factory = sessionmaker(bind=engine)

    def override():
        with factory() as db:
            yield db

    app.dependency_overrides[get_db] = override
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.json()["ai_provider"] == "mock"


def test_health_db(client):
    assert client.get("/health/db").json() == {"status": "ok"}


def test_openapi_documented(client):
    paths = client.get("/openapi.json").json()["paths"]
    assert "/health" in paths and "/health/db" in paths
