"""Make the charts of the training report.

Example: python -m scripts.make_training_charts --models models/trained-20-rounds
"""

import argparse
import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # only saves files, opens no window

import matplotlib.pyplot as plt
import numpy as np

from src.common.config import DOCS_IMAGES_DIR, RESULTS_DIR
from src.common.logger import get_logger, setup_logging

logger = get_logger("scripts.make_training_charts")

# These two colours also look different to people with colour blindness
COLOURS = {"cnn": "#2a78d6", "hybrid": "#c22f4e"}
NAMES = {"cnn": "Model 1 (CNN)", "hybrid": "Model 2 (CNN + Transformer)"}
TEXT, SOFT_TEXT, GRID = "#191919", "#666666", "#e4e4e4"
STEPS = [0.5, 0.7, 0.8, 0.9, 0.95, 0.99, 1.0]  # the answers are grouped by their confidence


def read_histories(folder: Path) -> list[dict[str, str]]:
    """Return every round of every training."""
    rows = []
    for path in sorted(folder.glob("*/*-history.csv")):
        with path.open(encoding="utf-8", newline="") as file:
            rows += [{"training": path.parent.name} | row for row in csv.DictReader(file)]
    if not rows:
        raise FileNotFoundError(f"No training histories in {folder}")
    return rows


def write_rows(path: Path, rows: list[dict]) -> None:
    """Save rows as a CSV file."""
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def clean(axis, title: str) -> None:
    """Give a chart its title and remove the lines that are not needed."""
    axis.set_title(title, loc="left", fontsize=11, fontweight="bold", color=TEXT, pad=8)
    axis.spines[["top", "right", "left"]].set_visible(False)
    axis.spines["bottom"].set_color(GRID)
    axis.tick_params(length=0, labelsize=9, colors=TEXT)
    axis.grid(axis="y", color=GRID, linewidth=0.8)
    axis.set_axisbelow(True)


def chart_rounds(rows: list[dict[str, str]]):
    """Chart of the scores after every round: each training thin, the average thick."""
    figure, axes = plt.subplots(1, 2, figsize=(9, 3.7), sharey=True)
    columns = {"f1": "Clean photos", "damaged_f1": "Damaged photos"}
    for axis, (column, title) in zip(axes, columns.items(), strict=True):
        for kind, colour in COLOURS.items():
            names = sorted({row["training"] for row in rows if row["training"].startswith(kind)})
            scores = np.array(
                [[float(r[column]) * 100 for r in rows if r["training"] == name] for name in names]
            )
            rounds = np.arange(1, scores.shape[1] + 1)
            axis.plot(rounds, scores.T, color=colour, linewidth=0.9, alpha=0.35)
            axis.plot(rounds, scores.mean(axis=0), color=colour, linewidth=2.2, label=NAMES[kind])
        clean(axis, title)
        axis.set_xticks([1, 5, 10, 15, 20])
        axis.set_xlabel("Round", fontsize=9, color=SOFT_TEXT)
    axes[0].set_ylabel("F1 score", fontsize=9, color=SOFT_TEXT)
    axes[0].legend(loc="lower right", frameon=False, fontsize=9, labelcolor=TEXT)
    return figure


def chart_confidence(scores: list[dict[str, str]], temperatures: dict[str, float]):
    """Chart of how often each model is right, for answers of the same confidence."""
    figure, axes = plt.subplots(1, 2, figsize=(9, 3.9), sharey=True)
    truth = np.array([int(row["label"]) for row in scores]) == 1
    for axis, (name, temperature) in zip(axes, temperatures.items(), strict=True):
        colour = COLOURS[name.split("-")[0]]
        raw = np.array([float(row[name]) for row in scores])
        right = (raw > 0) == truth
        axis.plot([50, 100], [50, 100], color=SOFT_TEXT, linewidth=1.2, linestyle=(0, (4, 3)))
        axis.text(61, 64.5, "perfect", fontsize=8.5, color=SOFT_TEXT, rotation=36, ha="center")
        looks = {
            "Before": (1.0, {"alpha": 0.45, "marker": "o", "markerfacecolor": "white"}),
            "After": (temperature, {"marker": "o"}),
        }
        for label, (divide, look) in looks.items():
            confidence = 1 / (1 + np.exp(-np.abs(raw) / divide))
            group = np.digitize(confidence, STEPS[1:-1])
            points = [
                (confidence[group == number].mean() * 100, right[group == number].mean() * 100)
                for number in np.unique(group)
            ]
            axis.plot(*zip(*points, strict=True), color=colour, linewidth=2, label=label, **look)
        clean(axis, NAMES[name.split("-")[0]])
        axis.set_xlabel("How sure the model says it is (%)", fontsize=9, color=SOFT_TEXT)
        axis.legend(loc="lower right", frameon=False, fontsize=9, labelcolor=TEXT)
    axes[0].set_ylabel("How often it is right (%)", fontsize=9, color=SOFT_TEXT)
    return figure


def main() -> int:
    """Save the rounds of every training in one file, and make both charts."""
    parser = argparse.ArgumentParser(description="Make the charts of the training report")
    parser.add_argument("--models", type=Path, required=True, help="folder with the histories")
    options = parser.parse_args()
    setup_logging("make_training_charts")
    plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]

    rows = read_histories(options.models)
    write_rows(RESULTS_DIR / "training-rounds.csv", rows)
    with (RESULTS_DIR / "validation-scores.csv").open(encoding="utf-8", newline="") as file:
        scores = list(csv.DictReader(file))
    with (RESULTS_DIR / "confidence.csv").open(encoding="utf-8", newline="") as file:
        temperatures = {
            row["model"]: float(row["temperature"])
            for row in csv.DictReader(file)
            if row["in_app"] == "True"
        }
    pictures = {
        "training-rounds.png": chart_rounds(rows),
        "training-confidence.png": chart_confidence(scores, temperatures),
    }
    for name, figure in pictures.items():
        figure.tight_layout()
        figure.savefig(DOCS_IMAGES_DIR / name, dpi=170, facecolor="white")
        logger.info("[4.5] Saved docs/images/%s", name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
