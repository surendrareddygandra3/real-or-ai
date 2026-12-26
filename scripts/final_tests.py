"""Run the final tests. They run only once, with the rules in results/rules.md.

Rehearse first: "validation" uses images whose scores are known, and must give them again.
On Kaggle:     python -m scripts.final_tests --sets validation test hidden
On the laptop: python -m scripts.final_tests --sets real-life
"""

import argparse
import csv
import sys
from pathlib import Path

import torch
from torch.utils.data import Dataset

from scripts.score_images import score
from src.common.config import MODELS_DIR, PREPARED_DIR, REAL_LIFE_DIR, RESULTS_DIR
from src.common.logger import get_logger, setup_logging
from src.data.real_life import list_files
from src.evaluation.fingerprint import require_unchanged
from src.models.checker import prepare_pixels
from src.models.files import load_model
from src.training.dataset import PreparedImages

logger = get_logger("scripts.final_tests")

TRAININGS = "trained-20-rounds"
# Which copies each set needs: False = as it is, True = damaged. Fixed in the rules
COPIES = {"validation": [False, True], "test": [False, True], "hidden": [False]}


class RealLifePhotos(Dataset):
    """The real-life set, prepared in the same way as in the app."""

    def __init__(self, folder: Path, shared: bool, limit: int | None = None) -> None:
        self.folder = folder
        parts = [folder / "shared"] if shared else [folder / "phone", folder / "ai"]
        names = [p.relative_to(folder).as_posix() for part in parts for p in list_files(part)]
        self.items = [(name, float("ai" in name.split("/")[:2])) for name in names[:limit]]

    def __len__(self) -> int:
        """Return the number of photos."""
        return len(self.items)

    def __getitem__(self, position: int) -> tuple[torch.Tensor, float]:
        """Return one photo as whole numbers, and its label: 1 = AI, 0 = real."""
        name, label = self.items[position]
        return prepare_pixels(self.folder / name), label


def read_options() -> argparse.Namespace:
    """Read the options typed after the program name."""
    parser = argparse.ArgumentParser(description="Run the final tests, only once")
    parser.add_argument("--sets", nargs="+", choices=[*COPIES, "real-life"], required=True)
    parser.add_argument("--models", type=Path, default=MODELS_DIR, help=f"folder of {TRAININGS}")
    parser.add_argument("--data", type=Path, default=PREPARED_DIR, help="folder with images.csv")
    parser.add_argument("--real-life", type=Path, default=REAL_LIFE_DIR)
    parser.add_argument("--output", type=Path, default=RESULTS_DIR, help="folder for the scores")
    parser.add_argument("--workers", type=int, default=0, help="programs that load images")
    parser.add_argument("--limit", type=int, help="rehearse with only this many images")
    options = parser.parse_args()
    if options.limit and options.sets != ["validation"]:
        parser.error("--limit is only for the rehearsal with validation images")
    return options


def load_all_models(folder: Path, device: str) -> dict[str, torch.nn.Module]:
    """Load the six trained models, after checking that nobody changed them."""
    models = {}
    for path in sorted((folder / TRAININGS).glob("*/*.pt")):
        if not path.stem.endswith("-last"):
            name = path.relative_to(folder).as_posix()
            require_unchanged(f"model {name}", folder, [name])
            models[path.parent.name] = load_model(path)[0].to(device)
    if len(models) != 6:
        raise FileNotFoundError(f"Found {len(models)} of 6 models in {folder / TRAININGS}")
    return models


def get_images(name: str, options: argparse.Namespace) -> list[tuple[int, Dataset]]:
    """Return the image sets of one test, after checking that nobody changed the images."""
    if name == "real-life":
        for part in ("phone", "ai", "shared"):
            files = list_files(options.real_life / part)
            names = [path.relative_to(options.real_life).as_posix() for path in files]
            require_unchanged(f"images real-life {part}", options.real_life, names)
        return [(int(s), RealLifePhotos(options.real_life, s)) for s in (False, True)]
    sets = [
        (int(d), PreparedImages(options.data, name, False, damaged=d, limit=options.limit))
        for d in COPIES[name]
    ]
    if name != "validation":
        require_unchanged(f"images {name}", options.data, [file for file, _ in sets[0][1].items])
    return sets


def check_rehearsal(path: Path) -> None:
    """Stop if the rehearsal does not give the scores that we already know."""
    with (RESULTS_DIR / "validation-scores.csv").open(encoding="utf-8", newline="") as file:
        known = {(row["file_name"], row["damaged"]): row for row in csv.DictReader(file)}
    with path.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    names = list(rows[0])[3:]
    pairs = [
        (float(row[name]), float(known[row["file_name"], row["damaged"]][name]))
        for row in rows
        for name in names
    ]
    different = sum((new > 0) != (old > 0) for new, old in pairs)
    largest = max(abs(new - old) for new, old in pairs)
    logger.info("Rehearsal: %d answers, %d different", len(pairs), different)
    logger.info("Rehearsal: largest difference in a score %.4f", largest)
    if different > len(pairs) / 1000:
        raise ValueError("The rehearsal went wrong. The final tests were not started")


def main() -> int:
    """Score every image of the chosen sets with every model, and save the scores."""
    options = read_options()
    setup_logging("final_tests")
    paths = {name: options.output / f"{name}-scores.csv" for name in options.sets}
    if "validation" in paths:
        paths["validation"] = options.output / "rehearsal-scores.csv"
    for name, path in paths.items():
        if path.exists() and name != "validation":
            raise FileExistsError(f"{path.name} exists. The final tests run only once")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    models = load_all_models(options.models, device)
    logger.info("Models, all unchanged: %s", ", ".join(models))

    options.output.mkdir(parents=True, exist_ok=True)
    for name, path in paths.items():
        rows = []
        for damaged, images in get_images(name, options):
            scores = score(models, images, options.workers, device).tolist()
            for (file_name, label), values in zip(images.items, scores, strict=True):
                numbers = [f"{value:.4f}" for value in values]
                rows.append([file_name, int(label), damaged, *numbers])
        with path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(["file_name", "label", "damaged", *models])
            writer.writerows(rows)
        logger.info("Saved %s with %d rows", path.name, len(rows))
        if name == "validation":
            check_rehearsal(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
