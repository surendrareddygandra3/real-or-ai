"""Give every good image the same size and file type, and check each saved file.

Run from the project folder: python -m scripts.prepare_images
"""

import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image

from src.common.config import ORIGINAL_DIR, PREPARED_DIR, PREPARED_SIZE
from src.common.logger import get_logger, setup_logging
from src.data.photo import load_image, make_square
from src.data.prepare import find_file_problem, prepared_name, save_image
from src.data.sources import LABELS, read_good_sources

logger = get_logger("scripts.prepare_images")

WORKERS = 4


def prepare(file_name: str, folder: Path = PREPARED_DIR) -> str | None:
    """Prepare one image, open the saved file again and return its problem, if any."""
    path = folder / prepared_name(file_name)
    try:
        save_image(make_square(load_image(ORIGINAL_DIR / file_name)), path)
        return find_file_problem(path)
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        return str(error)


def main() -> int:
    """Prepare all images that the cleaning step kept."""
    setup_logging("prepare_images")
    names = [source.file_name for source in read_good_sources()]
    logger.info("[4.1] Preparing %d images", len(names))
    # Only folders made by an earlier run are removed. The originals are never changed
    for label in LABELS:
        shutil.rmtree(PREPARED_DIR / label, ignore_errors=True)
        (PREPARED_DIR / label).mkdir(parents=True)

    problems = 0
    with ProcessPoolExecutor(WORKERS) as pool:
        results = pool.map(prepare, names, chunksize=50)
        for done, (name, problem) in enumerate(zip(names, results, strict=True), start=1):
            if problem:
                problems += 1
                logger.error("[4.1] Problem with %s: %s", name, problem)
            if done % 2000 == 0 or done == len(names):
                logger.info("[4.1] %d of %d images", done, len(names))

    files = sum(1 for label in LABELS for _ in (PREPARED_DIR / label).iterdir())
    logger.info(
        "[4.1] Finished: %d files, all %d x %d JPG, %d problems",
        files,
        PREPARED_SIZE,
        PREPARED_SIZE,
        problems,
    )
    return int(problems > 0 or files != len(names))


if __name__ == "__main__":
    sys.exit(main())
