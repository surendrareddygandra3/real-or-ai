"""Test if real or AI can be guessed without looking at the picture, only from simple numbers.

A score near 50 is good: it means that only the content of the images tells them apart.
Run from the project folder: python -m scripts.cheat_test
"""

import csv
import random
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import balanced_accuracy_score

from src.common.config import PREPARED_DIR, PREPARED_FILE, RESULTS_DIR, SEED
from src.common.logger import get_logger, setup_logging
from src.data.damage import damage_randomly
from src.data.prepare import load_image
from src.data.quality import fine_detail, measure

logger = get_logger("scripts.cheat_test")

SIMPLE = ["file_size", "sharpness", "contrast", "brightness", "colour"]
# Each clue with the places of its numbers. Fine detail has 16 numbers per image. The last clue
# is measured after the random damage of the training, so it shows what a model can still use
CLUES = {name: [place] for place, name in enumerate(SIMPLE)} | {
    "all": list(range(5)),
    "fine_detail": list(range(5, 21)),
    "fine_detail_in_training": list(range(21, 37)),
}
SPLITS = ["test", "hidden"]
WORKERS = 4


def find_clues(file_name: str) -> list[float]:
    """Return the simple numbers of one image."""
    path = PREPARED_DIR / file_name
    image = load_image(path)
    numbers = measure(image) | {"file_size": path.stat().st_size}
    damaged = damage_randomly(image, random.Random(file_name))
    return [*(numbers[name] for name in SIMPLE), *fine_detail(image), *fine_detail(damaged)]


def read_clues() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return the simple numbers, the labels (1 = AI) and the splits of all prepared images."""
    with PREPARED_FILE.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    with ProcessPoolExecutor(WORKERS) as pool:
        clues = list(pool.map(find_clues, [row["file_name"] for row in rows], chunksize=100))
    labels = np.array([row["label"] == "ai" for row in rows], dtype=int)
    return np.array(clues), labels, np.array([row["split"] for row in rows])


def main() -> int:
    """Learn to guess from the training images, and score the guesses on the others."""
    setup_logging("cheat_test")
    logger.info("[4.1] Measuring the prepared images")
    clues, labels, splits = read_clues()
    train = splits == "train"
    results = []
    for name, columns in CLUES.items():
        guesser = HistGradientBoostingClassifier(
            max_iter=120, class_weight="balanced", random_state=SEED
        )
        numbers = clues[:, columns]
        guesser.fit(numbers[train], labels[train])
        scores = [
            100 * balanced_accuracy_score(labels[part], guesser.predict(numbers[part]))
            for part in (splits == split for split in SPLITS)
        ]
        results.append([name, *(f"{score:.1f}" for score in scores)])
        logger.info("[4.1] %-23s | test %.1f | hidden %.1f", name, *scores)

    RESULTS_DIR.mkdir(exist_ok=True)
    with (RESULTS_DIR / "cheat_test.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["clue", *SPLITS])
        writer.writerows(results)
    logger.info("[4.1] Finished. Guessing gives 50")
    return 0


if __name__ == "__main__":
    sys.exit(main())
