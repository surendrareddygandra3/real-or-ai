"""Check that the project is ready to use.

Run from the project folder: python -m scripts.check_setup
"""

import csv
import platform
import sys
import time
from collections.abc import Callable
from importlib.metadata import PackageNotFoundError, version

from src.common import config
from src.common.logger import get_logger, setup_logging

logger = get_logger("scripts.check_setup")


def check_python() -> None:
    """Python must be 3.11, the version the libraries were chosen for."""
    logger.info("Python %s", platform.python_version())
    if sys.version_info[:2] != (3, 11):
        raise RuntimeError("This project needs Python 3.11")


def check_libraries() -> None:
    """Every library in requirements.txt must be installed with the right version."""
    problems = []
    for line in (config.PROJECT_ROOT / "requirements.txt").read_text("utf-8").splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        name, wanted = line.split("==")
        try:
            found = version(name)
        except PackageNotFoundError:
            problems.append(f"{name} is missing")
            continue
        logger.info("%s %s", name, found)
        # torch may add its build to the version, such as 2.9.0+cpu
        if found.split("+")[0] != wanted:
            problems.append(f"{name} is {found}, but {wanted} is needed")
    if problems:
        raise RuntimeError("; ".join(problems) + ". Run: pip install -r requirements.txt")


def check_folders() -> None:
    """The main folders and sources.csv must exist."""
    folders = [config.ORIGINAL_DIR, config.PREPARED_DIR, config.MODELS_DIR, config.RESULTS_DIR]
    missing = [str(folder) for folder in folders if not folder.is_dir()]
    if missing:
        raise RuntimeError(f"Missing folders: {', '.join(missing)}")

    with config.SOURCES_FILE.open(encoding="utf-8", newline="") as file:
        columns = next(csv.reader(file), [])
    if columns != config.SOURCES_COLUMNS:
        raise RuntimeError(f"sources.csv has the wrong columns: {columns}")


def check_models() -> None:
    """Both models must give one score per image."""
    # Imported here so that a missing library is reported by check_libraries
    import torch

    from src.models import MODEL_CLASSES, create_model

    logger.info("GPU available: %s", torch.cuda.is_available())
    images = torch.rand(2, 3, config.IMAGE_SIZE, config.IMAGE_SIZE)
    for name in MODEL_CLASSES:
        # No download is needed, because this only tests that the model runs
        model = create_model(name, pretrained=False).eval()
        start = time.perf_counter()
        with torch.inference_mode():
            scores = model(images)
        if scores.shape != (2,):
            raise RuntimeError(f"Model '{name}' gave the wrong output shape: {scores.shape}")
        size = sum(p.numel() for p in model.parameters()) / 1e6
        seconds = time.perf_counter() - start
        logger.info("Model '%s': %.1f million values, 2 images in %.2f s", name, size, seconds)


def main() -> int:
    """Run every check, and return 0 only if all of them pass."""
    setup_logging("check_setup")
    checks: list[Callable[[], None]] = [
        check_python,
        check_libraries,
        check_folders,
        check_models,
    ]
    failed = 0
    for check in checks:
        try:
            check()
        except Exception:  # keep going, so that all problems are shown together
            logger.exception("Failed: %s", check.__name__)
            failed += 1

    if failed:
        logger.error("Setup NOT ready: %d of %d checks failed", failed, len(checks))
        return 1
    logger.info("Setup OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
