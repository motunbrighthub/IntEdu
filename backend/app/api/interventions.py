from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.base import NAtlasService
from app.ai.factory import get_natlas_service
from app.ai.schemas import Intervention as InterventionContent, Provenance
from app.api.deps import CurrentUser, ensure_class_access, require_roles
from app.database.session import get_db
from app.models import Intervention, SchoolClass, Subject, Teacher, Topic
from app.schemas.api import InterventionOut, InterventionRequest, InterventionReview
from app.services.ai_logging import build_context, run_logged

router = APIRouter(prefix="/interventions", tags=["interventions"])
teacher_or_admin = require_roles("teacher", "admin")


def _out(row: Intervention) -> InterventionOut:
    stored = dict(row.content)
    prov = Provenance.model_validate(stored.pop("_provenance"))
    return InterventionOut(
        id=row.id, class_id=row.class_id, subject_id=row.subject_id, group_label=row.group_label,
        language_code=row.language_code, status=row.status, content=InterventionContent.model_validate(stored),
        provenance=prov, teacher_note=row.teacher_note, created_at=row.created_at)


@router.post("/generate", response_model=InterventionOut)
def generate(body: InterventionRequest, current: CurrentUser = Depends(teacher_or_admin),
             db: Session = Depends(get_db), svc: NAtlasService = Depends(get_natlas_service)) -> InterventionOut:
    ensure_class_access(db, current, body.class_id)
    cls, subj = db.get(SchoolClass, body.class_id), db.get(Subject, body.subject_id)
    if cls is None or subj is None:
        raise HTTPException(404, "Class or subject not found")
    topic = db.get(Topic, body.topic_id) if body.topic_id else None
    ctx = build_context(db, body.language, subject=subj.name, topic=topic.name if topic else "",
                        student_level=cls.level)
    out, prov, ai_row = run_logged(
        db, current.id, "teacher_intervention", svc, ctx.language,
        {"class_id": cls.id, "subject": subj.name, "topic": ctx.topic, "group": body.group_label},
        lambda: svc.generate_teacher_intervention(ctx, body.group_label, body.group_size))
    teacher_id = db.scalar(select(Teacher.id).where(Teacher.user_id == current.id))
    row = Intervention(
        class_id=cls.id, subject_id=subj.id, topic_id=body.topic_id, created_by_teacher_id=teacher_id,
        group_label=body.group_label, language_code=ctx.language,
        content={**out.model_dump(), "_provenance": prov.model_dump()},
        status="draft", ai_interaction_id=ai_row.id)
    db.add(row)
    db.commit()
    db.refresh(row)
    return _out(row)


@router.get("", response_model=list[InterventionOut])
def list_interventions(class_id: int, current: CurrentUser = Depends(teacher_or_admin),
                       db: Session = Depends(get_db)) -> list[InterventionOut]:
    ensure_class_access(db, current, class_id)
    rows = db.scalars(select(Intervention).where(Intervention.class_id == class_id)
                      .order_by(Intervention.created_at.desc(), Intervention.id.desc()).limit(50))
    return [_out(r) for r in rows]


@router.patch("/{intervention_id}", response_model=InterventionOut)
def review(intervention_id: int, body: InterventionReview, current: CurrentUser = Depends(teacher_or_admin),
           db: Session = Depends(get_db)) -> InterventionOut:
    """Human oversight: a teacher approves or rejects AI-generated plans before use."""
    row = db.get(Intervention, intervention_id)
    if row is None:
        raise HTTPException(404, "Intervention not found")
    ensure_class_access(db, current, row.class_id)
    row.status, row.teacher_note = body.status, body.teacher_note
    db.commit()
    db.refresh(row)
    return _out(row)
