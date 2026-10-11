"""Deterministic learning-gap engine (ClassPulse + EduLine).

All numbers are computed from stored assessment results. No LLM is involved, so
results are reproducible and explainable. Thresholds are explicit constants.
"""

from collections import defaultdict
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    ClassEnrollment,
    Student,
    StudentTopicScore,
    Topic,
    TopicPrerequisite,
    User,
    Assessment,
)

STRUGGLING_BELOW = 50.0  # topic average under this => "struggling"
STRONG_AT_OR_ABOVE = 65.0  # every topic at/above this => ready for advanced practice


@dataclass
class TopicStat:
    topic_id: int
    topic: str
    average_pct: float
    students_assessed: int
    students_struggling: int


@dataclass
class StudentTopicProfile:
    student_id: int
    name: str
    topic_scores: dict[int, float] = field(default_factory=dict)  # topic_id -> avg pct


def _topic_scores_for_class(db: Session, class_id: int, subject_id: int):
    rows = db.execute(
        select(
            StudentTopicScore.student_id,
            StudentTopicScore.topic_id,
            StudentTopicScore.score_pct,
            StudentTopicScore.questions_attempted,
        )
        .join(Assessment, Assessment.id == StudentTopicScore.assessment_id)
        .join(ClassEnrollment, (ClassEnrollment.student_id == StudentTopicScore.student_id)
              & (ClassEnrollment.class_id == class_id))
        .where(Assessment.class_id == class_id, Assessment.subject_id == subject_id)
    ).all()
    # Weighted by questions attempted so a 2-question topic does not outweigh an 8-question one.
    acc: dict[tuple[int, int], list[float]] = defaultdict(lambda: [0.0, 0.0])
    for student_id, topic_id, pct, n in rows:
        a = acc[(student_id, topic_id)]
        a[0] += pct * n
        a[1] += n
    return {k: v[0] / v[1] for k, v in acc.items()}


def class_profiles(db: Session, class_id: int, subject_id: int) -> list[StudentTopicProfile]:
    averages = _topic_scores_for_class(db, class_id, subject_id)
    students = db.execute(
        select(Student.id, User.full_name)
        .join(User, User.id == Student.user_id)
        .join(ClassEnrollment, ClassEnrollment.student_id == Student.id)
        .where(ClassEnrollment.class_id == class_id)
        .order_by(User.full_name)
    ).all()
    profiles = {sid: StudentTopicProfile(sid, name) for sid, name in students}
    for (sid, tid), avg in averages.items():
        if sid in profiles:
            profiles[sid].topic_scores[tid] = round(avg, 1)
    return [p for p in profiles.values() if p.topic_scores]


def topic_stats(db: Session, profiles: list[StudentTopicProfile], subject_id: int) -> list[TopicStat]:
    topics = {t.id: t.name for t in db.scalars(select(Topic).where(Topic.subject_id == subject_id))}
    out: list[TopicStat] = []
    for tid, name in topics.items():
        scores = [p.topic_scores[tid] for p in profiles if tid in p.topic_scores]
        if not scores:
            continue
        out.append(TopicStat(
            topic_id=tid, topic=name,
            average_pct=round(sum(scores) / len(scores), 1),
            students_assessed=len(scores),
            students_struggling=sum(1 for s in scores if s < STRUGGLING_BELOW),
        ))
    return sorted(out, key=lambda t: t.average_pct)


def prerequisite_map(db: Session) -> dict[int, list[int]]:
    m: dict[int, list[int]] = defaultdict(list)
    for e in db.scalars(select(TopicPrerequisite)):
        m[e.topic_id].append(e.prerequisite_id)
    return m


def root_weak_topic(
    scores: dict[int, float], prereqs: dict[int, list[int]], start_topic_id: int
) -> int:
    """Walk down prerequisites: if a prerequisite is also weak, the foundation is the real gap."""
    current = start_topic_id
    seen = {current}
    while True:
        weak_pre = [p for p in prereqs.get(current, [])
                    if p in scores and scores[p] < STRUGGLING_BELOW and p not in seen]
        if not weak_pre:
            return current
        current = min(weak_pre, key=lambda p: scores[p])
        seen.add(current)


@dataclass
class InterventionGroup:
    label: str
    kind: str  # foundation | topic | advanced
    topic_id: int | None
    topic: str | None
    reason: str
    student_ids: list[int]
    student_names: list[str]


