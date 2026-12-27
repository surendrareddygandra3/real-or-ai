"""Turn the scores of the new exam into tables and check the rules of results/rules-round-2.md.

Run from the project folder: python -m scripts.report_new_exam
For the first exam, that the new models took as a second use, add --second-use
"""

import argparse
import sys
from pathlib import Path

import numpy as np

from scripts.report_final_tests import app_answer, percent, read_rows, write_rows
from src.common.config import NEW_EXAM_FILE, RESULTS_DIR
from src.common.logger import get_logger, setup_logging
from src.evaluation.scores import f1_and_repeats, middle_range

logger = get_logger("scripts.report_new_exam")

COPIES = {"0": "as they are", "1": "compressed"}
BEST, OTHER = "cnn", "hybrid"  # chosen with validation images, for the old and the new models
TARGET = 80.0


def scene_and_source(name: str, photographers: dict[str, str]) -> tuple[str, str]:
    """Return what belongs together, and the collection or tool of an image."""
    kind, folder, file = name.removeprefix("shared/").split("/")
    if kind == "ai":
        # Tools of the first exam got the same prompts, so images of one prompt belong together
        return f"ai {Path(file).stem}", folder
    original = f"{kind}/{folder}/{file}"
    return f"phone {photographers.get(original, Path(file).stem)}", "phone photos"


def read_temperatures() -> dict[str, float]:
    """Return the number that corrects the confidence of each app model."""
    temperatures = {}
    for age, table in (("old", "confidence.csv"), ("new", "confidence-round-2.csv")):
        for row in read_rows(RESULTS_DIR / table):
            if row["in_app"] == "True":
                kind = row["model"].split("-")[0]
                temperatures[f"{age}-{kind}"] = float(row["temperature"])
    return temperatures


def main() -> int:
    """Make the tables, and say if the new models may go into the app."""
    parser = argparse.ArgumentParser(description="Make the tables of the new exam")
    parser.add_argument("--scores", type=Path, default=RESULTS_DIR, help="folder of the scores")
    parser.add_argument("--output", type=Path, default=RESULTS_DIR)
    parser.add_argument("--second-use", action="store_true", help="report the first exam instead")
    options = parser.parse_args()
    setup_logging("report_new_exam")
    exam, ending = ("real-life", "-second-use") if options.second_use else ("new-exam", "")
    all_rows = read_rows(options.scores / f"{exam}-scores{ending}.csv")
    photographers = {row["file_name"]: row["account"] for row in read_rows(NEW_EXAM_FILE)}
    temperatures = read_temperatures()

    table, answers = [], []
    for copies, text in COPIES.items():
        rows = [row for row in all_rows if row["damaged"] == copies]
        is_ai = np.array([row["label"] == "1" for row in rows])
        scenes, sources = zip(
            *(scene_and_source(row["file_name"], photographers) for row in rows), strict=True
        )
        sources = np.array(sources)
        raw = {model: np.array([float(row[model]) for row in rows]) for model in temperatures}
        found = {m: f1_and_repeats(values > 0, is_ai, list(scenes)) for m, values in raw.items()}
        for model, (f1, repeats) in found.items():
            low, high = middle_range(repeats)
            right = (raw[model] > 0) == is_ai
            line = {
                "images": text,
                "model": model,
                "f1": f"{f1:.1f}",
                "range_low": f"{low:.1f}",
                "range_high": f"{high:.1f}",
                "ai_found": f"{percent(right[is_ai]):.1f}",
                "real_wrongly_called_ai": f"{percent(~right[~is_ai]):.1f}",
            }
            for source in sorted(set(sources)):
                line[f"right {source}"] = f"{percent(right[sources == source]):.1f}"
            table.append(line)
            logger.info("[5B.6] %s", " | ".join(f"{k} {v}" for k, v in line.items()))

        for kind in (BEST, OTHER):
            (new, new_repeats), (old, old_repeats) = found[f"new-{kind}"], found[f"old-{kind}"]
            low, high = middle_range(new_repeats - old_repeats)
            gain = new - old
            logger.info("[5B.6] %s %s gain %+.1f, %+.1f to %+.1f", text, kind, gain, low, high)
            if kind == BEST and text == COPIES["0"] and not options.second_use:
                logger.info("[5B.6] Target of %.0f reached: %s", TARGET, new >= TARGET)
                logger.info("[5B.6] The new model is better: %s", gain > 0 and low > 0)

        for age in ("old", "new"):
            chances = {
                kind: 1 / (1 + np.exp(-raw[f"{age}-{kind}"] / temperatures[f"{age}-{kind}"]))
                for kind in (BEST, OTHER)
            }
            answer = app_answer(chances[BEST], chances[OTHER])
            given = answer >= 0
            line = {
                "images": text,
                "app": age,
                "answered": f"{percent(given):.1f}",
                "right_when_answered": f"{percent(answer[given] == is_ai[given]):.1f}",
                "real_wrongly_called_ai": f"{percent(answer[~is_ai] == 1):.1f}",
                "ai_wrongly_called_real": f"{percent(answer[is_ai] == 0):.1f}",
            }
            answers.append(line)
            logger.info("[5B.6] App: %s", " | ".join(f"{k} {v}" for k, v in line.items()))

    options.output.mkdir(parents=True, exist_ok=True)
    write_rows(options.output / f"{exam}-results{ending}.csv", table)
    write_rows(options.output / f"{exam}-app-answers{ending}.csv", answers)
    return 0


if __name__ == "__main__":
    sys.exit(main())
