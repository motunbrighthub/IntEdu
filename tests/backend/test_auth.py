import jwt

from app.core.config import get_settings


def test_login_success_returns_token_and_role(client):
    r = client.post("/auth/login", json={"email": "f.adeyemi@demo.natlas.example", "password": "DemoPass123!"})
    assert r.status_code == 200
    body = r.json()
    assert body["user"]["role"] == "teacher" and body["token_type"] == "bearer"


def test_login_wrong_password_and_unknown_user_same_error(client):
    a = client.post("/auth/login", json={"email": "f.adeyemi@demo.natlas.example", "password": "nope"})
    b = client.post("/auth/login", json={"email": "ghost@demo.natlas.example", "password": "nope"})
    assert a.status_code == b.status_code == 401
    assert a.json() == b.json()


def test_login_is_rate_limited(client):
    codes = [client.post("/auth/login", json={"email": "x@demo.natlas.example", "password": "bad"}).status_code
             for _ in range(12)]
    assert codes[:10] == [401] * 10 and 429 in codes[10:]


def test_me_requires_token(client):
    assert client.get("/auth/me").status_code == 401


def test_me_with_token(client, login):
    r = client.get("/auth/me", headers=login("student01"))
    assert r.status_code == 200 and r.json()["role"] == "student" and r.json()["student_id"]


def test_tampered_or_expired_token_rejected(client):
    bad = jwt.encode({"sub": "1", "role": "admin"}, "wrong-secret", algorithm="HS256")
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {bad}"}).status_code == 401
    s = get_settings()
    expired = jwt.encode({"sub": "1", "exp": 1}, s.jwt_secret or "dev-only-insecure-secret-change-me-0123456789",
                         algorithm=s.jwt_algorithm)
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401


def test_passwords_never_returned(client, login):
    assert "password" not in client.get("/auth/me", headers=login("admin")).text.lower()
