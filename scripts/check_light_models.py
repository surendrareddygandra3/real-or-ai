"""Check that the light models give the same answers as the trained models, and measure the time.

The trained models already have saved scores for these photos. A short check takes 40 photos:
python -m scripts.check_light_models --quick
"""

import argparse
import statistics
import sys
import time

import numpy as np

from scripts.report_final_tests import read_rows
from scripts.report_new_exam import read_temperatures
from src.common.config import LIGHT_MODELS_DIR, MODELS_DIR, NEW_EXAM_DIR, REAL_LIFE_DIR, RESULTS_DIR
from src.common.logger import get_logger, setup_logging
from src.evaluation.fingerprint import fingerprint
from src.light.checker import LightModel, load_light_models, prepare_pixels

logger = get_logger("scripts.check_light_models")

SETS = {
    "real-life": (REAL_LIFE_DIR, "real-life-scores-second-use.csv"),
    "new-exam": (NEW_EXAM_DIR, "new-exam-scores.csv"),
}
KINDS = ("cnn", "hybrid")
QUICK = 20  # photos of each set in the short check
LARGEST_GAP = 0.01  # a bigger difference in a score means that something is not the same


def check_origin(models: dict[str, LightModel]) -> None:
    """Stop if a light model was not made from the model that is in the app."""
    for kind, model in models.items():
        if model.details.get("made_from") != fingerprint(MODELS_DIR, [f"{kind}.pt"]):
            raise ValueError(f"{kind}.onnx is old. Run: python -m scripts.convert_models")


def compare(light: np.ndarray, saved: np.ndarray) -> tuple[int, float]:
    """Return how many answers are the same, and the largest difference in a score."""
    return int(((light > 0) == (saved > 0)).sum()), float(np.abs(light - saved).max())


def main() -> int:
    """Return 1 if an answer changed, or a score changed too much."""
    parser = argparse.ArgumentParser(description="Compare the light models with the saved scores")
    parser.add_argument("--sets", nargs="+", choices=list(SETS), default=list(SETS))
    parser.add_argument("--quick", action="store_true", help=f"only {QUICK} photos of each set")
    parser.add_argument("--threads", type=int, default=0, help="use less of the computer")
    options = parser.parse_args()
    setup_logging("check_light_models")
    models = load_light_models(LIGHT_MODELS_DIR, list(KINDS), options.threads)
    check_origin(models)
    temperatures = read_temperatures()

    all_same, times = True, {"prepare": [], **{kind: [] for kind in KINDS}}
    for name in options.sets:
        folder, file_name = SETS[name]
        rows = read_rows(RESULTS_DIR / file_name)
        if options.quick:
            rows = [rows[i] for i in np.linspace(0, len(rows) - 1, QUICK).astype(int)]
        scores = {kind: [] for kind in KINDS}
        for row in rows:
            start = time.perf_counter()
            pixels = prepare_pixels(folder / row["file_name"])
            times["prepare"].append(time.perf_counter() - start)
            for kind, model in models.items():
                start = time.perf_counter()
                scores[kind].append(float(model.scores(pixels[None])[0]))
                times[kind].append(time.perf_counter() - start)
        for kind in KINDS:
            temperature = temperatures[f"new-{kind}"]
            saved = np.array([float(row[f"new-{kind}"]) for row in rows]) / temperature
            same, gap = compare(np.array(scores[kind]), saved)
            text = (name, kind, same, len(rows), gap)
            logger.info("[6.1] %s, %s: same answer %d of %d, largest difference %.5f", *text)
            all_same &= same == len(rows) and gap <= LARGEST_GAP
    for part, seconds in times.items():
        logger.info("[6.1] Middle time, %s: %.0f ms", part, statistics.median(seconds) * 1000)
    logger.info("RESULT: %s", "the answers are the same" if all_same else "NOT THE SAME")
    return 0 if all_same else 1


if __name__ == "__main__":
    sys.exit(main())
