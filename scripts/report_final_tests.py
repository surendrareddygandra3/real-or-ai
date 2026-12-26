"""Turn the scores of the final tests into tables, counted as written in results/rules.md.

Run from the project folder: python -m scripts.report_final_tests
"""

import argparse
import csv
import sys
from pathlib import Path

import numpy as np

from src.common.config import PREPARED_FILE, RESULTS_DIR
from src.common.logger import get_logger, setup_logging
from src.evaluation.scores import f1_and_repeats, middle_range

logger = get_logger("scripts.report_final_tests")

# Name of the test, file with its scores, and which copies: 0 = as it is, 1 = damaged
TESTS = {
    "clean": ("test", "0"),
    "damaged": ("test", "1"),
    "hidden tool": ("hidden", "0"),
    "real-life": ("real-life", "0"),
    "real-life compressed": ("real-life", "1"),
}
MOST_LOST = 5.0  # points that a model may lose on damaged images
HIDDEN_TARGET = 80.0
SURE = 0.70  # below this the app says "Not sure"


def read_rows(path: Path) -> list[dict[str, str]]:
    """Return the rows of a CSV file."""
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def write_rows(path: Path, rows: list[dict]) -> None:
    """Save rows as a CSV file."""
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def scene_and_source(name: str, images: dict[str, dict[str, str]]) -> tuple[str, str]:
    """Return the scene of an image, and its collection or tool."""
    if name in images:
        return images[name]["group"], images[name]["source_or_tool"]
    # Real-life files: phone/<type>/<photo> or ai/<tool>/<prompt>, and copies in shared/
    kind, folder, file = name.removeprefix("shared/").split("/")
    # Both AI tools got the same prompts, so images of one prompt belong together
    return f"{kind} {Path(file).stem}", folder


def app_answer(best: np.ndarray, other: np.ndarray) -> np.ndarray:
    """Return 1 = AI, 0 = real, -1 = not sure, from the corrected AI chances of both models."""
    sure = np.maximum(best, 1 - best) >= SURE
    return np.where(((best > 0.5) == (other > 0.5)) & sure, best > 0.5, -1)


def percent(part: np.ndarray) -> float:
    """Return how many of 100 are true."""
    return float(np.mean(part) * 100)


def main() -> int:
    """Make the tables with the scores, the tools and the answers of the app."""
    parser = argparse.ArgumentParser(description="Make the tables of the final tests")
    parser.add_argument("--scores", type=Path, default=RESULTS_DIR, help="folder of the scores")
    parser.add_argument("--output", type=Path, default=RESULTS_DIR)
    options = parser.parse_args()
    setup_logging("report_final_tests")
    images = {row["file_name"]: row for row in read_rows(PREPARED_FILE)}
    in_app = {
        row["model"].split("-")[0]: (row["model"], float(row["temperature"]))
        for row in read_rows(RESULTS_DIR / "confidence.csv")
        if row["in_app"] == "True"
    }
    best = next(
        row["model"]
        for row in read_rows(RESULTS_DIR / "chosen-model.csv")
        if row["best_in_our_tests"] == "True"
    )
    other = next(kind for kind in in_app if kind != best)

    table, sources, answers, clean = [], [], [], {}
    for test, (file_name, copies) in TESTS.items():
        rows = read_rows(options.scores / f"{file_name}-scores.csv")
        rows = [row for row in rows if row["damaged"] == copies]
        is_ai = np.array([row["label"] == "1" for row in rows])
        scenes, origins = zip(
            *(scene_and_source(row["file_name"], images) for row in rows), strict=True
        )
        origins = np.array(origins)
        chances = {}
        for kind, (name, temperature) in in_app.items():
            columns = [column for column in rows[0] if column.startswith(f"{kind}-")]
            says_ai = {c: np.array([float(row[c]) > 0 for row in rows]) for c in columns}
            f1, repeats = f1_and_repeats(says_ai[name], is_ai, list(scenes))
            low, high = middle_range(repeats)
            average = np.mean([f1_and_repeats(s, is_ai, list(scenes))[0] for s in says_ai.values()])
            clean.setdefault(kind, f1)
            target, reached = "", ""
            if test == "damaged":
                target, reached = f"lose {MOST_LOST:.0f} or less", clean[kind] - f1 <= MOST_LOST
            if test == "hidden tool":
                target, reached = f"{HIDDEN_TARGET:.0f} or more", f1 >= HIDDEN_TARGET
            table.append(
                {
                    "test": test,
                    "model": kind,
                    "images": len(rows),
                    "f1": f"{f1:.1f}",
                    "range_low": f"{low:.1f}",
                    "range_high": f"{high:.1f}",
                    "average_of_3_trainings": f"{average:.1f}",
                    "ai_found": f"{percent(says_ai[name][is_ai]):.1f}",
                    "real_wrongly_called_ai": f"{percent(says_ai[name][~is_ai]):.1f}",
                    "target": target,
                    "reached": reached,
                }
            )
            logger.info("[5.3] %s", " | ".join(f"{k} {v}" for k, v in table[-1].items()))
            for origin in sorted(set(origins)):
                here = origins == origin
                right = percent(says_ai[name][here] == is_ai[here])
                sources.append(
                    {
                        "test": test,
                        "model": kind,
                        "source": origin,
                        "label": "ai" if is_ai[here][0] else "real",
                        "images": int(here.sum()),
                        "right": f"{right:.1f}",
                    }
                )
            raw = np.array([float(row[name]) for row in rows])
            chances[kind] = 1 / (1 + np.exp(-raw / temperature))
        answer = app_answer(chances[best], chances[other])
        given = answer >= 0
        answers.append(
            {
                "test": test,
                "images": len(rows),
                "answered": f"{percent(given):.1f}",
                "right_when_answered": f"{percent(answer[given] == is_ai[given]):.1f}",
                "real_wrongly_called_ai": f"{percent(answer[~is_ai] == 1):.1f}",
                "ai_wrongly_called_real": f"{percent(answer[is_ai] == 0):.1f}",
            }
        )
        logger.info("[5.3] App: %s", " | ".join(f"{k} {v}" for k, v in answers[-1].items()))

    options.output.mkdir(parents=True, exist_ok=True)
    write_rows(options.output / "final-scores.csv", table)
    write_rows(options.output / "final-sources.csv", sources)
    write_rows(options.output / "final-app-answers.csv", answers)
    return 0


if __name__ == "__main__":
    sys.exit(main())
