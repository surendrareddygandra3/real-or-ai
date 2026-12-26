"""Tests for the scores and for the rule that chooses the best model."""

import numpy as np
import pytest
from sklearn.metrics import f1_score

from scripts.choose_model import choose
from src.evaluation.scores import f1_and_repeats, middle_range

SIZES = {"cnn": 4, "hybrid": 6}


def test_the_score_is_the_same_as_in_scikit_learn():
    chooser = np.random.default_rng(1)
    is_ai = chooser.random(500) < 0.4
    says_ai = is_ai ^ (chooser.random(500) < 0.2)
    score, repeats = f1_and_repeats(says_ai, is_ai, [str(i // 2) for i in range(500)])
    assert score == pytest.approx(f1_score(is_ai, says_ai, average="macro") * 100)
    low, high = middle_range(repeats)
    assert low < score < high
    assert 4 < high - low < 12  # 500 images: about 3.5 points to each side


def test_copies_of_the_same_scene_do_not_make_the_range_smaller():
    chooser = np.random.default_rng(2)
    is_ai = chooser.random(200) < 0.5
    says_ai = is_ai ^ (chooser.random(200) < 0.2)
    scenes = [str(i) for i in range(200)]
    once = f1_and_repeats(says_ai, is_ai, scenes)[1]
    copied = f1_and_repeats(np.tile(says_ai, 5), np.tile(is_ai, 5), scenes * 5)[1]
    assert np.std(copied) == pytest.approx(np.std(once))


def test_a_clear_difference_wins():
    assert choose({"cnn": 90.0, "hybrid": 91.0}, SIZES) == ("hybrid", "higher score")
    assert choose({"cnn": 93.0, "hybrid": 91.0}, SIZES) == ("cnn", "higher score")


@pytest.mark.parametrize("hybrid", [90.9, 89.1])
def test_the_smaller_model_wins_a_tie(hybrid):
    assert choose({"cnn": 90.0, "hybrid": hybrid}, SIZES)[0] == "cnn"
