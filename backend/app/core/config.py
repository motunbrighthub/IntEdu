from functools import lru_cache
from typing import Literal

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    app_env: Literal["development", "test", "production"] = "development"
    database_url: str = "mysql+pymysql://natlas:natlas@localhost:3306/natlas?charset=utf8mb4"

    jwt_secret: str = ""
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    cors_origins: str = "http://localhost:5173"

    natlas_provider: Literal["mock", "api"] = "mock"
    natlas_api_url: str = ""
    natlas_api_key: str = ""
    natlas_model: str = ""

    @field_validator("cors_origins")
    @classmethod
    def _strip_origins(cls, v: str) -> str:
        return v.strip()

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @model_validator(mode="after")
    def _check_secrets(self) -> "Settings":
        if self.app_env == "production" and len(self.jwt_secret) < 32:
            raise ValueError("JWT_SECRET must be set (>= 32 chars) in production")
        if self.natlas_provider == "api" and not (
            self.natlas_api_url and self.natlas_api_key and self.natlas_model
        ):
            raise ValueError(
                "NATLAS_PROVIDER=api requires NATLAS_API_URL, NATLAS_API_KEY and NATLAS_MODEL"
            )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
