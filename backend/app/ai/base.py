from abc import ABC, abstractmethod

from app.ai.schemas import (
    AIContext,
    Explanation,
    Intervention,
    ParentExplanation,
    PracticeQuestion,
    Provenance,
    ResponseAnalysis,
    Translation,
)


class NAtlasService(ABC):
    """Contract for the multilingual AI layer. Swap implementations via NATLAS_PROVIDER."""

    name: str  # "mock" | "api"
    model: str

    def provenance(self, language: str, notice: str = "") -> Provenance:
        return Provenance(generated_by=self.name, model=self.model, language=language, notice=notice)  # type: ignore[arg-type]

    @abstractmethod
    def generate_explanation(self, ctx: AIContext, question: str) -> tuple[Explanation, Provenance]: ...

    @abstractmethod
    def translate_educational_content(self, ctx: AIContext, content: str) -> tuple[Translation, Provenance]: ...

    @abstractmethod
    def generate_practice_questions(self, ctx: AIContext, count: int) -> tuple[list[PracticeQuestion], Provenance]: ...

    @abstractmethod
    def analyse_student_response(
        self, ctx: AIContext, question: str, correct_answer: str, student_answer: str
    ) -> tuple[ResponseAnalysis, Provenance]: ...

    @abstractmethod
    def generate_teacher_intervention(
        self, ctx: AIContext, group_label: str, group_size: int
    ) -> tuple[Intervention, Provenance]: ...

    @abstractmethod
    def generate_parent_explanation(
        self, ctx: AIContext, strength: str, needs_support: str, score: str
    ) -> tuple[ParentExplanation, Provenance]: ...
