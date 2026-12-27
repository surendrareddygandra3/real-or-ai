"""Repeat the tests with the two models in the app, and compare every score with the saved one.

A demonstration in half a minute:  python -m scripts.repeat_tests --quick
The whole new exam, 2 minutes:     python -m scripts.repeat_tests
All tests of both rounds:          add --sets new-exam real-life test hidden
"""

import argparse
import csv
import sys
import time

import numpy as np
import torch
from torch.utils.data import Dataset, Subset

from scripts.final_tests import COPIES, RealLifePhotos
from scripts.new_exam import check_exam
from scripts.score_images import score
from src.common.config import (
    MODELS_DIR,
    NEW_EXAM_DIR,
    PREPARED_DIR,
    REAL_LIFE_DIR,
    RESULTS_DIR,
)
from src.common.logger import get_logger, setup_logging
from src.data.real_life import list_files
from src.evaluation.fingerprint import NEW_MODELS_LOCK_FILE, require_unchanged
from src.evaluation.scores import f1_and_repeats
from src.models import MODEL_CLASSES
from src.models.files import load_model
from src.training.dataset import PreparedImages

logger = get_logger("scripts.repeat_tests")

# The new exam was the first use of its images. The others were used in the first round already
SAVED = {
    "new-exam": "new-exam-scores.csv",
    "real-life": "real-life-scores-second-use.csv",
    "test": "test-scores-second-use.csv",
    "hidden": "hidden-scores-second-use.csv",
}
QUICK = 20  # images of each copy in the short demonstration
LARGEST_GAP = 0.01  # a bigger difference means that something is not the same


def read_options() -> argparse.Namespace:
    """Read the options typed after the program name."""
    parser = argparse.ArgumentParser(description="Repeat the tests with the models in the app")
    parser.add_argument("--sets", nargs="+", choices=list(SAVED), default=["new-exam"])
    parser.add_argument("--quick", action="store_true", help=f"only {QUICK} images of each copy")
    parser.add_argument("--threads", type=int, help="use less of the computer, for example 3")
    return parser.parse_args()


def load_app_models() -> dict[str, torch.nn.Module]:
    """Load the models of the app, after checking that they are the ones that were tested."""
    models = {}
    for kind in MODEL_CLASSES:
        require_unchanged(f"model new {kind}.pt", MODELS_DIR, [f"{kind}.pt"], NEW_MODELS_LOCK_FILE)
        models[f"new-{kind}"] = load_model(MODELS_DIR / f"{kind}.pt")[0]
    return models


def get_images(name: str) -> list[tuple[int, Dataset]]:
    """Return the copies of one test, after checking that nobody changed the images."""
    if name == "new-exam":
        check_exam()
        return [(int(shared), RealLifePhotos(NEW_EXAM_DIR, shared)) for shared in (False, True)]
    if name == "real-life":
        for part in ("phone", "ai", "shared"):
            files = list_files(REAL_LIFE_DIR / part)
            names = [path.relative_to(REAL_LIFE_DIR).as_posix() for path in files]
            require_unchanged(f"images real-life {part}", REAL_LIFE_DIR, names)
        return [(int(shared), RealLifePhotos(REAL_LIFE_DIR, shared)) for shared in (False, True)]
    sets = [
        (int(damaged), PreparedImages(PREPARED_DIR, name, training=False, damaged=damaged))
        for damaged in COPIES[name]
    ]
    require_unchanged(f"images {name}", PREPARED_DIR, [file for file, _ in sets[0][1].items])
    return sets


def score_set(models: dict, name: str, quick: bool) -> list[dict]:
    """Return one row for every image, with the score of both models."""
    rows = []
    for damaged, images in get_images(name):
        places = range(len(images))
        if quick:  # spread over the whole test, so there are real photos and AI images
            places = np.linspace(0, len(images) - 1, QUICK).astype(int).tolist()
        start = time.perf_counter()
        scores = score(models, Subset(images, places), 0, "cpu").tolist()
        for place, values in zip(places, scores, strict=True):
            file_name, label = images.items[place]
            row = {"file_name": file_name, "label": int(label), "damaged": damaged}
            rows.append(row | {m: f"{v:.4f}" for m, v in zip(models, values, strict=True)})
        seconds = time.perf_counter() - start
        text = "damaged copies" if damaged else "images as they are"
        logger.info("%s: %d %s in %.0f seconds", name, len(places), text, seconds)
    return rows


def compare(rows: list[dict], saved: list[dict], models: list[str]) -> bool:
    """Return True if every image gets the same scores as in the saved file."""
    known = {(row["file_name"], row["damaged"]): row for row in saved}
    pairs = [
        (float(row[model]), float(known[row["file_name"], str(row["damaged"])][model]))
        for row in rows
        for model in models
    ]
    same = sum((new > 0) == (old > 0) for new, old in pairs)
    largest = max(abs(new - old) for new, old in pairs)
    logger.info("The same answer: %d of %d", same, len(pairs))
    logger.info("Largest difference in a score: %.4f", largest)
    return same == len(pairs) and largest <= LARGEST_GAP


def show_scores(name: str, rows: list[dict], models: list[str]) -> None:
    """Show the F1 score of both models, for each kind of copy."""
    for damaged in sorted({row["damaged"] for row in rows}):
        part = [row for row in rows if row["damaged"] == damaged]
        is_ai = np.array([row["label"] == 1 for row in part])
        for model in models:
            says_ai = np.array([float(row[model]) > 0 for row in part])
            f1, _ = f1_and_repeats(says_ai, is_ai, [row["file_name"] for row in part])
            text = "damaged copies" if damaged else "images as they are"
            logger.info("%s, %s | %s | F1 %.1f", name, text, model, f1)


def main() -> int:
    """Repeat the chosen tests. Return 1 if a score is not the same as the saved one."""
    options = read_options()
    setup_logging("repeat_tests")
    if options.threads:
        torch.set_num_threads(options.threads)
    models = load_app_models()
    logger.info("Both models are the ones that were tested")
    all_same = True
    for name in options.sets:
        rows = score_set(models, name, options.quick)
        path = RESULTS_DIR / SAVED[name]
        if path.exists():
            with path.open(encoding="utf-8", newline="") as file:
                all_same &= compare(rows, list(csv.DictReader(file)), list(models))
        elif not options.quick:
            with path.open("w", encoding="utf-8", newline="") as file:
                writer = csv.DictWriter(file, rows[0], lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
            logger.info("Saved %s with %d rows", path.name, len(rows))
        if not options.quick:  # a score of a few images says nothing
            show_scores(name, rows, list(models))
    logger.info("RESULT: %s", "every score is the same" if all_same else "NOT THE SAME")
    return 0 if all_same else 1


if __name__ == "__main__":
    sys.exit(main())
