"""Show how many real-life images are ready, and which files have a problem.

Run from the project folder: python -m scripts.check_real_life
"""

import sys

from src.common.config import REAL_LIFE_DIR
from src.common.logger import get_logger, setup_logging
from src.data.real_life import FOLDERS, list_files, make_folders, match_copies, read_fingerprint

logger = get_logger("scripts.check_real_life")

TARGET = 100  # phone photos, and also AI images


def main() -> int:
    """Count and check all images. No file is changed."""
    setup_logging("check_real_life")
    make_folders(REAL_LIFE_DIR)
    good: dict[str, int] = {}
    counts = dict.fromkeys(FOLDERS, 0)
    for path in list_files(REAL_LIFE_DIR):
        name = path.relative_to(REAL_LIFE_DIR).as_posix()
        value, problem = read_fingerprint(path)
        folder = next((f for f in FOLDERS if name.startswith(f"{f}/")), None)
        if folder is None:
            problem = "wrong folder"
        if problem:
            logger.warning("[3.7] Problem with %s: %s", name, problem)
            continue
        good[name] = value
        counts[folder] += 1

    for folder, count in counts.items():
        logger.info("[3.7] %-22s | %d", folder, count)
    originals = [name for name in good if not name.startswith("whatsapp/")]
    copies = [name for name in good if name.startswith("whatsapp/")]
    matches = match_copies([good[n] for n in originals], [good[n] for n in copies])
    for copy, match in zip(copies, matches, strict=True):
        if match is None:
            logger.warning("[3.7] No original found for %s", copy)

    phone = sum(name.startswith("phone/") for name in originals)
    matched = len({match for match in matches if match is not None})
    logger.info(
        "[3.7] Finished: %d of %d phone photos, %d of %d AI images, %d of %d WhatsApp copies",
        phone,
        TARGET,
        len(originals) - phone,
        TARGET,
        matched,
        len(originals),
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
