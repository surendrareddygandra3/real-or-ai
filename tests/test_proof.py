"""Tests for the proof tables and for the program that repeats the tests."""

import pytest

from scripts.make_proof import app_line, find_mistakes, join_scores, score_lines
from scripts.repeat_tests import compare

TEMPERATURES = {"old-cnn": 1.0, "old-hybrid": 1.0, "new-cnn": 1.0, "new-hybrid": 1.0}


def image(name: str, label: int, old: float, new: float) -> dict[str, str]:
    """Return one row where both old models agree, and both new ones too."""
    row = {"file_name": name, "label": str(label), "damaged": "0"}
    old_scores = {"old-cnn": str(old), "old-hybrid": str(old)}
    return row | old_scores | {"new-cnn": str(new), "new-hybrid": str(new)}


ROWS = [
    image("a", 1, -5, 5),  # the old models miss it
    image("b", 1, 5, 5),
    image("c", 0, -5, -5),
    image("d", 0, -5, 0.1),  # the new models are wrong, but not sure
]


def test_old_and_new_scores_are_joined():
    old = [{"file_name": "a", "label": "1", "damaged": "0", "cnn-43": "1", "hybrid-43": "2"}]
    new = [{"file_name": "a", "label": "1", "damaged": "0", "new-cnn": "3", "new-hybrid": "4"}]
    row = join_scores([old, new], "0")[0]
    assert [row[m] for m in ("old-cnn", "old-hybrid", "new-cnn", "new-hybrid")] == list("1234")
    with pytest.raises(ValueError, match="no score"):
        join_scores([old], "0")


def test_the_score_table_shows_old_new_and_change():
    line = score_lines("x", ROWS * 5, [str(number) for number in range(20)])[0]
    assert (line["old_ai_found"], line["new_ai_found"]) == ("50.0", "100.0")
    assert (line["old_f1"], line["new_f1"], line["change"]) == ("73.3", "73.3", "+0.0")


def test_the_answers_of_the_app_add_up_to_100():
    line = app_line("x", "new", ROWS, TEMPERATURES)
    assert (line["Right"], line["Not sure"], line["Wrong"]) == ("75.0", "25.0", "0.0")


def test_only_mistakes_of_the_new_models_are_listed():
    mistakes = find_mistakes("x", ROWS, ["tool"] * 4, TEMPERATURES)
    assert [(line["file_name"], line["wrong"]) for line in mistakes] == [("d", "both")]


def test_a_different_score_is_noticed():
    saved = [{"file_name": "a", "damaged": "0", "new-cnn": "2.0"}]
    same = {"file_name": "a", "damaged": 0, "new-cnn": "2.0004"}
    assert compare([same], saved, ["new-cnn"])
    assert not compare([same | {"new-cnn": "2.5"}], saved, ["new-cnn"])
    assert not compare(
        [same | {"new-cnn": "-0.001"}], [saved[0] | {"new-cnn": "0.001"}], ["new-cnn"]
    )
