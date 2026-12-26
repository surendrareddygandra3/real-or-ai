"""Download phone photos for the new exam and choose 200 of them by chance, evenly over the types.

The photographers of these photos are not in the training images. Our models are not used.
Run from the project folder: python -m scripts.get_exam_photos
"""

import argparse
import csv
import hashlib
import json
import random
import shutil
import sys
import time

import numpy as np
import open_clip
import torch

from scripts.get_phone_photos import PAUSE, download
from src.common.config import NEW_EXAM_DIR, NEW_EXAM_FILE, PHONE_LIST_FILE, SEED, SMALL_SIZE
from src.common.logger import get_logger, setup_logging
from src.data.drawings import MODEL
from src.data.photo_types import NOT_PHOTOS, SENTENCES, choose_evenly, find_type
from src.data.prepare import fingerprint, load_image, make_square
from src.data.quality import measure

logger = get_logger("scripts.get_exam_photos")

WANTED = 200
MOST_FROM_ONE = 2  # photos from one photographer
ALIKE = 6  # different points of two fingerprints, or less: the same picture
SPARE_DIR = NEW_EXAM_DIR / "spare"
TYPES_FILE = NEW_EXAM_DIR / "types.json"
COLUMNS = ["file_name", "page", "file_link", "photographer", "account", "licence", "phone", "year"]
# Left out after looking at the photos, each with a reason
LEFT_OUT = {
    "0aafb01bab.jpg": "photo of an old printed picture",
    "4ced82bdc8.jpg": "photo of an old printed picture",
}


@torch.inference_mode()
def sort_photos(photos: list[dict[str, str]]) -> list[dict[str, str]]:
    """Add the type to every usable photo. Broken photos, copies and scans are left out."""
    model, _, transform = open_clip.create_model_and_transforms(MODEL)
    model.eval()
    lines = [line for lines in SENTENCES.values() for line in lines] + NOT_PHOTOS
    sentences = model.encode_text(open_clip.get_tokenizer(MODEL)(lines), normalize=True)
    good = []
    seen: list[int] = []
    for photo in photos:
        try:
            image = load_image(SPARE_DIR / photo["file_name"])
            square = make_square(image, SMALL_SIZE)
        except (OSError, ValueError) as error:
            logger.warning("[5B.2] Left out %s: %s", photo["file_name"], error)
            continue
        code = fingerprint(square)
        match = model.encode_image(transform(image)[None], normalize=True) @ sentences.T
        kind = find_type(np.asarray(match[0]), measure(square))
        if kind and all((code ^ other).bit_count() > ALIKE for other in seen):
            seen.append(code)
            good.append(photo | {"type": kind})
    return good


def main() -> int:
    """Download the photos that are not here yet, sort them, and copy the chosen ones."""
    parser = argparse.ArgumentParser(description="Get the phone photos of the new exam")
    parser.add_argument("--only-download", action="store_true")
    options = parser.parse_args()
    setup_logging("get_exam_photos")
    with PHONE_LIST_FILE.open(encoding="utf-8", newline="") as file:
        rows = [row for row in csv.DictReader(file) if row["part"] == "exam"]
    # A name from the link, so that it stays the same when the list grows
    for row in rows:
        row["file_name"] = f"{hashlib.sha256(row['page'].encode()).hexdigest()[:10]}.jpg"

    SPARE_DIR.mkdir(parents=True, exist_ok=True)
    for done, row in enumerate(rows, start=1):
        path = SPARE_DIR / row["file_name"]
        if not path.exists():
            try:
                download(row["file_link"], path)
            except OSError as error:  # it is left out later, because the file is missing
                logger.warning("[5B.2] Could not get %s: %s", row["file_name"], error)
            time.sleep(PAUSE)
        if done % 20 == 0:
            logger.info("[5B.2] %d of %d photos are here", done, len(rows))
    if options.only_download:
        return 0

    # Sorting takes some minutes, so the types are kept for the next run
    if not TYPES_FILE.exists():
        types = {row["file_name"]: row["type"] for row in sort_photos(rows)}
        TYPES_FILE.write_text(json.dumps(types, indent=1), encoding="utf-8")
    types = json.loads(TYPES_FILE.read_text(encoding="utf-8"))
    good = [row | {"type": types[row["file_name"]]} for row in rows if row["file_name"] in types]
    shutil.rmtree(NEW_EXAM_DIR / "phone", ignore_errors=True)  # copies of an older choice
    chosen = choose_evenly(good, WANTED, MOST_FROM_ONE, random.Random(SEED), LEFT_OUT)
    logger.info("[5B.2] %d of %d photos can be used, %d chosen", len(good), len(rows), len(chosen))
    listed = []
    for row in chosen:
        name = f"phone/{row['type']}/{row['file_name']}"
        target = NEW_EXAM_DIR / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((SPARE_DIR / row["file_name"]).read_bytes())
        listed.append({column: row.get(column, "") for column in COLUMNS} | {"file_name": name})
    with NEW_EXAM_FILE.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(sorted(listed, key=lambda row: row["file_name"]))
    return 0 if len(chosen) == WANTED else 1


if __name__ == "__main__":
    sys.exit(main())
