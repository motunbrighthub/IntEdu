"""MockNAtlasService: a deterministic, template-based stand-in. NOT a language model.

It serves a small library of hand-checked English content for a few topics and
does not translate. Every response says so via `Provenance.notice`. When the
real N-ATLAS endpoint is configured, `NAtlasAPIService` replaces this class
without any change to routes or UI.
"""

from app.ai.base import NAtlasService
from app.ai.schemas import (
    AIContext,
    Explanation,
    Intervention,
    ParentExplanation,
    PracticeQuestion,
    ResponseAnalysis,
    Translation,
)

MOCK_NOTICE_EN = "Demo content from a built-in template, not from the N-ATLAS model."
MOCK_NOTICE_TRANSLATE = (
    "Demo mode: this content is shown in English. Real {name} output requires the N-ATLAS model."
)

# Hand-checked content. Each worked example was verified by substitution.
LIBRARY: dict[str, dict] = {
    "quadratic equations": {
        "concept": "A quadratic equation has an x² term. It can have up to two solutions.",
        "explain": "A quadratic equation looks like ax² + bx + c = 0. To solve it by factorising, "
                   "find two numbers that multiply to give c and add to give b.",
        "example": "Solve x² + 5x + 6 = 0.",
        "steps": ["Find two numbers that multiply to 6 and add to 5: they are 2 and 3.",
                  "Write the factors: (x + 2)(x + 3) = 0.",
                  "Set each factor to zero: x + 2 = 0 or x + 3 = 0.",
                  "So x = -2 or x = -3.",
                  "Check: (-2)² + 5(-2) + 6 = 4 - 10 + 6 = 0."],
        "short": "x = -2 or x = -3",
        "practice": ("Solve x² - 5x + 6 = 0.", "x = 2 or x = 3"),
        "terms": ["quadratic equation", "factorise", "root"],
    },
    "factorisation": {
        "concept": "Factorising means writing an expression as a product of simpler expressions.",
        "explain": "To factorise x² + bx + c, look for two numbers that multiply to c and add to b.",
        "example": "Factorise x² + 7x + 12.",
        "steps": ["Find two numbers that multiply to 12 and add to 7: 3 and 4.",
                  "Write (x + 3)(x + 4).",
                  "Check by expanding: x² + 4x + 3x + 12 = x² + 7x + 12."],
        "short": "(x + 3)(x + 4)",
        "practice": ("Factorise x² + 9x + 20.", "(x + 4)(x + 5)"),
        "terms": ["factorise", "expression", "product"],
    },
    "algebra": {
        "concept": "Algebra uses letters to stand for numbers we do not know yet.",
        "explain": "To solve an equation, do the same thing to both sides until the letter is alone.",
        "example": "Solve 2x + 3 = 11.",
        "steps": ["Subtract 3 from both sides: 2x = 8.", "Divide both sides by 2: x = 4.",
                  "Check: 2(4) + 3 = 11."],
        "short": "x = 4",
        "practice": ("Solve 3x - 5 = 16.", "x = 7"),
        "terms": ["equation", "variable", "solve"],
    },
    "probability": {
        "concept": "Probability measures how likely an event is, from 0 (impossible) to 1 (certain).",
        "explain": "Probability = number of favourable outcomes ÷ total number of equally likely outcomes.",
        "example": "A bag has 3 red and 2 blue balls. What is the probability of picking a red ball?",
        "steps": ["Favourable outcomes (red): 3.", "Total outcomes: 3 + 2 = 5.", "Probability = 3/5."],
        "short": "3/5",
        "practice": ("A fair die is rolled. What is the probability of an even number?", "3/6 = 1/2"),
        "terms": ["probability", "outcome", "event"],
    },
    "statistics": {
        "concept": "The mean is the sum of the values divided by how many values there are.",
        "explain": "Add all the values, then divide by the number of values.",
        "example": "Find the mean of 4, 6, 8, 10, 12.",
        "steps": ["Add: 4 + 6 + 8 + 10 + 12 = 40.", "Count the values: 5.", "Mean = 40 ÷ 5 = 8."],
        "short": "8",
        "practice": ("Find the median of 3, 7, 9, 12, 15.", "9"),
        "terms": ["mean", "median", "data"],
    },
}

