"""F1 scores, and the range that shows how much they could change with other images."""

import numpy as np

from src.common.config import SEED

REPEATS = 2000


def f1_from_counts(counts: np.ndarray) -> np.ndarray:
    """Return the F1 score (0 to 100) from: AI found, real blamed, AI missed, real accepted."""
    found, blamed, missed, accepted = np.moveaxis(counts, -1, 0)
    wrong = blamed + missed
    # The average of the score for AI images and the score for real photos
    return 50 * (2 * found / (2 * found + wrong) + 2 * accepted / (2 * accepted + wrong))


def f1_and_repeats(
    says_ai: np.ndarray, is_ai: np.ndarray, groups: list[str]
) -> tuple[float, np.ndarray]:
    """Return the F1 score, and the scores of many repeats with randomly chosen scenes.

    Images of the same scene stay together, because they are not independent. The choice is the
    same in every call, so the repeats of two models can be compared one by one.
    """
    names, place = np.unique(groups, return_inverse=True)
    kind = np.where(is_ai, np.where(says_ai, 0, 2), np.where(says_ai, 1, 3))
    counts = np.zeros((len(names), 4))
    np.add.at(counts, (place, kind), 1)
    chooser = np.random.default_rng(SEED)
    picks = chooser.multinomial(len(names), np.full(len(names), 1 / len(names)), size=REPEATS)
    return float(f1_from_counts(counts.sum(axis=0))), f1_from_counts(picks @ counts)


def middle_range(repeats: np.ndarray) -> tuple[float, float]:
    """Return the range that holds 95 of 100 repeats."""
    low, high = np.percentile(repeats, [2.5, 97.5])
    return float(low), float(high)
