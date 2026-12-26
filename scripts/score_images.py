"""Write down the score that every trained model gives to every image of one split.

Runs on Kaggle, because looking at thousands of images is slow without a GPU.
Example: python -m scripts.score_images --models models/trained-20-rounds
"""

import argparse
import csv
import sys
from pathlib import Path

import torch
from sklearn.metrics import f1_score
from torch.utils.data import DataLoader

from src.common.config import PREPARED_DIR, RESULTS_DIR
from src.common.logger import get_logger, setup_logging
from src.models.files import load_model
from src.training.dataset import PreparedImages, normalise

logger = get_logger(__name__)


def read_options() -> argparse.Namespace:
    """Read the options typed after the program name."""
    parser = argparse.ArgumentParser(description="Write down the scores of trained models")
    parser.add_argument("--models", type=Path, required=True, help="folder with <name>/<model>.pt")
    parser.add_argument("--data", type=Path, default=PREPARED_DIR, help="folder with images.csv")
    # The test images are used only once, at the very end, so they are not a choice here
    parser.add_argument("--split", choices=["validation"], default="validation")
    parser.add_argument("--output", type=Path, default=RESULTS_DIR, help="folder for the scores")
    parser.add_argument("--workers", type=int, default=0, help="programs that load images")
    parser.add_argument("--limit", type=int, help="use only this many images, for a quick test")
    return parser.parse_args()


@torch.inference_mode()
def score(models: dict, images: PreparedImages, workers: int, device: str) -> torch.Tensor:
    """Return one row for every image, with one score for every model."""
    rows = []
    # Every image is loaded once and shown to all models, because loading is the slow part
    for batch, _ in DataLoader(images, batch_size=32, num_workers=workers):
        batch = normalise(batch.to(device))
        rows.append(torch.stack([model(batch).float().cpu() for model in models.values()], dim=1))
    return torch.cat(rows)


def main() -> int:
    """Score the clean and the damaged copies of the images."""
    options = read_options()
    setup_logging("score_images")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    files = [path for path in options.models.glob("*/*.pt") if not path.stem.endswith("-last")]
    if not files:
        raise FileNotFoundError(f"No trained models in {options.models}")
    models = {path.parent.name: load_model(path)[0].to(device) for path in sorted(files)}
    logger.info("Models: %s", ", ".join(models))

    options.output.mkdir(parents=True, exist_ok=True)
    path = options.output / f"{options.split}-scores.csv"
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["file_name", "label", "damaged", *models])
        for damaged in (False, True):
            images = PreparedImages(
                options.data, options.split, training=False, damaged=damaged, limit=options.limit
            )
            scores = score(models, images, options.workers, device)
            labels = [int(label) for _, label in images.items]
            for (name, _), label, row in zip(images.items, labels, scores.tolist(), strict=True):
                writer.writerow([name, label, int(damaged), *(f"{value:.4f}" for value in row)])
            for name, column in zip(models, scores.T, strict=True):
                f1 = f1_score(labels, (column > 0).int().numpy(), average="macro") * 100
                logger.info("%s | %s | F1 %.1f", "damaged" if damaged else "clean  ", name, f1)
    logger.info("Saved %s", path.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
