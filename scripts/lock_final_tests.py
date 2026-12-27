"""Write down the fingerprints of the models and test images, or check that they are the same.

The first run makes results/fingerprints.csv. Every later run compares the files with it.
Run from the project folder: python -m scripts.lock_final_tests
"""

import csv
import sys

from src.common.config import (
    MODELS_DIR,
    OLD_MODELS_DIR,
    PREPARED_DIR,
    PREPARED_FILE,
    REAL_LIFE_DIR,
)
from src.common.logger import get_logger, setup_logging
from src.data.real_life import list_files
from src.evaluation.fingerprint import LOCK_FILE, fingerprint

logger = get_logger("scripts.lock_final_tests")

TRAININGS = MODELS_DIR / "trained-20-rounds"


def make_fingerprints() -> list[dict[str, str]]:
    """Return one row for every model and every group of test images."""
    groups = {}
    # The final tests of the first round used the app models of that time
    for folder, pattern in ((OLD_MODELS_DIR, "*.pt"), (MODELS_DIR, f"{TRAININGS.name}/*/*.pt")):
        for path in sorted(folder.glob(pattern)):
            name = path.relative_to(folder).as_posix()
            groups[f"model {name}"] = (folder, [name])
    with PREPARED_FILE.open(encoding="utf-8", newline="") as file:
        images = list(csv.DictReader(file))
    for split in ("test", "hidden"):
        names = [row["file_name"] for row in images if row["split"] == split]
        groups[f"images {split}"] = (PREPARED_DIR, names)
    for part in ("phone", "ai", "shared"):
        names = [p.relative_to(REAL_LIFE_DIR).as_posix() for p in list_files(REAL_LIFE_DIR / part)]
        groups[f"images real-life {part}"] = (REAL_LIFE_DIR, names)
    return [
        {"what": what, "files": str(len(names)), "fingerprint": fingerprint(folder, names)}
        for what, (folder, names) in groups.items()
    ]


def main() -> int:
    """Make the file, or return 1 if something changed since it was made."""
    setup_logging("lock_final_tests")
    rows = make_fingerprints()
    if not LOCK_FILE.exists():
        with LOCK_FILE.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        logger.info("[5.1] Saved the fingerprints of %d models and image groups", len(rows))
        return 0
    with LOCK_FILE.open(encoding="utf-8", newline="") as file:
        locked = {row["what"]: row for row in csv.DictReader(file)}
    now = {row["what"]: row for row in rows}
    changed = [what for what in locked.keys() | now.keys() if locked.get(what) != now.get(what)]
    for what in sorted(changed):
        logger.error("[5.1] Changed since the rules were written: %s", what)
    if not changed:
        logger.info("[5.1] Nothing changed: all %d fingerprints are the same", len(rows))
    return 1 if changed else 0


if __name__ == "__main__":
    sys.exit(main())
