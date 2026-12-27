"""Give the new exam to the old and the new app models. It runs only once.

The rules are in results/rules-round-2.md. Takes a few minutes on a laptop, without a GPU.
Lock the new models:  python -m scripts.new_exam --lock
Rehearse first:       python -m scripts.new_exam --rehearse
Run the exam:         python -m scripts.new_exam
"""

import argparse
import csv
import sys
from pathlib import Path

import torch

from scripts.final_tests import RealLifePhotos
from scripts.score_images import score
from src.common.config import (
    NEW_EXAM_DIR,
    NEW_MODELS_DIR,
    OLD_MODELS_DIR,
    REAL_LIFE_DIR,
    RESULTS_DIR,
)
from src.common.logger import get_logger, setup_logging
from src.data.real_life import list_files
from src.evaluation.fingerprint import (
    NEW_LOCK_FILE,
    NEW_MODELS_LOCK_FILE,
    fingerprint,
    require_unchanged,
)
from src.models import MODEL_CLASSES
from src.models.files import load_model

logger = get_logger("scripts.new_exam")

KNOWN_SCORES = RESULTS_DIR / "real-life-scores.csv"  # the first exam, for the rehearsal
OLD_COPIES = {"old-cnn": "cnn-43", "old-hybrid": "hybrid-43"}  # their names in that file
LARGEST_GAP = 0.01  # the same model and photo must give the same score again


def read_options() -> argparse.Namespace:
    """Read the options typed after the program name."""
    parser = argparse.ArgumentParser(description="Give the new exam to the models, only once")
    parser.add_argument("--lock", action="store_true", help="save the codes of the new models")
    parser.add_argument("--rehearse", action="store_true", help="use the first exam instead")
    parser.add_argument("--output", type=Path, default=RESULTS_DIR, help="folder for the scores")
    return parser.parse_args()


def lock_new_models() -> None:
    """Write down the fingerprints of the new models, so nobody can change them later."""
    if NEW_MODELS_LOCK_FILE.exists():
        raise FileExistsError(f"{NEW_MODELS_LOCK_FILE.name} exists. The models are locked already")
    names = [f"{kind}.pt" for kind in MODEL_CLASSES]
    rows = [[f"model new {name}", 1, fingerprint(NEW_MODELS_DIR, [name])] for name in names]
    with NEW_MODELS_LOCK_FILE.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["what", "files", "fingerprint"])
        writer.writerows(rows)


def load_both_rounds() -> dict[str, torch.nn.Module]:
    """Load the old and the new app models, after checking that nobody changed them."""
    models = {}
    for kind in MODEL_CLASSES:
        name = f"{kind}.pt"
        require_unchanged(f"model {name}", OLD_MODELS_DIR, [name], NEW_LOCK_FILE)
        require_unchanged(f"model new {name}", NEW_MODELS_DIR, [name], NEW_MODELS_LOCK_FILE)
        models[f"old-{kind}"] = load_model(OLD_MODELS_DIR / name)[0]
        models[f"new-{kind}"] = load_model(NEW_MODELS_DIR / name)[0]
    return models


def check_exam() -> None:
    """Stop if an image of the exam was changed, added or removed since it was locked."""
    for part in ("phone", "ai", "shared"):
        names = [p.relative_to(NEW_EXAM_DIR).as_posix() for p in list_files(NEW_EXAM_DIR / part)]
        require_unchanged(f"images new exam {part}", NEW_EXAM_DIR, names, NEW_LOCK_FILE)


def check_rehearsal(rows: list[dict]) -> None:
    """Stop if the old models do not give the scores that we already know."""
    with KNOWN_SCORES.open(encoding="utf-8", newline="") as file:
        known = {(row["file_name"], row["damaged"]): row for row in csv.DictReader(file)}
    if len(rows) != len(known):
        raise ValueError(f"{len(rows)} images instead of {len(known)}")
    largest = max(
        abs(float(row[new]) - float(known[row["file_name"], str(row["damaged"])][old]))
        for row in rows
        for new, old in OLD_COPIES.items()
    )
    logger.info("[5B.6] Rehearsal: largest difference in a score %.4f", largest)
    if largest > LARGEST_GAP:
        raise ValueError("The rehearsal went wrong. Do not start the exam")


def main() -> int:
    """Score every photo with all four models, and save the scores."""
    options = read_options()
    setup_logging("new_exam")
    if options.lock:
        lock_new_models()
        logger.info("[5B.6] The new models are locked")
        return 0
    name = "real-life-scores-second-use.csv" if options.rehearse else "new-exam-scores.csv"
    path = options.output / name
    if path.exists():
        raise FileExistsError(f"{path.name} exists. The exam runs only once")
    models = load_both_rounds()
    folder = REAL_LIFE_DIR if options.rehearse else NEW_EXAM_DIR
    if not options.rehearse:
        check_exam()
    logger.info("[5B.6] Models and images, all unchanged: %s", ", ".join(models))

    rows = []
    for shared in (False, True):
        photos = RealLifePhotos(folder, shared)
        scores = score(models, photos, 0, "cpu").tolist()
        for (file_name, label), values in zip(photos.items, scores, strict=True):
            numbers = {model: f"{value:.4f}" for model, value in zip(models, values, strict=True)}
            row = {"file_name": file_name, "label": int(label), "damaged": int(shared)}
            rows.append(row | numbers)
        logger.info("[5B.6] %d photos done", len(rows))
    if options.rehearse:
        check_rehearsal(rows)
    options.output.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    logger.info("[5B.6] Saved %s with %d rows", path.name, len(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
