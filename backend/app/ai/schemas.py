from typing import Literal

from pydantic import BaseModel, Field


class AIContext(BaseModel):
    """Input shared by all N-ATLAS calls."""

    language: str = Field(description="Output language code: en, yo, ha, ig")
    language_name: str = "English"
    source_language: str = "en"
    target_language: str | None = None
    subject: str = ""
    topic: str = ""
    student_level: str = ""
    context: str = ""


class PracticeQuestion(BaseModel):
    question: str
    answer: str
    difficulty: int | None = None


class Explanation(BaseModel):
    simple_explanation: str
    key_concept: str
    example: str
    step_by_step: list[str]
    practice_question: PracticeQuestion
    short_answer: str
    english_terms: list[str] = []


class Translation(BaseModel):
    translated_text: str
    english_terms: list[str] = []


class ResponseAnalysis(BaseModel):
    is_correct: bool
    feedback: str
    next_step: str


class Intervention(BaseModel):
    learning_objective: str
    short_explanation: str
    worked_example: str
    classroom_activity: str
    practice_questions: list[PracticeQuestion]
    assessment: list[PracticeQuestion]
    answer_guide: list[str]
    recommended_duration_minutes: int


class ParentExplanation(BaseModel):
    summary: str
    support_actions: list[str]


class Provenance(BaseModel):
    """Attached to every AI response so mock output can never pass as model output."""

    generated_by: Literal["mock", "api"]
    model: str
    language: str
    notice: str = ""
