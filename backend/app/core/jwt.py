from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import get_settings


def _secret() -> str:
    secret = get_settings().jwt_secret
    if not secret:
        # Dev/test only: production is blocked by Settings validation.
        return "dev-only-insecure-secret-change-me-0123456789"
    return secret


def create_access_token(user_id: int, role: str) -> str:
    s = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=s.access_token_expire_minutes),
    }
    return jwt.encode(payload, _secret(), algorithm=s.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    """Raises jwt.PyJWTError on invalid or expired tokens."""
    return jwt.decode(token, _secret(), algorithms=[get_settings().jwt_algorithm])
