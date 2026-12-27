"""Tests for the rule of the main answer."""

import csv

import numpy as np
import pytest

from scripts.report_final_tests import app_answer
from scripts.report_new_exam import read_temperatures
from src.common.config import RESULTS_DIR
from src.light.checker import Answer, to_answer
from src.light.main_answer import find_main_answer


@pytest.mark.parametrize(
    ("first", "second", "expected"),
    [
        (Answer("ai", 0.96), Answer("ai", 0.88), "ai"),
        (Answer("real", 0.95), Answer("real", 0.55), "real"),  # only Model 1 must be sure
        (Answer("real", 0.99), Answer("ai", 0.99), "not_sure"),
        (Answer("ai", 0.62), Answer("ai", 0.99), "not_sure"),
        (Answer("ai", 0.70), Answer("ai", 0.99), "ai"),  # exactly at the limit
    ],
)
def test_the_four_cases(first, second, expected):
    main = find_main_answer({"cnn": first, "hybrid": second})
    assert main.answer == expected
    assert main.confidence == (None if expected == "not_sure" else first.confidence)
    assert (main.tip is not None) == (expected == "not_sure")


def test_the_reason_fits():
    disagree = find_main_answer({"cnn": Answer("ai", 0.9), "hybrid": Answer("real", 0.9)})
    unsure = find_main_answer({"cnn": Answer("ai", 0.6), "hybrid": Answer("ai", 0.9)})
    assert "disagree" in disagree.reason
    assert "not sure enough" in unsure.reason


def test_the_app_uses_the_same_rule_as_the_tests():
    with (RESULTS_DIR / "new-exam-scores.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    scores = {
        kind: np.array([float(row[f"new-{kind}"]) for row in rows]) / temperature
        for kind in ("cnn", "hybrid")
        if (temperature := read_temperatures()[f"new-{kind}"])
    }
    tested = app_answer(*(1 / (1 + np.exp(-values)) for values in scores.values()))
    words = {1: "ai", 0: "real", -1: "not_sure"}
    for place, number in enumerate(tested):
        answers = {kind: to_answer(values[place]) for kind, values in scores.items()}
        assert find_main_answer(answers).answer == words[int(number)]
