"""Download the public phone photos of the real-life set, listed in data/phone_photos.csv.

The links are the 1920-pixel versions, because the website asks programs not to take originals.
Run from the project folder: python -m scripts.get_phone_photos
"""

import csv
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from src.common.config import PHONE_PHOTOS_FILE, REAL_LIFE_DIR
from src.common.logger import get_logger, setup_logging
from src.data.real_life import read_fingerprint

logger = get_logger("scripts.get_phone_photos")

HEADERS = {"User-Agent": "photo-dataset-study/1.0"}
PAUSE = 5  # seconds between photos, because the website asks programs to go slowly
TRIES = 4
MAX_BYTES = 300_000_000


def download(link: str, path: Path) -> None:
    """Save one photo. When the website is busy, wait as long as it asks and try again."""
    for attempt in range(1, TRIES + 1):
        try:
            request = urllib.request.Request(link, headers=HEADERS)
            with urllib.request.urlopen(request, timeout=60) as answer:
                path.write_bytes(answer.read())
            return
        except urllib.error.HTTPError as error:
            if error.code != 429 or attempt == TRIES:
                raise
            wait = int(error.headers.get("Retry-After") or 10) + 1
            logger.info("[3.7] The website asks us to wait %d seconds", wait)
            time.sleep(wait)


def main() -> int:
    """Download every photo that is not here yet, and check that it opens."""
    setup_logging("get_phone_photos")
    with PHONE_PHOTOS_FILE.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    problems = 0
    total = 0
    for done, row in enumerate(rows, start=1):
        path = REAL_LIFE_DIR / row["file_name"]
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            if not path.exists():
                if total > MAX_BYTES:
                    logger.error("[3.7] Stopped: more than %d MB", MAX_BYTES // 1_000_000)
                    return 1
                download(row["file_link"], path)
                time.sleep(PAUSE)
            total += path.stat().st_size
            problem = read_fingerprint(path)[1]
        except OSError as error:
            problem = str(error)
        if problem:
            problems += 1
            logger.warning("[3.7] Problem with %s: %s", row["file_name"], problem)
        if done % 10 == 0 or done == len(rows):
            logger.info("[3.7] %d of %d photos, %d MB", done, len(rows), total // 1_000_000)
    logger.info("[3.7] Finished: %d photos, %d problems", len(rows) - problems, problems)
    return int(problems > 0)


if __name__ == "__main__":
    sys.exit(main())
