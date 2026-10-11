"""Seed SYNTHETIC, FICTIONAL demo data.

Everything created here is flagged `is_demo=True` and labelled "[DEMO]".
Names are invented; scores are generated from a random model and are not real
student results. Run with:  python -m app.database.seed
"""

import random
from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import (
    Assessment,
    Attendance,
    ClassEnrollment,
    Curriculum,
    Language,
    Parent,
    ParentStudent,
    Question,
    Role,
    School,
    SchoolClass,
    Student,
    StudentResponse,
    StudentTopicScore,
    Subject,
    Teacher,
    TeachingAssignment,
    Topic,
    TopicPrerequisite,
    User,
)
from app.models.identity import ROLE_NAMES

SEED = 20261009
DEMO_PASSWORD = "DemoPass123!"  # demo accounts only; never reuse
EMAIL_DOMAIN = "demo.natlas.example"

LANGUAGES = [
    ("en", "English", "English"),
    ("yo", "Yoruba", "Yorùbá"),
    ("ha", "Hausa", "Hausa"),
    ("ig", "Igbo", "Igbo"),
]

SUBJECTS = {
    "MATH": ("Mathematics", [
        "Algebra", "Factorisation", "Quadratic Equations", "Quadratic Formula",
        "Simultaneous Equations", "Probability", "Statistics", "Trigonometry",
    ]),
    "ENG": ("English Language", [
        "Comprehension", "Essay Writing", "Tenses and Concord",
        "Summary Writing", "Lexis and Structure",
    ]),
    "PHY": ("Physics", [
        "Motion", "Forces", "Work, Energy and Power", "Electricity", "Waves",
    ]),
}

PREREQUISITES = [  # (topic, prerequisite)
    ("Factorisation", "Algebra"),
    ("Quadratic Equations", "Factorisation"),
    ("Quadratic Formula", "Algebra"),
    ("Simultaneous Equations", "Algebra"),
    ("Work, Energy and Power", "Forces"),
    ("Forces", "Motion"),
]

FIRST_NAMES = [
    "Aisha", "Tunde", "Ngozi", "Emeka", "Fatima", "Bolu", "Chiamaka", "Yusuf",
    "Ayo", "Zainab", "Kelechi", "Damilola", "Hauwa", "Obinna", "Folasade",
    "Ibrahim", "Amaka", "Segun", "Halima", "Chidi", "Temitope", "Musa",
    "Nneka", "Kunle", "Maryam", "Ifeanyi", "Bukola", "Sadiq", "Adaeze", "Tobi",
]
SURNAMES = [
    "Bello", "Adeyemi", "Okafor", "Nwosu", "Lawal", "Ogunleye", "Eze", "Danjuma",
    "Balogun", "Umeh", "Salami", "Ibekwe", "Garba", "Olatunji", "Onyeka",
    "Abubakar", "Fashola", "Okoro", "Yakubu", "Adebayo", "Nnamdi", "Sani",
    "Ajayi", "Chukwu", "Mohammed", "Ojo", "Emenike", "Usman", "Akande", "Obi",
]

# Class-level topic difficulty offsets (synthetic): makes gaps visible in demos.
TOPIC_EFFECT = {
    "SS2 A": {"Algebra": -0.20, "Factorisation": -0.17, "Quadratic Equations": -0.15,
              "Probability": -0.08, "Statistics": 0.08, "Forces": -0.10},
    "SS1 B": {"Algebra": -0.10, "Probability": -0.14, "Tenses and Concord": -0.12,
              "Statistics": 0.05, "Motion": 0.05},
}

ASSESSMENTS = [  # (title, kind, date)
    ("[DEMO] Diagnostic assessment", "diagnostic", date(2026, 9, 14)),
    ("[DEMO] Mid-term quiz", "quiz", date(2026, 9, 28)),
    ("[DEMO] Term test", "test", date(2026, 10, 5)),
]
QUESTIONS_PER_ASSESSMENT = 8
ACADEMIC_YEAR = "2026/2027"


