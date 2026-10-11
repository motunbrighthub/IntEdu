from functools import lru_cache

from app.ai.api_service import NAtlasAPIService
from app.ai.base import NAtlasService
from app.ai.mock_service import MockNAtlasService
from app.core.config import get_settings


@lru_cache
def get_natlas_service() -> NAtlasService:
    s = get_settings()
    if s.natlas_provider == "api":
        return NAtlasAPIService(s.natlas_api_url, s.natlas_api_key, s.natlas_model)
    return MockNAtlasService()
