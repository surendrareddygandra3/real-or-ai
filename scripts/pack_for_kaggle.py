"""Put the prepared images in one zip file, ready to upload to Kaggle.

Run from the project folder: python -m scripts.pack_for_kaggle
"""

import csv
import sys
from zipfile import ZIP_STORED, ZipFile

from src.common.config import PREPARED_DIR, PREPARED_FILE, UPLOAD_DIR
from src.common.logger import get_logger, setup_logging

logger = get_logger("scripts.pack_for_kaggle")


def main() -> int:
    """Pack only the images that images.csv lists."""
    setup_logging("pack_for_kaggle")
    with PREPARED_FILE.open(encoding="utf-8", newline="") as file:
        names = [row["file_name"] for row in csv.DictReader(file)]

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    target = UPLOAD_DIR / "dataset-images.zip"
    unfinished = target.with_suffix(".part")
    # JPG files are already compressed, so they are only stored
    with ZipFile(unfinished, "w", ZIP_STORED) as package:
        for name in [PREPARED_FILE.name, *names]:
            package.write(PREPARED_DIR / name, name)
    unfinished.replace(target)

    size = target.stat().st_size / 1e6
    logger.info("[4.1] Packed %d images in %s, %.1f MB", len(names), target, size)
    return 0


if __name__ == "__main__":
    sys.exit(main())
