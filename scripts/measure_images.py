"""Measure every image in data/sources.csv and save the numbers in data/measurements.csv.

Run from the project folder: python -m scripts.measure_images
"""

import csv
import sys
from concurrent.futures import ProcessPoolExecutor

import cv2
from PIL import Image

from src.common.config import MEASUREMENTS_FILE, ORIGINAL_DIR, SMALL_SIZE
from src.common.logger import get_logger, setup_logging
from src.data.photo import load_image, make_square
from src.data.prepare import fingerprint
from src.data.quality import measure
from src.data.sources import read_sources

logger = get_logger("scripts.measure_images")

WORKERS = 4


def measure_file(file_name: str) -> dict:
    """Open one image and measure its prepared form. A damaged image gets only a problem."""
    try:
        image = make_square(load_image(ORIGINAL_DIR / file_name), SMALL_SIZE)
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        return {"file_name": file_name, "problem": str(error)}
    return {"file_name": file_name, "fingerprint": f"{fingerprint(image):016x}", **measure(image)}


def main() -> int:
    """Measure all images with 4 processes."""
    setup_logging("measure_images")
    cv2.setNumThreads(1)  # the processes already use the whole computer
    names = [source.file_name for source in read_sources()]
    logger.info("[3.3] Measuring %d images", len(names))
    rows = []
    with ProcessPoolExecutor(WORKERS) as pool:
        for row in pool.map(measure_file, names, chunksize=50):
            rows.append(row)
            if len(rows) % 2000 == 0 or len(rows) == len(names):
                logger.info("[3.3] %d of %d images", len(rows), len(names))

    columns = ["file_name", "fingerprint", *measure(Image.new("RGB", (8, 8))), "problem"]
    with MEASUREMENTS_FILE.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, columns, restval="", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    logger.info("[3.3] Finished. %d could not be opened", sum("problem" in r for r in rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
