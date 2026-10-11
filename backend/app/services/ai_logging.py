import time
from typing import Any, Callable

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.ai.api_service import NAtlasAPIError
from app.ai.base import NAtlasService
from app.ai.schemas import AIContext
from app.models import AIInteraction, Language


def build_context(db: Session, language: str, **fields: Any) -> AIContext:
    lang = db.get(Language, language)
    if lang is None or not lang.is_active:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"Unsupported language '{language}'")
    return AIContext(language=lang.code, language_name=lang.name, **fields)


def run_logged(
    db: Session, user_id: int, feature: str, svc: NAtlasService, language: str,
    request_summary: dict, call: Callable[[], tuple[Any, Any]],
) -> tuple[Any, Any, AIInteraction]:
    """Run an AI call and record it. Only minimal, non-identifying request data is stored."""
    start = time.perf_counter()
    try:
        result, prov = call()
    except NAtlasAPIError:
        db.add(AIInteraction(user_id=user_id, feature=feature, language_code=language,
                             provider=svc.name, model=svc.model, request=request_summary,
                             response={}, status="error"))
        db.commit()
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "The AI service is unavailable. Please try again.")
    row = AIInteraction(
        user_id=user_id, feature=feature, language_code=language, provider=svc.name, model=svc.model,
        request=request_summary, response={"keys": list(result.model_dump().keys())} if hasattr(result, "model_dump") else {},
        latency_ms=int((time.perf_counter() - start) * 1000), status="ok")
    db.add(row)
    db.commit()
    return result, prov, row
