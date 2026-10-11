from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, get_current_user
from app.database.session import get_db
from app.models import ClassEnrollment, Language, SchoolClass, Student, Subject, Teacher, TeachingAssignment
from app.schemas.api import ClassOut, LanguageOut, MetaOut, SubjectOut

router = APIRouter(tags=["meta"])


@router.get("/meta", response_model=MetaOut)
def meta(current: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)) -> MetaOut:
    """Languages, subjects and the classes this user may see."""
    languages = [LanguageOut(code=l.code, name=l.name, native_name=l.native_name)
                 for l in db.scalars(select(Language).where(Language.is_active.is_(True)))]
    subjects = {s.id: SubjectOut(id=s.id, code=s.code, name=s.name) for s in db.scalars(select(Subject))}
    classes: list[ClassOut] = []
    if current.role in ("teacher", "admin"):
        q = select(SchoolClass)
        if current.role == "teacher":
            q = (q.join(TeachingAssignment, TeachingAssignment.class_id == SchoolClass.id)
                 .join(Teacher, Teacher.id == TeachingAssignment.teacher_id)
                 .where(Teacher.user_id == current.id).distinct())
        for c in db.scalars(q.order_by(SchoolClass.name)):
            sub_ids = db.scalars(select(TeachingAssignment.subject_id).where(
                TeachingAssignment.class_id == c.id).distinct()).all()
            classes.append(ClassOut(id=c.id, name=c.name, level=c.level,
                                    subjects=[subjects[i] for i in sub_ids if i in subjects]))
    return MetaOut(languages=languages, subjects=list(subjects.values()), classes=classes)
