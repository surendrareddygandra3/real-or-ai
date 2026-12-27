"""Download the phone photos for training that are listed in data/phone_list.csv.

When it is stopped, run it again and it continues.
Run from the project folder: python -m scripts.get_training_photos
"""

import csv
import sys

from src.common.config import NEW_TRAINING_DIR, PHONE_LIST_FILE
from src.common.logger import get_logger, setup_logging
from src.data.phone_files import download_all, photo_name

logger = get_logger("scripts.get_training_photos")

SPARE_DIR = NEW_TRAINING_DIR / "spare"
MOST_BYTES = 3.2e9  # so that all downloads of the second round stay below 7 GB


def main() -> int:
    """Download the photos. Searched dark and plain photos come first, because they are rare."""
    setup_logging("get_training_photos")
    with PHONE_LIST_FILE.open(encoding="utf-8", newline="") as file:
        rows = [row for row in csv.DictReader(file) if row["part"] == "training"]
    for row in rows:
        row["file_name"] = photo_name(row["page"])
    # The names are random, so any first part of the list is a fair mix of phones
    rows.sort(key=lambda row: (not row["group"].startswith("search"), row["file_name"]))
    download_all(rows, SPARE_DIR, "5B.3", MOST_BYTES)
    return 0


if __name__ == "__main__":
    sys.exit(main())
