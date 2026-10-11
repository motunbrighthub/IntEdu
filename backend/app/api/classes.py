from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, ensure_class_access, require_roles
from app.database.session import get_db
from app.models import ClassEnrollment, School, SchoolClass, Subject
from app.schemas.api import BucketOut, ClassAnalyticsOut, GroupOut, LearningGapsOut, TopicStatOut
from app.services import gaps

router = APIRouter(prefix="/classes", tags=["classpulse"])
teacher_or_admin = require_roles("teacher", "admin")


def _load(db: Session, class_id: int, subject_id: int) -> tuple[SchoolClass, Subject]:
    cls, subj = db.get(SchoolClass, class_id), db.get(Subject, subject_id)
    if cls is None or subj is None:
        raise HTTPException(404, "Class or subject not found")
    return cls, subj


def _topic_out(stats: list[gaps.TopicStat]) -> list[TopicStatOut]:
    return [TopicStatOut(**s.__dict__) for s in stats]


@router.get("/{class_id}/analytics", response_model=ClassAnalyticsOut)
def analytics(class_id: int, subject_id: int, current: CurrentUser = Depends(teacher_or_admin),
              db: Session = Depends(get_db)) -> ClassAnalyticsOut:
    ensure_class_access(db, current, class_id)
    cls, subj = _load(db, class_id, subject_id)
    profiles = gaps.class_profiles(db, class_id, subject_id)
    overall = [sum(p.topic_scores.values()) / len(p.topic_scores) for p in profiles]
    edges = [(0, 40), (40, 50), (50, 60), (60, 70), (70, 101)]
    labels = ["0-39", "40-49", "50-59", "60-69", "70-100"]
    dist = [BucketOut(label=lb, count=sum(1 for o in overall if lo <= o < hi))
            for lb, (lo, hi) in zip(labels, edges)]
    total = db.scalar(select(func.count()).select_from(ClassEnrollment).where(ClassEnrollment.class_id == class_id)) or 0
    school = db.get(School, cls.school_id)
    return ClassAnalyticsOut(
        class_id=class_id, subject_id=subject_id, class_name=cls.name, subject_name=subj.name,
        total_students=total, average_pct=round(sum(overall) / len(overall), 1) if overall else None,
        topics=_topic_out(gaps.topic_stats(db, profiles, subject_id)),
        score_distribution=dist, demo_data=bool(school and school.is_demo))


@router.get("/{class_id}/learning-gaps", response_model=LearningGapsOut)
def learning_gaps(class_id: int, subject_id: int, current: CurrentUser = Depends(teacher_or_admin),
                  db: Session = Depends(get_db)) -> LearningGapsOut:
    ensure_class_access(db, current, class_id)
    _load(db, class_id, subject_id)
    profiles = gaps.class_profiles(db, class_id, subject_id)
    return LearningGapsOut(
        class_id=class_id, subject_id=subject_id, total_students=len(profiles),
        struggling_threshold_pct=gaps.STRUGGLING_BELOW,
        topics=_topic_out(gaps.topic_stats(db, profiles, subject_id)),
        groups=[GroupOut(**g.__dict__) for g in gaps.build_groups(db, profiles, subject_id)])
