import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_production_requires_strong_jwt_secret():
    with pytest.raises(ValidationError):
        Settings(app_env="production", jwt_secret="short", _env_file=None)


def test_api_provider_requires_endpoint_settings():
    with pytest.raises(ValidationError):
        Settings(natlas_provider="api", _env_file=None)


def test_api_provider_accepts_full_config():
    s = Settings(
        natlas_provider="api",
        natlas_api_url="https://example.invalid/v1",
        natlas_api_key="k",
        natlas_model="m",
        _env_file=None,
    )
    assert s.natlas_provider == "api"


def test_cors_origin_list_parsing():
    s = Settings(cors_origins="http://a.test, http://b.test", _env_file=None)
    assert s.cors_origin_list == ["http://a.test", "http://b.test"]