GENERIC = {
    "concept": "Break the idea into small steps and practise each one.",
    "explain": "This topic is not yet in the demo library. In the real system N-ATLAS writes this explanation.",
    "example": "A worked example would appear here.",
    "steps": ["Read the question carefully.", "Identify what is being asked.", "Work step by step.",
              "Check your answer."],
    "short": "Not available in demo mode.",
    "practice": ("A practice question would appear here.", "Answer would appear here."),
    "terms": [],
}


def _entry(topic: str) -> tuple[dict, bool]:
    key = topic.strip().lower()
    return (LIBRARY[key], True) if key in LIBRARY else (GENERIC, False)


class MockNAtlasService(NAtlasService):
    name = "mock"
    model = "mock-template-v1"

    def _notice(self, ctx: AIContext, in_library: bool = True) -> str:
        parts = [MOCK_NOTICE_EN]
        if ctx.language != "en":
            parts.append(MOCK_NOTICE_TRANSLATE.format(name=ctx.language_name))
        if not in_library:
            parts.append("This topic is outside the demo library.")
        return " ".join(parts)

    def generate_explanation(self, ctx, question):
        e, found = _entry(ctx.topic)
        pq, pa = e["practice"]
        return (
            Explanation(
                simple_explanation=e["explain"], key_concept=e["concept"], example=e["example"],
                step_by_step=list(e["steps"]), practice_question=PracticeQuestion(question=pq, answer=pa),
                short_answer=e["short"], english_terms=list(e["terms"]),
            ),
            self.provenance(ctx.language, self._notice(ctx, found)),
        )

    def translate_educational_content(self, ctx, content):
        return (
            Translation(translated_text=content, english_terms=[]),
            self.provenance(ctx.target_language or ctx.language, self._notice(ctx)),
        )

    def generate_practice_questions(self, ctx, count):
        e, found = _entry(ctx.topic)
        pq, pa = e["practice"]
        qs = [PracticeQuestion(question=pq, answer=pa, difficulty=2)]
        return qs[: max(1, count)], self.provenance(ctx.language, self._notice(ctx, found))

    def analyse_student_response(self, ctx, question, correct_answer, student_answer):
        norm = lambda s: "".join(s.lower().split())
        ok = norm(student_answer) == norm(correct_answer)
        fb = ("Well done. Your answer matches." if ok else
              "Good effort. Compare your steps with the worked example and try once more.")
        nxt = "Try a slightly harder question." if ok else "Review the worked example, then retry."
        return ResponseAnalysis(is_correct=ok, feedback=fb, next_step=nxt), self.provenance(
            ctx.language, self._notice(ctx))

    def generate_teacher_intervention(self, ctx, group_label, group_size):
        e, found = _entry(ctx.topic)
        pq, pa = e["practice"]
        topic = ctx.topic or "the topic"
        return (
            Intervention(
                learning_objective=f"Students can solve basic {topic.lower()} problems correctly and explain each step.",
                short_explanation=f"{e['concept']} {e['explain']}",
                worked_example=f"{e['example']} " + " ".join(e["steps"]),
                classroom_activity=(f"Pair work ({group_size} students in this group): each pair solves the "
                                    f"worked example, swaps with another pair and checks each other's steps."),
                practice_questions=[PracticeQuestion(question=pq, answer=pa)],
                assessment=[PracticeQuestion(question=pq, answer=pa)],
                answer_guide=[f"Answer to the practice question: {pa}", "Award marks for method as well as the final answer."],
                recommended_duration_minutes=40,
            ),
            self.provenance(ctx.language, self._notice(ctx, found)),
        )

    def generate_parent_explanation(self, ctx, strength, needs_support, score):
        s = (f"Your child is making good progress in {strength} and scored {score} overall in {ctx.subject}. "
             f"{needs_support} needs a little more practice. "
             "You can help by encouraging short, regular practice sessions and praising effort.")
        return (
            ParentExplanation(summary=s, support_actions=[
                "Set aside 15 minutes a day for practice.",
                f"Ask your child to explain one {needs_support} example to you.",
                "Praise effort, not just results.",
                "Speak with the class teacher if you have concerns."]),
            self.provenance(ctx.language, self._notice(ctx)),
        )
