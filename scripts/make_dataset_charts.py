"""Make the charts and the example picture of the dataset report.

Run from the project folder: python -m scripts.make_dataset_charts
"""

import csv
import sys
from collections import Counter

import matplotlib

matplotlib.use("Agg")  # only saves files, opens no window

import matplotlib.pyplot as plt

from src.common.config import DOCS_IMAGES_DIR, PREPARED_FILE, REAL_LIFE_DIR, RESULTS_DIR
from src.common.logger import get_logger, setup_logging
from src.data.prepare import load_image, make_square

logger = get_logger("scripts.make_dataset_charts")

# These two colours also look different to people with colour blindness
COLOURS = {"real": "#00856f", "ai": "#d4660a"}
NAMES = {"real": "Real photos", "ai": "AI images"}
NEUTRAL = "#4a5b6c"  # for scores, which are not about real or AI
TEXT, SOFT_TEXT, GRID = "#191919", "#666666", "#e4e4e4"

SPLITS = {"train": "Training", "validation": "Validation", "test": "Test", "hidden": "Hidden tool"}
CLUES = {
    "file_size": "File size",
    "sharpness": "Sharpness",
    "contrast": "Contrast",
    "brightness": "Brightness",
    "colour": "Colour",
    "all": "All five together",
    "fine_detail": "Fine detail",
    "fine_detail_in_training": "Fine detail, in training",
}

# Only photos whose licence allows showing them. The report names the photographers.
EXAMPLES = {
    "Street": ("phone/03-streets/streets-07.jpg", "ai/z-image-turbo/03-streets-1.png"),
    "Food": ("phone/04-food/food-10.jpg", "ai/flux2-klein/04-food-1.png"),
    "Door": ("phone/02-plain/plain-01.jpg", "ai/flux2-klein/02-plain-3.png"),
    "Object": ("phone/07-objects/objects-01.jpg", "ai/flux2-klein/07-objects-3.png"),
    "Train": ("phone/10-random/random-03.jpg", "ai/z-image-turbo/10-random-3.png"),
    "Temple": ("phone/10-random/random-01.jpg", "ai/flux2-klein/10-random-2.png"),
}


def read_rows(path) -> list[dict[str, str]]:
    """Return the rows of a CSV file."""
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def clean(axis, title: str) -> None:
    """Give a chart its title and remove the lines that are not needed."""
    axis.set_title(title, loc="left", fontsize=11, fontweight="bold", color=TEXT, pad=8)
    axis.spines[["top", "right", "bottom"]].set_visible(False)
    axis.spines["left"].set_color(GRID)
    axis.tick_params(length=0, labelsize=9, colors=TEXT)
    axis.xaxis.set_visible(False)  # every bar has its number
    axis.invert_yaxis()


def add_numbers(axis, bars, form: str) -> None:
    """Write the number at the end of each bar."""
    numbers = axis.bar_label(bars, fmt=form, padding=4, fontsize=9, color=TEXT)
    for number in numbers:  # a white background, so that no line runs through a number
        number.set_bbox({"facecolor": "white", "edgecolor": "none", "pad": 1})
        number.set_zorder(5)


def chart_images(rows: list[dict[str, str]]):
    """Chart of the images per source, and of the images per group."""
    figure, (left, right) = plt.subplots(1, 2, figsize=(9, 3.7), width_ratios=[1.15, 1])
    sources = Counter((row["label"], row["source_or_tool"]) for row in rows)
    # Real sources first, and the biggest first
    ordered = sorted(sources, key=lambda key: (key[0] == "ai", -sources[key]))
    bars = left.barh(
        [name for _, name in ordered],
        [sources[key] for key in ordered],
        height=0.62,
        color=[COLOURS[label] for label, _ in ordered],
    )
    add_numbers(left, bars, "{:,.0f}")
    clean(left, "Images from each source")

    groups = Counter((row["split"], row["label"]) for row in rows)
    for shift, label in ((-0.19, "real"), (0.19, "ai")):
        bars = right.barh(
            [place + shift for place in range(len(SPLITS))],
            [groups[split, label] for split in SPLITS],
            height=0.34,
            color=COLOURS[label],
            label=NAMES[label],
        )
        add_numbers(right, bars, "{:,.0f}")
    right.set_yticks(range(len(SPLITS)), SPLITS.values())
    clean(right, "Images in each group")
    right.legend(loc="lower right", frameon=False, fontsize=9, labelcolor=TEXT)
    for axis in (left, right):
        axis.margins(x=0.14)
    return figure


def chart_cheat_test(rows: list[dict[str, str]]):
    """Chart of how well simple numbers can guess, next to the line of pure guessing."""
    figure, axes = plt.subplots(1, 2, figsize=(9, 3.3), sharey=True)
    for axis, split in zip(axes, ("test", "hidden"), strict=True):
        bars = axis.barh(
            [CLUES[row["clue"]] for row in rows],
            [float(row[split]) for row in rows],
            height=0.6,
            color=NEUTRAL,
        )
        add_numbers(axis, bars, "%.1f")
        clean(axis, SPLITS[split])
        axis.set_xlim(0, 100)
        axis.axvline(50, color=SOFT_TEXT, linewidth=1.5, linestyle=(0, (4, 3)))
        axis.text(51, 7.75, "50 = guessing", fontsize=8.5, color=SOFT_TEXT, va="center")
        axis.set_ylim(8.1, -0.6)
    return figure


def picture_examples():
    """Picture with real photos above, and AI images of the same kind of thing below."""
    figure, axes = plt.subplots(2, len(EXAMPLES), figsize=(9, 3.35))
    for column, (name, files) in zip(axes.T, EXAMPLES.items(), strict=True):
        for axis, file_name in zip(column, files, strict=True):
            axis.imshow(make_square(load_image(REAL_LIFE_DIR / file_name)))
            axis.set_xticks([])
            axis.set_yticks([])
            axis.spines[:].set_visible(False)
        column[0].set_title(name, fontsize=10, color=TEXT)
    for axis, label in zip(axes[:, 0], ("real", "ai"), strict=True):
        axis.set_ylabel(NAMES[label], fontsize=10, fontweight="bold", color=TEXT)
    return figure


def main() -> int:
    """Make and save the three pictures of the report."""
    setup_logging("make_dataset_charts")
    plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]
    pictures = {
        "dataset-images.png": chart_images(read_rows(PREPARED_FILE)),
        "dataset-cheat-test.png": chart_cheat_test(read_rows(RESULTS_DIR / "cheat_test.csv")),
        "dataset-examples.jpg": picture_examples(),
    }
    DOCS_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    for name, figure in pictures.items():
        figure.tight_layout()
        figure.savefig(DOCS_IMAGES_DIR / name, dpi=170, facecolor="white")
        logger.info("[3.8] Saved docs/images/%s", name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