def build_groups(
    db: Session, profiles: list[StudentTopicProfile], subject_id: int
) -> list[InterventionGroup]:
    names = {t.id: t.name for t in db.scalars(select(Topic).where(Topic.subject_id == subject_id))}
    prereqs = prerequisite_map(db)
    buckets: dict[int, list[StudentTopicProfile]] = defaultdict(list)
    advanced: list[StudentTopicProfile] = []

    for p in profiles:
        weak = {t: s for t, s in p.topic_scores.items() if s < STRUGGLING_BELOW}
        if not weak:
            if all(s >= STRONG_AT_OR_ABOVE for s in p.topic_scores.values()):
                advanced.append(p)
            continue
        lowest = min(weak, key=lambda t: weak[t])
        buckets[root_weak_topic(p.topic_scores, prereqs, lowest)].append(p)

    groups: list[InterventionGroup] = []
    for tid, members in sorted(buckets.items(), key=lambda kv: -len(kv[1])):
        is_foundation = any(tid in prereqs.get(t, []) for t in names)
        groups.append(InterventionGroup(
            label=f"Needs {names[tid].lower()} {'foundations' if is_foundation else 'practice'}",
            kind="foundation" if is_foundation else "topic",
            topic_id=tid, topic=names[tid],
            reason=(f"Lowest score is in {names[tid]}"
                    + (", a prerequisite for later topics." if is_foundation else ".")
                    + f" Struggling means below {STRUGGLING_BELOW:.0f}%."),
            student_ids=[m.student_id for m in members],
            student_names=[m.name for m in members],
        ))
    if advanced:
        groups.append(InterventionGroup(
            label="Ready for advanced practice", kind="advanced", topic_id=None, topic=None,
            reason=f"All assessed topics at or above {STRONG_AT_OR_ABOVE:.0f}%.",
            student_ids=[m.student_id for m in advanced],
            student_names=[m.name for m in advanced],
        ))
    return groups


# ---------- EduLine: per-student recommendations ----------

@dataclass
class Recommendation:
    step: int
    kind: str  # review | learn | practice | reassess
    topic_id: int | None
    topic: str | None
    title: str
    rationale: str


def student_recommendations(
    db: Session, student_id: int, subject_id: int
) -> tuple[dict[str, float], list[Recommendation]]:
    rows = db.execute(
        select(StudentTopicScore.topic_id, StudentTopicScore.score_pct, StudentTopicScore.questions_attempted)
        .join(Assessment, Assessment.id == StudentTopicScore.assessment_id)
        .where(StudentTopicScore.student_id == student_id, Assessment.subject_id == subject_id)
    ).all()
    acc: dict[int, list[float]] = defaultdict(lambda: [0.0, 0.0])
    for tid, pct, n in rows:
        acc[tid][0] += pct * n
        acc[tid][1] += n
    scores = {tid: round(v[0] / v[1], 1) for tid, v in acc.items()}
    names = {t.id: t.name for t in db.scalars(select(Topic).where(Topic.subject_id == subject_id))}
    named = {names[t]: s for t, s in scores.items()}
    weak = {t: s for t, s in scores.items() if s < STRUGGLING_BELOW}
    if not weak:
        return named, [Recommendation(
            1, "practice", None, None, "Keep practising with mixed questions",
            "No topic is below the support threshold. Mixed practice keeps skills fresh.")]
    prereqs = prerequisite_map(db)
    primary = root_weak_topic(scores, prereqs, min(weak, key=lambda t: weak[t]))
    recs: list[Recommendation] = []
    step = 1
    for pre in prereqs.get(primary, []):
        if pre in scores and scores[pre] < STRUGGLING_BELOW + 15:
            recs.append(Recommendation(step, "review", pre, names[pre], f"Review {names[pre]}",
                                       f"{names[pre]} ({scores[pre]:.0f}%) supports {names[primary]}."))
            step += 1
    recs.append(Recommendation(step, "learn", primary, names[primary], f"Learn {names[primary]}",
                               f"Lowest foundation area at {scores[primary]:.0f}%."))
    recs.append(Recommendation(step + 1, "practice", primary, names[primary],
                               f"Practise 10 questions on {names[primary]}",
                               "Short, regular practice is more effective than one long session."))
    recs.append(Recommendation(step + 2, "reassess", primary, names[primary], "Reassess",
                               "Retake a short check to update the learning profile."))
    return named, recs
