"""Make the compressed copies, count the real-life images and show which files have a problem.

Run from the project folder: python -m scripts.check_real_life
"""

import sys

from src.common.config import REAL_LIFE_DIR
from src.common.logger import get_logger, setup_logging
from src.data.prepare import load_image
from src.data.real_life import (
    FOLDERS,
    SHARED,
    compress,
    list_files,
    make_folders,
    read_fingerprint,
)

logger = get_logger("scripts.check_real_life")


def main() -> int:
    """Check every image. The originals are never changed."""
    setup_logging("check_real_life")
    make_folders(REAL_LIFE_DIR)
    counts = dict.fromkeys(FOLDERS, 0)
    seen: dict[int, str] = {}
    problems = 0
    for path in list_files(REAL_LIFE_DIR):
        name = path.relative_to(REAL_LIFE_DIR).as_posix()
        if name.startswith(f"{SHARED}/"):
            continue
        value, problem = read_fingerprint(path)
        folder = next((f for f in FOLDERS if name.startswith(f"{f}/")), None)
        if folder is None:
            problem = "wrong folder"
        elif not problem and value in seen:
            problem = f"looks the same as {seen[value]}"
        if problem:
            problems += 1
            logger.warning("[3.7] Problem with %s: %s", name, problem)
            continue
        seen[value] = name
        counts[folder] += 1
        copy = (REAL_LIFE_DIR / SHARED / name).with_suffix(".jpg")
        if not copy.exists():
            copy.parent.mkdir(parents=True, exist_ok=True)
            copy.write_bytes(compress(load_image(path)))

    for folder, count in counts.items():
        logger.info("[3.7] %-22s | %d", folder, count)
    phone = sum(count for folder, count in counts.items() if folder.startswith("phone/"))
    copies = len(list_files(REAL_LIFE_DIR / SHARED))
    logger.info(
        "[3.7] Finished: %d phone photos, %d AI images, %d compressed copies, %d problems",
        phone,
        sum(counts.values()) - phone,
        copies,
        problems,
    )
    return int(problems > 0)


if __name__ == "__main__":
    sys.exit(main())
