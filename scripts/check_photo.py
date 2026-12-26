"""Check photos with both trained models, and measure the time.

Example: python -m scripts.check_photo photo.jpg
"""

import argparse
import statistics
import sys
import time
from collections.abc import Callable
from pathlib import Path

from src.common.config import MODELS_DIR
from src.common.logger import get_logger, setup_logging
from src.models import MODEL_CLASSES
from src.models.checker import check, load_models, prepare_photo

logger = get_logger(__name__)

TITLES = {"cnn": "Model 1 (CNN)", "hybrid": "Model 2 (CNN + Transformer)"}
LABELS = {"ai": "AI-generated", "real": "Real"}


def read_options() -> argparse.Namespace:
    """Read the options typed after the program name."""
    parser = argparse.ArgumentParser(description="Check photos with both models")
    parser.add_argument("photos", type=Path, nargs="+")
    parser.add_argument("--models", type=Path, default=MODELS_DIR / "trial", help="models folder")
    parser.add_argument("--repeat", type=int, default=10, help="runs used to measure the time")
    options = parser.parse_args()
    if options.repeat < 1:
        parser.error("--repeat must be 1 or more")
    return options


def timed(action: Callable, repeat: int) -> tuple[object, float]:
    """Run an action several times. Return its result and the middle time in milliseconds."""
    times = []
    for _ in range(repeat):
        start = time.perf_counter()
        result = action()
        times.append((time.perf_counter() - start) * 1000)
    return result, statistics.median(times)


def main() -> int:
    """Check every photo. Return 1 if any photo could not be checked."""
    options = read_options()
    setup_logging("check_photo")
    models, load_time = timed(lambda: load_models(options.models, list(MODEL_CLASSES)), repeat=1)
    logger.info("Loaded %d models in %.0f ms", len(models), load_time)

    failed = 0
    for path in options.photos:
        try:
            photo, total = timed(lambda path=path: prepare_photo(path), options.repeat)
        except (OSError, ValueError) as error:
            logger.error("%s cannot be checked: %s", path.name, error)
            failed += 1
            continue
        logger.info("%s | prepared in %.0f ms", path.name, total)
        for name, model in models.items():
            check(model, photo)  # the first run is slower, so it is not measured
            answer, spent = timed(lambda m=model, p=photo: check(m, p), options.repeat)
            total += spent
            text = (TITLES[name], LABELS[answer.label], answer.confidence * 100, spent)
            logger.info("  %s: %s %.0f%% | %.0f ms", *text)
        logger.info("  Total: %.0f ms", total)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
