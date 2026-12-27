"""Correct the confidence of the trained models, and choose the copies for the app.

Needs the file made by scripts.score_images. Takes a few seconds, without a GPU.
Example: python -m scripts.correct_confidence --models models/trained-20-rounds
"""

import argparse
import csv
import random
import sys
from pathlib import Path

import torch
from sklearn.metrics import f1_score

from src.common.config import MODELS_DIR, PREPARED_FILE, RESULTS_DIR, SEED
from src.common.logger import get_logger, setup_logging
from src.evaluation.confidence import confidence_error, find_temperature
from src.models import MODEL_CLASSES
from src.models.files import save_safely

logger = get_logger(__name__)


def read_options() -> argparse.Namespace:
    """Read the options typed after the program name."""
    parser = argparse.ArgumentParser(description="Correct the confidence of trained models")
    parser.add_argument("--models", type=Path, required=True, help="folder with <name>/<model>.pt")
    parser.add_argument("--scores", type=Path, default=RESULTS_DIR / "validation-scores.csv")
    parser.add_argument(
        "--images", type=Path, nargs="+", default=[PREPARED_FILE], help="lists with the groups"
    )
    parser.add_argument("--output", type=Path, default=MODELS_DIR, help="folder for the app models")
    parser.add_argument("--results", type=Path, default=RESULTS_DIR)
    parser.add_argument("--table", default="confidence.csv", help="name of the result file")
    return parser.parse_args()


def first_half(names: list[str], images_files: list[Path]) -> torch.Tensor:
    """Mark half of the images. Similar images and their copies stay in the same half."""
    group = {}
    for images_file in images_files:
        with images_file.open(encoding="utf-8", newline="") as file:
            group |= {row["file_name"]: row["group"] for row in csv.DictReader(file)}
    groups = sorted({group[name] for name in names})
    chosen = set(random.Random(SEED).sample(groups, len(groups) // 2))
    return torch.tensor([group[name] in chosen for name in names])


def measure(scores: torch.Tensor, labels: torch.Tensor, half: torch.Tensor) -> dict[str, float]:
    """Find the temperature, and measure the confidence before and after the correction.

    For a fair measurement, each half is corrected with the temperature of the other half.
    """
    corrected = scores.clone()
    for part in (half, ~half):
        corrected[part] = scores[part] / find_temperature(scores[~part], labels[~part])
    return {
        "temperature": round(find_temperature(scores, labels), 4),
        "gap_before": round(confidence_error(scores, labels) * 100, 2),
        "gap_after": round(confidence_error(corrected, labels) * 100, 2),
    }


def damaged_f1(rows: list[dict[str, str]], name: str) -> float:
    """Return the F1 score of one model on the damaged images. A mixed model has none saved."""
    damaged = [row for row in rows if row["damaged"] == "1"]
    labels = [int(row["label"]) for row in damaged]
    says_ai = [int(float(row[name]) > 0) for row in damaged]
    return round(float(f1_score(labels, says_ai, average="macro")), 4)


def main() -> int:
    """Correct every model, and save the best copy of each kind for the app."""
    options = read_options()
    setup_logging("correct_confidence")
    with options.scores.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    labels = torch.tensor([float(row["label"]) for row in rows])
    half = first_half([row["file_name"] for row in rows], options.images)

    options.output.mkdir(parents=True, exist_ok=True)
    options.results.mkdir(parents=True, exist_ok=True)
    results = []
    for kind in MODEL_CLASSES:
        copies = []
        for path in sorted(options.models.glob(f"*/{kind}.pt")):
            name = path.parent.name
            scores = torch.tensor([float(row[name]) for row in rows], dtype=torch.double)
            saved = torch.load(path, map_location="cpu", weights_only=True)
            if "damaged_f1" not in saved["details"]:
                saved["details"]["damaged_f1"] = damaged_f1(rows, name)
            result = {"model": name, "damaged_f1": saved["details"]["damaged_f1"]}
            result |= measure(scores, labels, half)
            text = "%s | temperature %.2f | gap before %.1f, after %.1f points"
            logger.info(text, name, *list(result.values())[2:])
            saved["details"]["temperature"] = result["temperature"]
            copies.append((result, saved))
        if not copies:
            raise FileNotFoundError(f"No '{kind}' models in {options.models}")
        best, saved = max(copies, key=lambda copy: copy[0]["damaged_f1"])
        saved["details"]["copy"] = best["model"]
        save_safely(saved, options.output / f"{kind}.pt")
        logger.info("For the app: %s", best["model"])
        results += [result | {"in_app": result is best} for result, _ in copies]

    with (options.results / options.table).open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, results[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    return 0


if __name__ == "__main__":
    sys.exit(main())
