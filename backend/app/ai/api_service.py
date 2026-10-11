"""NAtlasAPIService: calls a real N-ATLAS endpoint.

ASSUMPTION (isolated in `_complete`): the endpoint accepts an OpenAI-compatible
chat-completions request and returns `choices[0].message.content` containing a
JSON object. If the real API differs, change `_complete` only.
Configure with NATLAS_PROVIDER=api, NATLAS_API_URL, NATLAS_API_KEY, NATLAS_MODEL.
This class has not been run against a live endpoint because none is available yet.
"""

import json
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.ai.base import NAtlasService
from app.ai.prompt_loader import render_prompt
from app.ai.schemas import (
    AIContext,
    Explanation,
    Intervention,
    ParentExplanation,
    PracticeQuestion,
    ResponseAnalysis,
    Translation,
)

T = TypeVar("T", bound=BaseModel)


class NAtlasAPIError(RuntimeError):
    pass


class NAtlasAPIService(NAtlasService):
    name = "api"

    def __init__(self, url: str, api_key: str, model: str, timeout: float = 45.0,
                 client: httpx.Client | None = None):
        self.url, self.api_key, self.model, self.timeout = url, api_key, model, timeout
        self._client = client

    def _complete(self, prompt: str) -> dict[str, Any]:
        payload = {"model": self.model, "messages": [{"role": "user", "content": prompt}],
                   "temperature": 0.2}
        headers = {"Authorization": f"Bearer {self.api_key}"}
        try:
            client = self._client or httpx.Client(timeout=self.timeout)
            resp = client.post(self.url, json=payload, headers=headers)
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]
            return json.loads(content)
        except (httpx.HTTPError, KeyError, IndexError, json.JSONDecodeError) as exc:
            raise NAtlasAPIError("N-ATLAS request failed or returned invalid JSON") from exc

    def _call(self, prompt_name: str, model_cls: type[T], **values: object) -> T:
        data = self._complete(render_prompt(prompt_name, **values))
        try:
            return model_cls.model_validate(data)
        except ValidationError as exc:
            raise NAtlasAPIError("N-ATLAS response did not match the expected structure") from exc

    @staticmethod
    def _base(ctx: AIContext) -> dict[str, object]:
        return dict(language_code=ctx.language, language_name=ctx.language_name, subject=ctx.subject,
                    topic=ctx.topic, student_level=ctx.student_level, context=ctx.context)

    def generate_explanation(self, ctx, question):
        out = self._call("student_explanation", Explanation, question=question, **self._base(ctx))
        return out, self.provenance(ctx.language)

    def translate_educational_content(self, ctx, content):
        out = self._call("translation", Translation, content=content,
                         source_language_code=ctx.source_language,
                         target_language_code=ctx.target_language or ctx.language,
                         target_language_name=ctx.language_name)
        return out, self.provenance(ctx.target_language or ctx.language)

    def generate_practice_questions(self, ctx, count):
        class _Qs(BaseModel):
            questions: list[PracticeQuestion]

        out = self._call("question_generation", _Qs, count=count, **self._base(ctx))
        return out.questions, self.provenance(ctx.language)

    def analyse_student_response(self, ctx, question, correct_answer, student_answer):
        out = self._call("student_response_analysis", ResponseAnalysis, question=question,
                         correct_answer=correct_answer, student_answer=student_answer, **self._base(ctx))
        return out, self.provenance(ctx.language)

    def generate_teacher_intervention(self, ctx, group_label, group_size):
        out = self._call("teacher_intervention", Intervention, group_label=group_label,
                         group_size=group_size, **self._base(ctx))
        return out, self.provenance(ctx.language)

    def generate_parent_explanation(self, ctx, strength, needs_support, score):
        out = self._call("parent_summary", ParentExplanation, strength=strength,
                         needs_support=needs_support, score=score, **self._base(ctx))
        return out, self.provenance(ctx.language)
