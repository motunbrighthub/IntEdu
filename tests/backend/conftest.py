import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.models import Base


@pytest.fixture(scope="session")
def engine():
    eng = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(eng)
    yield eng
    eng.dispose()


@pytest.fixture(scope="session")
def seeded_session(engine) -> Session:
    from app.database.seed import seed

    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as session:
        seed(session)
        yield session


@pytest.fixture
def client(engine, seeded_session):
    from fastapi.testclient import TestClient

    from app.core.rate_limit import login_limiter
    from app.database.session import get_db
    from app.main import app

    factory = sessionmaker(bind=engine, expire_on_commit=False)

    def override():
        with factory() as db:
            yield db

    login_limiter.reset()
    app.dependency_overrides[get_db] = override
    yield TestClient(app)
    app.dependency_overrides.clear()


PASSWORD = "DemoPass123!"


@pytest.fixture
def login(client):
    def _login(email: str) -> dict:
        r = client.post("/auth/login", json={"email": f"{email}@demo.natlas.example", "password": PASSWORD})
        assert r.status_code == 200, r.text
        return {"Authorization": f"Bearer {r.json()['access_token']}"}

    return _login
