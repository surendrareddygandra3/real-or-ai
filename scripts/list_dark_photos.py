"""Add links of dark and plain phone photos for training to data/phone_list.csv.

The normal list has too few of them. This script searches for words such as "night" and "wall".
Photographers of the new exam are left out. Nothing is downloaded here.
Run from the project folder: python -m scripts.list_dark_photos
"""

import argparse
import csv
import random
import sys
from collections import Counter

from scripts.list_phone_photos import COLUMNS, MOST_FROM_ONE, SMALLEST_GROUP, choose_part
from src.common.config import PHONE_LIST_FILE, PHONE_PHOTOS_FILE, SEED
from src.common.logger import get_logger, setup_logging
from src.data.commons import list_phones, search_photos

logger = get_logger("scripts.list_dark_photos")

WORDS = {
    "dark": "(night OR evening OR dark OR nacht OR noche OR nuit OR fireworks)",
    "plain": "(wall OR floor OR sky OR texture OR ceiling OR fabric OR sand)",
}
TOGETHER = 6  # phones in one search. More would make the question too long


def main() -> int:
    """Search phone by phone until there are enough links of both kinds."""
    parser = argparse.ArgumentParser(description="List links of dark and plain phone photos")
    parser.add_argument("--dark", type=int, default=700)
    parser.add_argument("--plain", type=int, default=300)
    wanted = vars(parser.parse_args())
    setup_logging("list_dark_photos")

    with PHONE_LIST_FILE.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    with PHONE_PHOTOS_FILE.open(encoding="utf-8", newline="") as file:
        first_exam = list(csv.DictReader(file))
    pages = {row["page"] for row in [*rows, *first_exam]}
    known = {row["photographer"] for row in first_exam}
    known |= {row["photographer"] for row in rows if row["part"] == "exam"}
    per_account = Counter((row["group"].startswith("search"), row["account"]) for row in rows)
    counts = Counter(row["group"].removeprefix("search ") for row in rows)

    phones = sorted(list_phones(SMALLEST_GROUP))
    random.Random(SEED).shuffle(phones)
    logger.info("[5B.3] Searching the photos of %d phones", len(phones))
    with PHONE_LIST_FILE.open("a", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, COLUMNS, lineterminator="\n")
        for start in range(0, len(phones), TOGETHER):
            for kind, words in WORDS.items():
                if counts[kind] >= wanted[kind]:
                    continue
                for photo in search_photos(words, phones[start : start + TOGETHER], 0):
                    account = (True, photo["account"])
                    if (
                        photo["page"] in pages
                        or photo["photographer"] in known
                        or choose_part(photo["account"]) == "exam"
                        or per_account[account] >= MOST_FROM_ONE["training"]
                    ):
                        continue
                    pages.add(photo["page"])
                    per_account[account] += 1
                    counts[kind] += 1
                    writer.writerow({"part": "training", **photo, "group": f"search {kind}"})
            file.flush()
            if start % (TOGETHER * 5) == 0:
                logger.info(
                    "[5B.3] %d phones: %d dark, %d plain",
                    start + TOGETHER,
                    counts["dark"],
                    counts["plain"],
                )
    logger.info("[5B.3] Finished: %d dark, %d plain", counts["dark"], counts["plain"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
