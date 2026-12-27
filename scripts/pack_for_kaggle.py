"""Put the prepared images in one zip file, ready to upload to Kaggle.

Run from the project folder: python -m scripts.pack_for_kaggle
For the new training images of the second round, add --new
"""

import argparse
import csv
import sys
from zipfile import ZIP_STORED, ZipFile

from src.common.config import NEW_TRAINING_DIR, PREPARED_DIR, PREPARED_FILE, UPLOAD_DIR
from src.common.logger import get_logger, setup_logging

logger = get_logger("scripts.pack_for_kaggle")


def main() -> int:
    """Pack only the images that images.csv lists."""
    parser = argparse.ArgumentParser(description="Pack the prepared images for Kaggle")
    parser.add_argument("--new", action="store_true", help="pack the images of the second round")
    new = parser.parse_args().new
    setup_logging("pack_for_kaggle")
    folder = NEW_TRAINING_DIR / "prepared" if new else PREPARED_DIR
    with (folder / PREPARED_FILE.name).open(encoding="utf-8", newline="") as file:
        names = [row["file_name"] for row in csv.DictReader(file)]

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    target = UPLOAD_DIR / ("new-training-images.zip" if new else "dataset-images.zip")
    unfinished = target.with_suffix(".part")
    # JPG files are already compressed, so they are only stored
    with ZipFile(unfinished, "w", ZIP_STORED) as package:
        for name in [PREPARED_FILE.name, *names]:
            package.write(folder / name, name)
    unfinished.replace(target)

    size = target.stat().st_size / 1e6
    logger.info("Packed %d images in %s, %.1f MB", len(names), target, size)
    return 0


if __name__ == "__main__":
    sys.exit(main())