def _clip(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def _user(session: Session, role: Role, name: str, email_key: str, pw_hash: str,
          school: School | None, lang: str = "en") -> User:
    user = User(
        email=f"{email_key}@{EMAIL_DOMAIN}",
        hashed_password=pw_hash,
        full_name=name,
        role_id=role.id,
        school_id=school.id if school else None,
        preferred_language_code=lang,
        is_demo=True,
    )
    session.add(user)
    session.flush()
    return user


def seed(session: Session) -> dict[str, int]:
    if session.scalar(select(func.count()).select_from(School)):
        print("Database already contains schools; skipping seed.")
        return {}

    rng = random.Random(SEED)
    pw_hash = hash_password(DEMO_PASSWORD)  # one hash reused: bcrypt is slow by design

    # --- reference data ---
    roles = {n: Role(name=n, description=f"{n} role") for n in ROLE_NAMES}
    session.add_all(roles.values())
    session.add_all(Language(code=c, name=n, native_name=nn) for c, n, nn in LANGUAGES)
    session.flush()

    subjects: dict[str, Subject] = {}
    topics: dict[str, dict[str, Topic]] = {}
    for code, (name, topic_names) in SUBJECTS.items():
        subj = Subject(code=code, name=name)
        session.add(subj)
        session.flush()
        subjects[code] = subj
        topics[code] = {}
        for idx, tname in enumerate(topic_names):
            topic = Topic(subject_id=subj.id, name=tname)
            session.add(topic)
            session.flush()
            topics[code][tname] = topic
            for level in ("SS1", "SS2"):
                session.add(Curriculum(subject_id=subj.id, topic_id=topic.id, level=level,
                                       term=1 + idx % 3, sequence=idx + 1))
    by_name = {t.name: t for d in topics.values() for t in d.values()}
    session.add_all(
        TopicPrerequisite(topic_id=by_name[t].id, prerequisite_id=by_name[p].id)
        for t, p in PREREQUISITES
    )

    # --- school, admin, teachers ---
    school = School(name="[DEMO] Greenfield Model Secondary School", state="Oyo",
                    lga="Ibadan North", is_demo=True)
    session.add(school)
    session.flush()
    _user(session, roles["admin"], "Demo Administrator", "admin", pw_hash, school)

    teacher_specs = [
        ("MATH", "Mrs Funmilayo Adeyemi", "f.adeyemi", "yo"),
        ("ENG", "Mr Chukwuemeka Obi", "c.obi", "ig"),
        ("PHY", "Mallam Ibrahim Danjuma", "i.danjuma", "ha"),
    ]
    teachers: dict[str, Teacher] = {}
    for code, name, key, lang in teacher_specs:
        user = _user(session, roles["teacher"], name, key, pw_hash, school, lang)
        teacher = Teacher(user_id=user.id, school_id=school.id)
        session.add(teacher)
        session.flush()
        teachers[code] = teacher

    # --- classes ---
    classes = [
        SchoolClass(school_id=school.id, name="SS2 A", level="SS2", academic_year=ACADEMIC_YEAR),
        SchoolClass(school_id=school.id, name="SS1 B", level="SS1", academic_year=ACADEMIC_YEAR),
    ]
    session.add_all(classes)
    session.flush()
    for cls in classes:
        for code, teacher in teachers.items():
            session.add(TeachingAssignment(teacher_id=teacher.id, class_id=cls.id,
                                           subject_id=subjects[code].id))

    # --- students (15 per class) ---
    names = [f"{f} {s}" for f, s in zip(FIRST_NAMES, SURNAMES)]
    students: list[tuple[Student, SchoolClass]] = []
    for i, full_name in enumerate(names):
        cls = classes[0] if i < 15 else classes[1]
        user = _user(session, roles["student"], full_name, f"student{i + 1:02d}", pw_hash,
                     school, rng.choice(["en", "en", "yo", "ha", "ig"]))
        student = Student(user_id=user.id, school_id=school.id,
                          admission_number=f"GMS/26/{i + 1:03d}", level=cls.level)
        session.add(student)
        session.flush()
        session.add(ClassEnrollment(class_id=cls.id, student_id=student.id))
        students.append((student, cls))

    # --- parents ---
    parent_specs = [
        ("Mrs Hadiza Bello", "h.bello", [0], "ha"),
        ("Mr Adebayo Salami", "a.salami", [5, 10], "yo"),
        ("Mrs Ngozi Okafor", "n.okafor", [11], "ig"),
    ]
    for pname, key, child_idx, lang in parent_specs:
        user = _user(session, roles["parent"], pname, key, pw_hash, school, lang)
        parent = Parent(user_id=user.id)
        session.add(parent)
        session.flush()
        for ci in child_idx:
            session.add(ParentStudent(parent_id=parent.id, student_id=students[ci][0].id))

    # --- latent ability (synthetic generative model) ---
    base = {s.id: rng.gauss(0.62, 0.12) for s, _ in students}
    trend = {s.id: rng.gauss(0.0, 0.04) for s, _ in students}
    topic_noise: dict[tuple[int, int], float] = {}

    # --- assessments, questions, responses, topic scores ---
    submitted_counts = {"assessments": 0, "responses": 0}
    for cls in classes:
        cls_students = [s for s, c in students if c.id == cls.id]
        for code, subj in subjects.items():
            subj_topics = list(topics[code].values())
            for a_idx, (title, kind, a_date) in enumerate(ASSESSMENTS):
                assessment = Assessment(
                    class_id=cls.id, subject_id=subj.id,
                    created_by_teacher_id=teachers[code].id,
                    title=f"{title}: {subj.name}", kind=kind, assessed_on=a_date,
                    pass_mark_pct=40.0, is_demo=True)
                session.add(assessment)
                session.flush()
                submitted_counts["assessments"] += 1

                questions: list[Question] = []
                for q in range(QUESTIONS_PER_ASSESSMENT):
                    topic = subj_topics[(q + a_idx * 2) % len(subj_topics)]
                    question = Question(
                        assessment_id=assessment.id, topic_id=topic.id, position=q + 1,
                        text=f"[DEMO] Sample question {q + 1} on {topic.name} ({subj.name}).",
                        question_type="multiple_choice" if q < 5 else "short_answer",
                        difficulty=rng.choice([1, 2, 2, 3, 3, 3, 4, 5]),
                        learning_objective=f"Demonstrate understanding of {topic.name}.",
                        correct_answer="[DEMO] answer key placeholder", marks=1.0, is_demo=True)
                    session.add(question)
                    questions.append(question)
                session.flush()

                submit_at = datetime.combine(a_date, time(10, 0), tzinfo=timezone.utc)
                tally: dict[tuple[int, int], list[bool]] = defaultdict(list)
                for stu in cls_students:
                    for question in questions:
                        key = (stu.id, question.topic_id)
                        if key not in topic_noise:
                            topic_noise[key] = rng.gauss(0, 0.10)
                        topic_name = next(n for n, t in topics[code].items()
                                          if t.id == question.topic_id)
                        effect = TOPIC_EFFECT[cls.name].get(topic_name, 0.0)
                        p = _clip(base[stu.id] + effect + topic_noise[key]
                                  + trend[stu.id] * a_idx - (question.difficulty - 3) * 0.05,
                                  0.05, 0.95)
                        correct = rng.random() < p
                        session.add(StudentResponse(
                            question_id=question.id, student_id=stu.id,
                            response_text="[DEMO] synthetic response", is_correct=correct,
                            marks_awarded=question.marks if correct else 0.0,
                            submitted_at=submit_at))
                        tally[key].append(correct)
                        submitted_counts["responses"] += 1
                for (stu_id, topic_id), results in tally.items():
                    session.add(StudentTopicScore(
                        student_id=stu_id, topic_id=topic_id, assessment_id=assessment.id,
                        score_pct=round(100 * sum(results) / len(results), 1),
                        questions_attempted=len(results)))

    # --- attendance: 20 weekdays ---
    days: list[date] = []
    d = date(2026, 9, 14)
    while len(days) < 20:
        if d.weekday() < 5:
            days.append(d)
        d += timedelta(days=1)
    for stu, cls in students:
        p_present = _clip(rng.gauss(0.92, 0.06), 0.6, 0.99)
        for day in days:
            if rng.random() < p_present:
                status = "late" if rng.random() < 0.05 else "present"
            else:
                status = "absent"
            session.add(Attendance(student_id=stu.id, class_id=cls.id,
                                   attended_on=day, status=status))

    session.commit()
    return {
        "schools": 1, "teachers": len(teachers), "classes": len(classes),
        "students": len(students), "parents": len(parent_specs),
        "assessments": submitted_counts["assessments"],
        "responses": submitted_counts["responses"],
    }


def main() -> None:
    from app.database.session import SessionLocal

    with SessionLocal() as session:
        summary = seed(session)
    if summary:
        print("Seeded SYNTHETIC demo data:", summary)
        print(f"Demo login password for all demo users: {DEMO_PASSWORD}")


if __name__ == "__main__":
    main()
