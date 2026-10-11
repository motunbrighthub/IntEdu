import json

import httpx
import pytest

from app.ai.api_service import NAtlasAPIError, NAtlasAPIService
from app.ai.mock_service import LIBRARY, MockNAtlasService
from app.ai.prompt_loader import render_prompt
from app.ai.schemas import AIContext


def ctx(topic="Quadratic Equations", lang="en", name="English"):
    return AIContext(language=lang, language_name=name, subject="Mathematics", topic=topic, student_level="SS2")


def test_mock_is_labelled_mock_and_does_not_pretend_to_translate():
    out, prov = MockNAtlasService().generate_explanation(ctx(lang="yo", name="Yoruba"), "Explain quadratics")
    assert prov.generated_by == "mock" and "not from the N-ATLAS model" in prov.notice
    assert "Yoruba" in prov.notice and "English" in prov.notice


def test_library_math_is_correct():
    assert (-2) ** 2 + 5 * (-2) + 6 == 0 and (-3) ** 2 + 5 * (-3) + 6 == 0
    assert all(x * x - 5 * x + 6 == 0 for x in (2, 3))
    assert (3 + 4, 3 * 4) == (7, 12) and (4 + 5, 4 * 5) == (9, 20)
    assert 2 * 4 + 3 == 11 and 3 * 7 - 5 == 16
    assert sum([4, 6, 8, 10, 12]) / 5 == 8
    assert LIBRARY["probability"]["short"] == "3/5"


def test_unknown_topic_flagged_not_invented():
    _, prov = MockNAtlasService().generate_explanation(ctx(topic="Organic Chemistry"), "q")
    assert "outside the demo library" in prov.notice


def test_all_prompts_render():
    vals = dict(language_code="yo", language_name="Yoruba", subject="s", topic="t", student_level="SS2",
                context="", question="q", group_label="g", group_size=3, strength="a", needs_support="b",
                score="60%", source_language_code="en", target_language_code="yo", target_language_name="Yoruba",
                content="c", count=3, correct_answer="x", student_answer="y")
    for name in ("student_explanation", "teacher_intervention", "parent_summary", "translation",
                 "question_generation", "student_response_analysis"):
        text = render_prompt(name, **vals)
        assert "Do not invent curriculum facts" in text and "$" not in text


def _api(handler):
    return NAtlasAPIService("https://example.invalid/v1/chat", "key", "natlas-test",
                            client=httpx.Client(transport=httpx.MockTransport(handler)))


def test_api_service_parses_valid_response():
    payload = {"simple_explanation": "a", "key_concept": "b", "example": "c", "step_by_step": ["1"],
               "practice_question": {"question": "q", "answer": "a"}, "short_answer": "s", "english_terms": []}

    def handler(req):
        assert req.headers["authorization"] == "Bearer key"
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(payload)}}]})

    out, prov = _api(handler).generate_explanation(ctx(), "q")
    assert out.short_answer == "s" and prov.generated_by == "api" and prov.model == "natlas-test"


@pytest.mark.parametrize("resp", [
    httpx.Response(500, json={}),
    httpx.Response(200, json={"choices": [{"message": {"content": "not json"}}]}),
    httpx.Response(200, json={"choices": [{"message": {"content": "{\"wrong\": 1}"}}]}),
])
def test_api_service_failures_become_clean_errors(resp):
    with pytest.raises(NAtlasAPIError):
        _api(lambda req: resp).generate_explanation(ctx(), "q")


def test_explain_endpoint(client, login):
    r = client.post("/ai/explain", headers=login("student01"),
                    json={"question": "Explain quadratic equations.", "language": "yo",
                          "topic": "Quadratic Equations", "subject_id": 1, "student_level": "SS2"})
    assert r.status_code == 200
    body = r.json()
    assert body["provenance"]["generated_by"] == "mock" and body["provenance"]["language"] == "yo"
    assert body["explanation"]["short_answer"] == "x = -2 or x = -3"


def test_explain_rejects_unknown_language_and_anonymous(client, login):
    bad = client.post("/ai/explain", headers=login("student01"), json={"question": "Explain algebra", "language": "xx"})
    assert bad.status_code == 422
    assert client.post("/ai/explain", json={"question": "Explain algebra"}).status_code == 401


def test_ai_calls_are_logged(client, login, seeded_session):
    from sqlalchemy import func, select

    from app.models import AIInteraction

    before = seeded_session.scalar(select(func.count()).select_from(AIInteraction))
    client.post("/ai/practice", headers=login("student01"), json={"topic": "Algebra", "language": "en"})
    seeded_session.expire_all()
    assert seeded_session.scalar(select(func.count()).select_from(AIInteraction)) == before + 1


def test_intervention_flow_with_human_review(client, login):
    h = login("f.adeyemi")
    meta = client.get("/meta", headers=h).json()
    cls = next(c for c in meta["classes"] if c["name"] == "SS2 A")
    r = client.post("/interventions/generate", headers=h, json={
        "class_id": cls["id"], "subject_id": 1, "group_label": "Needs algebra foundations",
        "group_size": 5, "language": "ha"})
    assert r.status_code == 200
    iv = r.json()
    assert iv["status"] == "draft" and iv["provenance"]["generated_by"] == "mock"
    for key in ("learning_objective", "worked_example", "classroom_activity", "answer_guide"):
        assert iv["content"][key]
    rev = client.patch(f"/interventions/{iv['id']}", headers=h,
                       json={"status": "approved", "teacher_note": "Use in Tuesday's lesson"})
    assert rev.status_code == 200 and rev.json()["status"] == "approved"
    assert client.get("/interventions", params={"class_id": cls["id"]}, headers=h).json()[0]["id"] == iv["id"]


def test_student_cannot_generate_interventions(client, login):
    r = client.post("/interventions/generate", headers=login("student01"),
                    json={"class_id": 1, "subject_id": 1, "group_label": "x"})
    assert r.status_code == 403
