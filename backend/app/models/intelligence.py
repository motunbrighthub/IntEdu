"""Derived and AI-related records. All AI output is reviewable by a human."""

from datetime import datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin

RECOMMENDATION_STATUSES = ("pending", "accepted", "overridden", "completed")
RECOMMENDATION_SOURCES = ("rules", "ml", "natlas", "teacher")
INTERVENTION_STATUSES = ("draft", "approved", "rejected")
RISK_LEVELS = ("low", "medium", "high")
AI_PROVIDERS = ("mock", "api")


def _in(values: tuple[str, ...]) -> str:
    return ", ".join(f"'{v}'" for v in values)


class LearningProfile(TimestampMixin, Base):
    """Latest skill profile for a student in a subject (EduLine)."""

    __tablename__ = "learning_profiles"
    __table_args__ = (UniqueConstraint("student_id", "subject_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    subject_id: Mapped[int] = mapped_column(
        ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    primary_weak_topic_id: Mapped[int | None] = mapped_column(
        ForeignKey("topics.id", ondelete="SET NULL")
    )
    secondary_weak_topic_id: Mapped[int | None] = mapped_column(
        ForeignKey("topics.id", ondelete="SET NULL")
    )
    topic_scores: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    overall_pct: Mapped[float | None] = mapped_column(Float)


class Recommendation(TimestampMixin, Base):
    __tablename__ = "recommendations"
    __table_args__ = (
        CheckConstraint(f"status IN ({_in(RECOMMENDATION_STATUSES)})", name="status_valid"),
        CheckConstraint(f"source IN ({_in(RECOMMENDATION_SOURCES)})", name="source_valid"),
        Index("ix_recommendations_student_status", "student_id", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), nullable=False
    )
    topic_id: Mapped[int | None] = mapped_column(ForeignKey("topics.id", ondelete="SET NULL"))
    kind: Mapped[str] = mapped_column(String(30), nullable=False)  # review, learn, practice, reassess
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    details: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    priority: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)
    source: Mapped[str] = mapped_column(String(10), nullable=False, default="rules")
    status: Mapped[str] = mapped_column(String(12), nullable=False, default="pending")
    reviewed_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    override_note: Mapped[str | None] = mapped_column(Text)


class AIInteraction(Base):
    """Audit trail of every AI call. Keep payloads minimal: no unnecessary student PII."""

    __tablename__ = "ai_interactions"
    __table_args__ = (
        CheckConstraint(f"provider IN ({_in(AI_PROVIDERS)})", name="provider_valid"),
        Index("ix_ai_interactions_user_created", "user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    feature: Mapped[str] = mapped_column(String(40), nullable=False)
    language_code: Mapped[str] = mapped_column(ForeignKey("languages.code"), nullable=False)
    provider: Mapped[str] = mapped_column(String(10), nullable=False)
    model: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    request: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    response: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    latency_ms: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ok")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Intervention(TimestampMixin, Base):
    """A teacher intervention plan. Starts as draft; teacher approves, edits or rejects."""

    __tablename__ = "interventions"
    __table_args__ = (
        CheckConstraint(f"status IN ({_in(INTERVENTION_STATUSES)})", name="status_valid"),
        Index("ix_interventions_class_subject", "class_id", "subject_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    class_id: Mapped[int] = mapped_column(
        ForeignKey("classes.id", ondelete="CASCADE"), nullable=False
    )
    subject_id: Mapped[int] = mapped_column(
        ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False
    )
    topic_id: Mapped[int | None] = mapped_column(ForeignKey("topics.id", ondelete="SET NULL"))
    created_by_teacher_id: Mapped[int | None] = mapped_column(
        ForeignKey("teachers.id", ondelete="SET NULL"), index=True
    )
    group_label: Mapped[str] = mapped_column(String(100), nullable=False)
    language_code: Mapped[str] = mapped_column(ForeignKey("languages.code"), nullable=False)
    content: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(10), nullable=False, default="draft")
    ai_interaction_id: Mapped[int | None] = mapped_column(
        ForeignKey("ai_interactions.id", ondelete="SET NULL")
    )
    teacher_note: Mapped[str | None] = mapped_column(Text)


class RiskScore(Base):
    """Educational support indicator, not a prediction of a student's future."""

    __tablename__ = "risk_scores"
    __table_args__ = (
        CheckConstraint(f"level IN ({_in(RISK_LEVELS)})", name="level_valid"),
        CheckConstraint("probability IS NULL OR probability BETWEEN 0 AND 1", name="probability_range"),
        Index("ix_risk_scores_student_computed", "student_id", "computed_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), nullable=False
    )
    subject_id: Mapped[int | None] = mapped_column(
        ForeignKey("subjects.id", ondelete="CASCADE"), index=True
    )
    level: Mapped[str] = mapped_column(String(10), nullable=False)
    probability: Mapped[float | None] = mapped_column(Float)
    factors: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    model_version: Mapped[str] = mapped_column(String(50), nullable=False)
    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
