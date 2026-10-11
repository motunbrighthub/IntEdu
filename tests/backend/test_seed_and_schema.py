from sqlalchemy import func, inspect, select

from app.core.security import hash_password, verify_password
from app.models import (
    Attendance,
    Base,
    ClassEnrollment,
    Language,
    Parent,
    Question,
    School,
    SchoolClass,
    Student,
    StudentResponse,
    StudentTopicScore,
    Teacher,
    User,
)

REQUIRED_TABLES = {
    "users", "roles", "schools", "classes", "students", "teachers", "parents",
    "subjects", "topics", "curriculum", "assessments", "questions",
    "student_responses", "student_topic_scores", "learning_profiles",
    "recommendations", "interventions", "attendance", "risk_scores",
    "languages", "ai_interactions",
}


def count(session, model) -> int:
    return session.scalar(select(func.count()).select_from(model))


def test_all_required_tables_exist(engine):
    assert REQUIRED_TABLES <= set(inspect(engine).get_table_names())


def test_no_demographic_columns_on_students():
    forbidden = {"gender", "sex", "ethnicity", "religion", "tribe", "state_of_origin"}
    assert not forbidden & {c.name for c in Base.metadata.tables["students"].columns}
    assert not forbidden & {c.name for c in Base.metadata.tables["users"].columns}


def test_seed_counts(seeded_session):
    s = seeded_session
    assert count(s, School) == 1
    assert count(s, Teacher) == 3
    assert count(s, SchoolClass) == 2
    assert count(s, Student) == 30
    assert count(s, Parent) == 3
    assert count(s, ClassEnrollment) == 30
    assert count(s, Language) == 4


def test_seed_assessment_data_is_consistent(seeded_session):
    s = seeded_session
    # 2 classes x 3 subjects x 3 assessments x 8 questions x 15 students
    assert count(s, Question) == 2 * 3 * 3 * 8
    assert count(s, StudentResponse) == 2 * 3 * 3 * 8 * 15
    assert count(s, Attendance) == 30 * 20
    pcts = s.scalars(select(StudentTopicScore.score_pct)).all()
    assert pcts and all(0 <= p <= 100 for p in pcts)


def test_demo_data_is_labelled(seeded_session):
    s = seeded_session
    assert s.scalar(select(School.is_demo)) is True
    assert all(u.is_demo for u in s.scalars(select(User)))
    assert all(q.text.startswith("[DEMO]") for q in s.scalars(select(Question)))


def test_seed_is_idempotent(seeded_session):
    from app.database.seed import seed

    assert seed(seeded_session) == {}
    assert count(seeded_session, Student) == 30


def test_seeded_gap_is_visible(seeded_session):
    """The synthetic generator makes SS2 A weaker in Algebra than in Statistics."""
    from app.models import Topic

    s = seeded_session
    avg = dict(
        s.execute(
            select(Topic.name, func.avg(StudentTopicScore.score_pct))
            .join(Topic, Topic.id == StudentTopicScore.topic_id)
            .join(Student, Student.id == StudentTopicScore.student_id)
            .join(ClassEnrollment, ClassEnrollment.student_id == Student.id)
            .join(SchoolClass, SchoolClass.id == ClassEnrollment.class_id)
            .where(SchoolClass.name == "SS2 A", Topic.name.in_(["Algebra", "Statistics"]))
            .group_by(Topic.name)
        ).all()
    )
    assert avg["Algebra"] < avg["Statistics"]


def test_password_hashing_roundtrip():
    h = hash_password("S3cret!pass")
    assert h != "S3cret!pass"
    assert verify_password("S3cret!pass", h)
    assert not verify_password("wrong", h)
    assert not verify_password("x", "not-a-hash")
