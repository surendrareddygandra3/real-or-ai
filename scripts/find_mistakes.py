"""List every photo that a model got wrong in the final tests, and make a picture of examples.

Run from the project folder: python -m scripts.find_mistakes
"""

import math
import sys

import matplotlib

matplotlib.use("Agg")  # only saves files, opens no window

import matplotlib.pyplot as plt

from scripts.report_final_tests import TESTS, read_rows, scene_and_source, write_rows
from src.common.config import DOCS_IMAGES_DIR, PREPARED_FILE, REAL_LIFE_DIR, RESULTS_DIR
from src.common.logger import get_logger, setup_logging
from src.data.prepare import load_image, make_square

logger = get_logger("scripts.find_mistakes")

# Real photos only with a licence that allows showing them. The page names the photographers
REAL = [
    "phone/10-random/random-03.jpg",
    "phone/02-plain/plain-09.jpg",
    "phone/03-streets/streets-07.jpg",
    "phone/07-objects/objects-01.jpg",
]
AI = [
    "ai/flux2-klein/08-dark-1.png",
    "ai/z-image-turbo/01-home-2.png",
    "ai/flux2-klein/03-streets-4.png",
    "ai/z-image-turbo/06-selfies-2.png",
]


def ai_chance(score: str, temperature: float) -> float:
    """Return how sure the model is that the photo is AI, from 0 to 1."""
    return 1 / (1 + math.exp(-float(score) / temperature))


def picture(chances: dict[str, list[float]]):
    """Picture with real photos called AI above, and AI images called real below."""
    figure, axes = plt.subplots(2, 4, figsize=(9, 5.2))
    for line, (names, title) in enumerate([(REAL, "Real photos"), (AI, "AI images")]):
        for axis, name in zip(axes[line], names, strict=True):
            axis.imshow(make_square(load_image(REAL_LIFE_DIR / name)))
            axis.set_xticks([])
            axis.set_yticks([])
            axis.spines[:].set_visible(False)
            first, second = (f"{chance:.0%}" for chance in chances[name])
            axis.set_xlabel(f"AI chance: {first} and {second}", fontsize=9, color="#191919")
        axes[line][0].set_ylabel(title, fontsize=10, fontweight="bold", color="#191919")
    return figure


def main() -> int:
    """Save the list and the picture."""
    setup_logging("find_mistakes")
    images = {row["file_name"]: row for row in read_rows(PREPARED_FILE)}
    in_app = [
        (row["model"], float(row["temperature"]))
        for row in read_rows(RESULTS_DIR / "confidence.csv")
        if row["in_app"] == "True"
    ]
    mistakes, chances = [], {}
    for test, (file_name, copies) in TESTS.items():
        rows = read_rows(RESULTS_DIR / f"{file_name}-scores.csv")
        for row in (row for row in rows if row["damaged"] == copies):
            both = [ai_chance(row[name], temperature) for name, temperature in in_app]
            chances[row["file_name"]] = both if test == "real-life" else []
            wrong = [(chance > 0.5) != (row["label"] == "1") for chance in both]
            if any(wrong):
                mistakes.append(
                    {
                        "test": test,
                        "file_name": row["file_name"],
                        "truth": "ai" if row["label"] == "1" else "real",
                        "source": scene_and_source(row["file_name"], images)[1],
                        "wrong": "both" if all(wrong) else "cnn" if wrong[0] else "hybrid",
                        "cnn_ai_chance": f"{both[0]:.2f}",
                        "hybrid_ai_chance": f"{both[1]:.2f}",
                    }
                )
    write_rows(RESULTS_DIR / "mistakes.csv", mistakes)
    logger.info("[5.4] Saved %d mistakes in results/mistakes.csv", len(mistakes))

    plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]
    figure = picture(chances)
    figure.tight_layout()
    figure.savefig(DOCS_IMAGES_DIR / "mistakes.jpg", dpi=170, facecolor="white")
    logger.info("[5.4] Saved docs/images/mistakes.jpg")
    return 0


if __name__ == "__main__":
    sys.exit(main())
