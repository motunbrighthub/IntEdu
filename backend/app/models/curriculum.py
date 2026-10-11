from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

LEVELS = ("JSS1", "JSS2", "JSS3", "SS1", "SS2", "SS3")
LEVELS_SQL = ", ".join(f"'{lv}'" for lv in LEVELS)


class Language(TimestampMixin, Base):
    """Supported languages. Adding a language is a data change, not a code change."""

    __tablename__ = "languages"

    code: Mapped[str] = mapped_column(String(8), primary_key=True)  # en, yo, ha, ig
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    native_name: Mapped[str] = mapped_column(String(50), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class Subject(TimestampMixin, Base):
    __tablename__ = "subjects"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)

    topics: Mapped[list["Topic"]] = relationship(back_populates="subject")


class Topic(TimestampMixin, Base):
    __tablename__ = "topics"
    __table_args__ = (UniqueConstraint("subject_id", "name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    subject_id: Mapped[int] = mapped_column(
        ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)

    subject: Mapped[Subject] = relationship(back_populates="topics")


class TopicPrerequisite(Base):
    """Directed edge: `prerequisite_id` should be understood before `topic_id`."""

    __tablename__ = "topic_prerequisites"
    __table_args__ = (
        CheckConstraint("topic_id <> prerequisite_id", name="no_self_prerequisite"),
    )

    topic_id: Mapped[int] = mapped_column(
        ForeignKey("topics.id", ondelete="CASCADE"), primary_key=True
    )
    prerequisite_id: Mapped[int] = mapped_column(
        ForeignKey("topics.id", ondelete="CASCADE"), primary_key=True, index=True
    )


class Curriculum(TimestampMixin, Base):
    """Which topics are taught at which level/term, and in what order."""

    __tablename__ = "curriculum"
    __table_args__ = (
        UniqueConstraint("topic_id", "level"),
        CheckConstraint(f"level IN ({LEVELS_SQL})", name="level_valid"),
        CheckConstraint("term BETWEEN 1 AND 3", name="term_valid"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    subject_id: Mapped[int] = mapped_column(
        ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    topic_id: Mapped[int] = mapped_column(
        ForeignKey("topics.id", ondelete="CASCADE"), nullable=False, index=True
    )
    level: Mapped[str] = mapped_column(String(8), nullable=False)
    term: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
