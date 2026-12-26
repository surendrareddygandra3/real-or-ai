"""Clean, resize and split every image listed in data/sources.csv.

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
    find_copies,
    fingerprint,
    load_image,
    make_square,
    save_image,
    split_groups,
)
from src.data.sources import Source, read_sources

logger = get_logger("scripts.prepare_images")

WORKERS = 4
COLUMNS = ["file_name", "label", "source_or_tool", "group", "split"]


def clean(source: Source) -> tuple[Image.Image, int] | None:
    """Return the square image and its fingerprint, or None when it cannot be used."""
    try:
        image = make_square(load_image(ORIGINAL_DIR / source.file_name))
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        logger.warning("[2.2] Left out %s: %s", source.file_name, error)
        return None
    return image, fingerprint(image)


def main() -> int:
    """Prepare all images and write data/prepared/images.csv."""
    setup_logging("prepare_images")
    sources = read_sources()
    logger.info("[2.2] 1 of 4: opening and resizing %d images", len(sources))

    # Only folders made by an earlier run are removed. The originals are never changed
    for split in SPLITS:
        shutil.rmtree(PREPARED_DIR / split, ignore_errors=True)

    good: list[tuple[Source, int]] = []
    waiting = PREPARED_DIR / "unsorted"
    shutil.rmtree(waiting, ignore_errors=True)
    with ThreadPoolExecutor(WORKERS) as pool:
        for done, (source, result) in enumerate(
            zip(sources, pool.map(clean, sources), strict=True), start=1
        ):
            if result:
                image, value = result
                save_image(image, waiting / source.file_name)
                good.append((source, value))
            if done % 100 == 0 or done == len(sources):
                logger.info("[2.2] %d of %d images", done, len(sources))

    logger.info("[2.2] 2 of 4: looking for copies")
    copies = find_copies([value for _, value in good])
    for copy, kept in copies.items():
        logger.warning(
            "[2.2] Left out %s: a copy of %s", good[copy][0].file_name, good[kept][0].file_name
        )
    unique = [source for position, (source, _) in enumerate(good) if position not in copies]

    logger.info("[2.2] 3 of 4: splitting into training, validation and test")
    split_of = split_groups(unique)
    rows = []
    for source in unique:
        split = split_of[source.group]
        file_name = f"{split}/{source.file_name}"
        target = PREPARED_DIR / file_name
        target.parent.mkdir(parents=True, exist_ok=True)
        (waiting / source.file_name).replace(target)
        rows.append([file_name, source.label, source.source_or_tool, source.group, split])
    shutil.rmtree(waiting, ignore_errors=True)

    logger.info("[2.2] 4 of 4: writing images.csv")
    with PREPARED_FILE.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(COLUMNS)
        writer.writerows(rows)

    counts = Counter((row[4], row[1]) for row in rows)
    for split in SPLITS:
        logger.info(
            "[2.2] %-10s | %d real | %d AI", split, counts[split, "real"], counts[split, "ai"]
        )
    logger.info(
        "[2.2] Finished: %d of %d images prepared, %d x %d pixels, %d left out",
        len(rows),
        len(sources),
        PREPARED_SIZE,
        PREPARED_SIZE,
        len(sources) - len(rows),
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
