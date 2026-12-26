"""Resize and split every image that the cleaning step kept.

Run from the project folder: python -m scripts.prepare_images
"""

import csv
import shutil
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

from src.common.config import ORIGINAL_DIR, PREPARED_DIR, PREPARED_FILE, PREPARED_SIZE
from src.common.logger import get_logger, setup_logging
from src.data.prepare import (
    SPLITS,
    load_image,
    make_square,
    save_image,
    split_groups,
)
from src.data.sources import Source, read_good_sources

logger = get_logger("scripts.prepare_images")

WORKERS = 4
COLUMNS = ["file_name", "label", "source_or_tool", "group", "split"]


def clean(source: Source) -> Image.Image | None:
    """Return the square image, or None when it cannot be used."""
    try:
        return make_square(load_image(ORIGINAL_DIR / source.file_name))
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        logger.warning("[3.4] Left out %s: %s", source.file_name, error)
        return None


def main() -> int:
    """Prepare all images and write data/prepared/images.csv."""
    setup_logging("prepare_images")
    sources = read_good_sources()
    logger.info("[3.4] 1 of 3: opening and resizing %d images", len(sources))

    # Only folders made by an earlier run are removed. The originals are never changed
    for split in SPLITS:
        shutil.rmtree(PREPARED_DIR / split, ignore_errors=True)

    good: list[Source] = []
    waiting = PREPARED_DIR / "unsorted"
    shutil.rmtree(waiting, ignore_errors=True)
    with ThreadPoolExecutor(WORKERS) as pool:
        for done, (source, result) in enumerate(
            zip(sources, pool.map(clean, sources), strict=True), start=1
        ):
            if result:
                save_image(result, waiting / source.file_name)
                good.append(source)
            if done % 100 == 0 or done == len(sources):
                logger.info("[3.4] %d of %d images", done, len(sources))

    logger.info("[3.4] 2 of 3: splitting into training, validation and test")
    split_of = split_groups(good)
    rows = []
    for source in good:
        split = split_of[source.group]
        file_name = f"{split}/{source.file_name}"
        target = PREPARED_DIR / file_name
        target.parent.mkdir(parents=True, exist_ok=True)
        (waiting / source.file_name).replace(target)
        rows.append([file_name, source.label, source.source_or_tool, source.group, split])
    shutil.rmtree(waiting, ignore_errors=True)

    logger.info("[3.4] 3 of 3: writing images.csv")
    with PREPARED_FILE.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(COLUMNS)
        writer.writerows(rows)

    counts = Counter((row[4], row[1]) for row in rows)
    for split in SPLITS:
        logger.info(
            "[3.4] %-10s | %d real | %d AI", split, counts[split, "real"], counts[split, "ai"]
        )
    logger.info(
        "[3.4] Finished: %d of %d images prepared, %d x %d pixels, %d left out",
        len(rows),
        len(sources),
        PREPARED_SIZE,
        PREPARED_SIZE,
        len(sources) - len(rows),
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
