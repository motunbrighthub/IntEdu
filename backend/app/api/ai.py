from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.ai.base import NAtlasService
from app.ai.factory import get_natlas_service
from app.api.deps import CurrentUser, get_current_user
from app.core.rate_limit import SlidingWindowLimiter
from app.database.session import get_db
from app.models import Subject
from app.schemas.api import (ExplainRequest, ExplainResponse, PracticeRequest, PracticeResponse,
                             TranslateRequest, TranslateResponse)
from app.services.ai_logging import build_context, run_logged
from fastapi import HTTPException

router = APIRouter(prefix="/ai", tags=["ai"])
ai_limiter = SlidingWindowLimiter(max_events=30, window_seconds=60)


def _limit(current: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if not ai_limiter.allow(str(current.id)):
        raise HTTPException(429, "Too many AI requests. Please wait a moment.")
    return current


def _subject_name(db: Session, subject_id: int | None) -> str:
    if subject_id is None:
        return ""
    s = db.get(Subject, subject_id)
    return s.name if s else ""


@router.post("/explain", response_model=ExplainResponse)
def explain(body: ExplainRequest, current: CurrentUser = Depends(_limit), db: Session = Depends(get_db),
            svc: NAtlasService = Depends(get_natlas_service)) -> ExplainResponse:
    ctx = build_context(db, body.language, subject=_subject_name(db, body.subject_id), topic=body.topic,
                        student_level=body.student_level, context=body.context)
    out, prov, _ = run_logged(db, current.id, "explain", svc, ctx.language,
                              {"subject": ctx.subject, "topic": ctx.topic, "level": ctx.student_level},
                              lambda: svc.generate_explanation(ctx, body.question))
    return ExplainResponse(explanation=out, provenance=prov)


@router.post("/translate", response_model=TranslateResponse)
def translate(body: TranslateRequest, current: CurrentUser = Depends(_limit), db: Session = Depends(get_db),
              svc: NAtlasService = Depends(get_natlas_service)) -> TranslateResponse:
    ctx = build_context(db, body.target_language, source_language=body.source_language,
                        target_language=body.target_language)
    out, prov, _ = run_logged(db, current.id, "translate", svc, ctx.language, {"source": body.source_language},
                              lambda: svc.translate_educational_content(ctx, body.content))
    return TranslateResponse(translation=out, provenance=prov)


@router.post("/practice", response_model=PracticeResponse)
def practice(body: PracticeRequest, current: CurrentUser = Depends(_limit), db: Session = Depends(get_db),
             svc: NAtlasService = Depends(get_natlas_service)) -> PracticeResponse:
    ctx = build_context(db, body.language, subject=_subject_name(db, body.subject_id), topic=body.topic,
                        student_level=body.student_level)
    out, prov, _ = run_logged(db, current.id, "practice", svc, ctx.language, {"topic": ctx.topic},
                              lambda: svc.generate_practice_questions(ctx, body.count))
    return PracticeResponse(questions=out, provenance=prov)
