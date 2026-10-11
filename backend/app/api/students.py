from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.base import NAtlasService
from app.ai.factory import get_natlas_service
from app.api.deps import CurrentUser, ensure_student_access, get_current_user, require_roles
from app.database.session import get_db
from app.models import Parent, ParentStudent, Student, Subject, User
from app.schemas.api import ChildOut, ParentSummaryOut, RecommendationOut, StudentGapsOut
from app.services import gaps
from app.services.ai_logging import build_context, run_logged

router = APIRouter(tags=["eduline"])


@router.get("/students/{student_id}/learning-gaps", response_model=StudentGapsOut)
def student_gaps(student_id: int, subject_id: int, current: CurrentUser = Depends(get_current_user),
                 db: Session = Depends(get_db)) -> StudentGapsOut:
    ensure_student_access(db, current, student_id)
    if db.get(Subject, subject_id) is None:
        raise HTTPException(404, "Subject not found")
    scores, recs = gaps.student_recommendations(db, student_id, subject_id)
    return StudentGapsOut(student_id=student_id, subject_id=subject_id, topic_scores=scores,
                          recommendations=[RecommendationOut(step=r.step, kind=r.kind, topic=r.topic,
                                                             title=r.title, rationale=r.rationale) for r in recs])


@router.get("/students/{student_id}/recommendations", response_model=list[RecommendationOut])
def student_recs(student_id: int, subject_id: int, current: CurrentUser = Depends(get_current_user),
                 db: Session = Depends(get_db)) -> list[RecommendationOut]:
    return student_gaps(student_id, subject_id, current, db).recommendations


@router.get("/parents/me/children", response_model=list[ChildOut])
def my_children(current: CurrentUser = Depends(require_roles("parent")),
                db: Session = Depends(get_db)) -> list[ChildOut]:
    rows = db.execute(
        select(Student.id, User.full_name, Student.level)
        .join(User, User.id == Student.user_id)
        .join(ParentStudent, ParentStudent.student_id == Student.id)
        .join(Parent, Parent.id == ParentStudent.parent_id)
        .where(Parent.user_id == current.id)).all()
    return [ChildOut(student_id=i, name=n, level=lv) for i, n, lv in rows]


@router.get("/students/{student_id}/parent-summary", response_model=ParentSummaryOut)
def parent_summary(student_id: int, subject_id: int, language: str = "en",
                   current: CurrentUser = Depends(require_roles("parent", "teacher", "admin")),
                   db: Session = Depends(get_db),
                   svc: NAtlasService = Depends(get_natlas_service)) -> ParentSummaryOut:
    ensure_student_access(db, current, student_id)
    subj = db.get(Subject, subject_id)
    if subj is None:
        raise HTTPException(404, "Subject not found")
    scores, _ = gaps.student_recommendations(db, student_id, subject_id)
    if not scores:
        raise HTTPException(404, "No assessment results yet")
    strength = max(scores, key=lambda t: scores[t])
    needs = min(scores, key=lambda t: scores[t])
    overall = round(sum(scores.values()) / len(scores), 1)
    ctx = build_context(db, language, subject=subj.name)
    out, prov, _ = run_logged(
        db, current.id, "parent_summary", svc, ctx.language, {"subject_id": subject_id},
        lambda: svc.generate_parent_explanation(ctx, strength, needs, f"{overall:.0f}%"))
    return ParentSummaryOut(student_id=student_id, subject=subj.name, overall_pct=overall, strength=strength,
                            needs_support=needs, summary=out.summary, support_actions=out.support_actions,
                            provenance=prov)
