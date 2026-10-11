from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.ai.schemas import Explanation, Intervention, PracticeQuestion, Provenance, Translation


class LanguageOut(BaseModel):
    code: str
    name: str
    native_name: str


class SubjectOut(BaseModel):
    id: int
    code: str
    name: str


class ClassOut(BaseModel):
    id: int
    name: str
    level: str
    subjects: list[SubjectOut]


class MetaOut(BaseModel):
    languages: list[LanguageOut]
    subjects: list[SubjectOut]
    classes: list[ClassOut]


class TopicStatOut(BaseModel):
    topic_id: int
    topic: str
    average_pct: float
    students_assessed: int
    students_struggling: int


class GroupOut(BaseModel):
    label: str
    kind: str
    topic_id: int | None
    topic: str | None
    reason: str
    student_ids: list[int]
    student_names: list[str]


class LearningGapsOut(BaseModel):
    class_id: int
    subject_id: int
    total_students: int
    struggling_threshold_pct: float
    topics: list[TopicStatOut]
    groups: list[GroupOut]
    note: str = "Groups are computed from assessment scores with fixed thresholds. Teachers can review and override."


class BucketOut(BaseModel):
    label: str
    count: int


class ClassAnalyticsOut(BaseModel):
    class_id: int
    subject_id: int
    class_name: str
    subject_name: str
    total_students: int
    average_pct: float | None
    topics: list[TopicStatOut]
    score_distribution: list[BucketOut]
    demo_data: bool


class RecommendationOut(BaseModel):
    step: int
    kind: str
    topic: str | None
    title: str
    rationale: str


class StudentGapsOut(BaseModel):
    student_id: int
    subject_id: int
    topic_scores: dict[str, float]
    recommendations: list[RecommendationOut]


class ChildOut(BaseModel):
    student_id: int
    name: str
    level: str


class ParentSummaryOut(BaseModel):
    student_id: int
    subject: str
    overall_pct: float
    strength: str
    needs_support: str
    summary: str
    support_actions: list[str]
    provenance: Provenance


class ExplainRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    language: str = Field(default="en", min_length=2, max_length=8)
    subject_id: int | None = None
    topic: str = Field(default="", max_length=150)
    student_level: str = Field(default="SS2", max_length=8)
    context: str = Field(default="", max_length=1000)


class ExplainResponse(BaseModel):
    explanation: Explanation
    provenance: Provenance


class TranslateRequest(BaseModel):
    content: str = Field(min_length=1, max_length=4000)
    source_language: str = "en"
    target_language: str


class TranslateResponse(BaseModel):
    translation: Translation
    provenance: Provenance


class PracticeRequest(BaseModel):
    topic: str = Field(min_length=1, max_length=150)
    subject_id: int | None = None
    language: str = "en"
    student_level: str = "SS2"
    count: int = Field(default=3, ge=1, le=10)


class PracticeResponse(BaseModel):
    questions: list[PracticeQuestion]
    provenance: Provenance


class InterventionRequest(BaseModel):
    class_id: int
    subject_id: int
    group_label: str = Field(min_length=1, max_length=100)
    topic_id: int | None = None
    group_size: int = Field(default=1, ge=1, le=200)
    language: str = "en"


class InterventionOut(BaseModel):
    id: int
    class_id: int
    subject_id: int
    group_label: str
    language_code: str
    status: Literal["draft", "approved", "rejected"]
    content: Intervention
    provenance: Provenance
    teacher_note: str | None = None
    created_at: datetime


class InterventionReview(BaseModel):
    status: Literal["approved", "rejected"]
    teacher_note: str | None = Field(default=None, max_length=1000)
