"""List links of free phone photos for the second round in data/phone_list.csv.

It takes photos of many phones and photographers by chance. Photographers of the new exam are
kept apart from the ones for training. Nothing is downloaded here. When it is stopped, run it
again and it continues: python -m scripts.list_phone_photos
"""

import argparse
import csv
import hashlib
import random
import sys
from collections import Counter

from src.common.config import PHONE_LIST_FILE, PHONE_PHOTOS_FILE, SEED
from src.common.logger import get_logger, setup_logging
from src.data.commons import list_phones, read_group

logger = get_logger("scripts.list_phone_photos")

COLUMNS = [
    "part",
    "page",
    "file_link",
    "photographer",
    "account",
    "licence",
    "phone",
    "year",
    "group",
]
SMALLEST_GROUP = 20  # photos
MOST_FROM_ONE = {"exam": 6, "training": 15}  # photos from one photographer
EXAM_SHARE = 0.2  # of the photographers


def choose_part(account: str) -> str:
    """Return the part of a photographer. It is always the same for the same name."""
    number = int(hashlib.sha256(f"{SEED} {account}".encode()).hexdigest(), 16)
    return "exam" if number % 1000 < 1000 * EXAM_SHARE else "training"


def main() -> int:
    """Read photo groups in random order until there are enough links."""
    parser = argparse.ArgumentParser(description="List links of free phone photos")
    parser.add_argument("--exam", type=int, default=600, help="links for the exam")
    parser.add_argument("--training", type=int, default=3500, help="links for training")
    wanted = vars(parser.parse_args())
    setup_logging("list_phone_photos")

    rows = []
    if PHONE_LIST_FILE.exists():
        with PHONE_LIST_FILE.open(encoding="utf-8", newline="") as file:
            rows = list(csv.DictReader(file))
    with PHONE_PHOTOS_FILE.open(encoding="utf-8", newline="") as file:
        first_exam = list(csv.DictReader(file))
    pages = {row["page"] for row in [*rows, *first_exam]}
    known = {row["photographer"] for row in first_exam}  # they stay out of the second round
    done = {row["group"] for row in rows}
    counts = Counter(row["part"] for row in rows)
    per_account = Counter(row["account"] for row in rows)

    chooser = random.Random(SEED)
    groups = sorted(list_phones(SMALLEST_GROUP))
    logger.info("[5B.2] Found %d phones with %d or more photos", len(groups), SMALLEST_GROUP)
    rounds = []
    for number in range(4):  # visit every phone up to 4 times, each time at another moment
        chooser.shuffle(groups)
        rounds += [(name, f"{name} #{number}", chooser.randint(2020, 2026)) for name in groups]
    with PHONE_LIST_FILE.open("a", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, COLUMNS, lineterminator="\n")
        if not rows:
            writer.writeheader()
        for step, (name, group, year) in enumerate(rounds, start=1):
            if all(counts[part] >= number for part, number in wanted.items()):
                break
            if group in done:
                continue
            photos = read_group(name, f"{year}-{chooser.randint(1, 12):02}-01T00:00:00Z")
            chooser.shuffle(photos)
            for photo in photos:
                part = choose_part(photo["account"])
                if (
                    photo["page"] in pages
                    or photo["photographer"] in known
                    or per_account[photo["account"]] >= MOST_FROM_ONE[part]
                    or counts[part] >= wanted[part]
                ):
                    continue
                pages.add(photo["page"])
                per_account[photo["account"]] += 1
                counts[part] += 1
                writer.writerow({"part": part, **photo, "group": group})
            file.flush()
            if step % 10 == 0:
                logger.info("[5B.2] %d phones read: %s", step, dict(counts))
    logger.info("[5B.2] Finished: %s links, %d photographers", dict(counts), len(per_account))
    return 0


if __name__ == "__main__":
    sys.exit(main())
