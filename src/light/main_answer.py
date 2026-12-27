"""Combine the answers of both models into one main answer.

The same rule was used in the tests, see results/rules.md.
"""

from dataclasses import dataclass
from typing import Literal

from src.light.checker import Answer

BEST_MODEL = "cnn"  # chosen in Phase 5, see docs/test-proof.md
SURE = 0.70  # below this the app says "Not sure"

WORDS = {"ai": "AI-generated", "real": "a real photo"}
TIP = "If you have it, try the original photo, not a screenshot or a copy from a chat app."


@dataclass(frozen=True)
class MainAnswer:
    """The one answer that the user sees first."""

    answer: Literal["ai", "real", "not_sure"]
    confidence: float | None  # of the best model. None for "not_sure"
    reason: str
    tip: str | None = None


def find_main_answer(answers: dict[str, Answer]) -> MainAnswer:
    """Give an answer only if all models agree and the best model is sure enough."""
    best = answers[BEST_MODEL]
    if any(answer.label != best.label for answer in answers.values()):
        return MainAnswer("not_sure", None, "The two models disagree.", TIP)
    agreed = f"Both models say that this is {WORDS[best.label]}"
    if best.confidence < SURE:
        return MainAnswer(
            "not_sure", None, f"{agreed}, but the best model is not sure enough.", TIP
        )
    return MainAnswer(best.label, best.confidence, f"{agreed}.")
