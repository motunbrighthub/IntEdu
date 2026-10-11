"""Assessment engine tables; also the ExamGap foundation (item-level data)."""

from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin

ASSESSMENT_KINDS = ("diagnostic", "quiz", "test", "exam")
QUESTION_TYPES = ("multiple_choice", "short_answer", "structured")
ATTENDANCE_STATUSES = ("present", "absent", "late")


def _in(values: tuple[str, ...]) -> str:
    return ", ".join(f"'{v}'" for v in values)


class Assessment(TimestampMixin, Base):
    __tablename__ = "assessments"
    __table_args__ = (
        CheckConstraint(f"kind IN ({_in(ASSESSMENT_KINDS)})", name="kind_valid"),
        Index("ix_assessments_class_subject_date", "class_id", "subject_id", "assessed_on"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    class_id: Mapped[int] = mapped_column(
        ForeignKey("classes.id", ondelete="CASCADE"), nullable=False
    )
    subject_id: Mapped[int] = mapped_column(
        ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_by_teacher_id: Mapped[int | None] = mapped_column(
        ForeignKey("teachers.id", ondelete="SET NULL"), index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    assessed_on: Mapped[date] = mapped_column(Date, nullable=False)
    pass_mark_pct: Mapped[float] = mapped_column(Float, nullable=False, default=40.0)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class Question(TimestampMixin, Base):
    __tablename__ = "questions"
    __table_args__ = (
        UniqueConstraint("assessment_id", "position"),
        CheckConstraint(f"question_type IN ({_in(QUESTION_TYPES)})", name="type_valid"),
        CheckConstraint("difficulty BETWEEN 1 AND 5", name="difficulty_valid"),
        CheckConstraint("marks > 0", name="marks_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    assessment_id: Mapped[int] = mapped_column(
        ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    topic_id: Mapped[int] = mapped_column(
        ForeignKey("topics.id"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    question_type: Mapped[str] = mapped_column(String(20), nullable=False)
    difficulty: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    learning_objective: Mapped[str] = mapped_column(String(300), nullable=False)
    correct_answer: Mapped[str] = mapped_column(Text, nullable=False)
    marks: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class StudentResponse(TimestampMixin, Base):
    __tablename__ = "student_responses"
    __table_args__ = (
        UniqueConstraint("question_id", "student_id"),
        Index("ix_student_responses_student_submitted", "student_id", "submitted_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    question_id: Mapped[int] = mapped_column(
        ForeignKey("questions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), nullable=False
    )
    response_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    marks_awarded: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    # Generated on the device so offline sync retries are idempotent.
    client_submission_id: Mapped[str | None] = mapped_column(String(64), unique=True)


class StudentTopicScore(TimestampMixin, Base):
    __tablename__ = "student_topic_scores"
    __table_args__ = (
        UniqueConstraint("student_id", "topic_id", "assessment_id"),
        CheckConstraint("score_pct BETWEEN 0 AND 100", name="score_range"),
        CheckConstraint("questions_attempted > 0", name="attempted_positive"),
        Index("ix_student_topic_scores_topic", "topic_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    topic_id: Mapped[int] = mapped_column(ForeignKey("topics.id"), nullable=False)
    assessment_id: Mapped[int] = mapped_column(
        ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    score_pct: Mapped[float] = mapped_column(Float, nullable=False)
    questions_attempted: Mapped[int] = mapped_column(Integer, nullable=False)


class Attendance(TimestampMixin, Base):
    __tablename__ = "attendance"
    __table_args__ = (
        UniqueConstraint("student_id", "class_id", "attended_on"),
        CheckConstraint(f"status IN ({_in(ATTENDANCE_STATUSES)})", name="status_valid"),
        Index("ix_attendance_class_date", "class_id", "attended_on"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), nullable=False
    )
    class_id: Mapped[int] = mapped_column(
        ForeignKey("classes.id", ondelete="CASCADE"), nullable=False
    )
    attended_on: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(10), nullable=False)
