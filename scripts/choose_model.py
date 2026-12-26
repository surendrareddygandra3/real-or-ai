"""Choose the best model with the rules in results/rules.md.

Uses the damaged validation images, and never the final test images. Takes a few seconds.
Run from the project folder: python -m scripts.choose_model
"""

import csv
import statistics
import sys
import time

import numpy as np
import torch

from src.common.config import IMAGE_SIZE, MODELS_DIR, PREPARED_FILE, RESULTS_DIR
from src.common.logger import get_logger, setup_logging
from src.evaluation.scores import f1_and_repeats, middle_range
from src.models import MODEL_CLASSES
from src.models.checker import load_models

logger = get_logger("scripts.choose_model")

TIE = 1.0  # scores that are less than 1 point apart count as equal


def choose(scores: dict[str, float], sizes: dict[str, int]) -> tuple[str, str]:
    """Return the winner and the reason."""
    first, second = sorted(scores, key=scores.get, reverse=True)
    if scores[first] - scores[second] >= TIE:
        return first, "higher score"
    return min(sizes, key=sizes.get), "tie, smaller and faster model"


@torch.inference_mode()
def measure_speed(models: dict, repeats: int = 40) -> dict[str, float]:
    """Return the milliseconds per photo on this computer. The models take turns, to be fair."""
    photo = torch.randn(1, 3, IMAGE_SIZE, IMAGE_SIZE)
    times = {name: [] for name in models}
    for number in range(repeats + 5):
        for name in sorted(models, reverse=number % 2 == 0):
            start = time.perf_counter()
            models[name](photo)
            if number >= 5:  # the first rounds are slower, because everything is still starting
                times[name].append((time.perf_counter() - start) * 1000)
    return {name: statistics.median(values) for name, values in times.items()}


def main() -> int:
    """Compare both models and save the choice."""
    setup_logging("choose_model")
    with PREPARED_FILE.open(encoding="utf-8", newline="") as file:
        group = {row["file_name"]: row["group"] for row in csv.DictReader(file)}
    with (RESULTS_DIR / "validation-scores.csv").open(encoding="utf-8", newline="") as file:
        rows = [row for row in csv.DictReader(file) if row["damaged"] == "1"]
    is_ai = np.array([row["label"] == "1" for row in rows])
    groups = [group[row["file_name"]] for row in rows]

    scores, repeats, trainings = {}, {}, {}
    for kind in MODEL_CLASSES:
        names = [name for name in rows[0] if name.startswith(f"{kind}-")]
        results = [
            f1_and_repeats(np.array([float(row[name]) > 0 for row in rows]), is_ai, groups)
            for name in names
        ]
        trainings[kind] = [score for score, _ in results]
        scores[kind] = statistics.mean(trainings[kind])
        repeats[kind] = np.mean([many for _, many in results], axis=0)

    models = load_models(MODELS_DIR, list(MODEL_CLASSES))
    sizes = {name: sum(p.numel() for p in model.parameters()) for name, model in models.items()}
    speed = measure_speed(models)
    winner, reason = choose(scores, sizes)

    lines = []
    for kind in MODEL_CLASSES:
        low, high = middle_range(repeats[kind])
        lines.append(
            {
                "model": kind,
                "average_f1": f"{scores[kind]:.2f}",
                "range_low": f"{low:.2f}",
                "range_high": f"{high:.2f}",
                "trainings": " ".join(f"{score:.2f}" for score in trainings[kind]),
                "parameters": sizes[kind],
                "milliseconds": f"{speed[kind]:.0f}",
                "best_in_our_tests": kind == winner,
                "reason": reason if kind == winner else "",
            }
        )
        logger.info("[5.2] %s", " | ".join(f"{k} {v}" for k, v in lines[-1].items()))
    first, second = MODEL_CLASSES
    low, high = middle_range(repeats[first] - repeats[second])
    gap = scores[first] - scores[second]
    logger.info("[5.2] %s minus %s: %.2f, range %.2f to %.2f", first, second, gap, low, high)

    with (RESULTS_DIR / "chosen-model.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, lines[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(lines)
    logger.info("[5.2] Best in our tests: %s (%s)", winner, reason)
    return 0


if __name__ == "__main__":
    sys.exit(main())
