"""Check the images of the new exam, make their compressed copies and lock everything.

The first run makes results/fingerprints-round-2.csv. Every later run compares the files with it.
Run from the project folder: python -m scripts.lock_new_exam
"""

import csv
import sys
from collections import Counter
from pathlib import Path

from src.common.config import (
    MEASUREMENTS_FILE,
    NEW_EXAM_DIR,
    NEW_EXAM_FILE,
    OLD_MODELS_DIR,
    PHONE_LIST_FILE,
    REAL_LIFE_DIR,
)
from src.common.logger import get_logger, setup_logging
from src.data.prepare import load_image
from src.data.real_life import SHARED, compress, list_files, read_fingerprint
from src.evaluation.fingerprint import NEW_LOCK_FILE, fingerprint

logger = get_logger("scripts.lock_new_exam")

WANTED = {"phone": 200, "ai/ernie-image-turbo": 100, "ai/seedream-4.5": 50, "ai/krea-2-turbo": 50}
MOST_FROM_ONE = 2  # photos from one photographer
ALIKE = 6  # different points of two fingerprints, or less: the same picture
APP_MODELS = ["cnn.pt", "hybrid.pt"]


def check_images(names: list[str]) -> list[str]:
    """Return the problems of the images: broken files and copies, also of older images."""
    problems = []
    with MEASUREMENTS_FILE.open(encoding="utf-8", newline="") as file:  # images of round 1
        rows = [row for row in csv.DictReader(file) if row["fingerprint"]]
    seen: list[tuple[str, int | None]] = [
        (row["file_name"], int(row["fingerprint"], 16)) for row in rows
    ]
    for path in list_files(REAL_LIFE_DIR):
        if SHARED not in path.parts:
            seen.append((f"first exam {path.name}", read_fingerprint(path)[0]))
    for name in names:
        code, problem = read_fingerprint(NEW_EXAM_DIR / name)
        if code is None:
            problems.append(f"{name}: {problem}")
            continue
        problems += [
            f"{name}: looks the same as {other}"
            for other, value in seen
            if value is not None and (code ^ value).bit_count() <= ALIKE
        ]
        seen.append((name, code))
    return problems


def check_rules(names: list[str]) -> list[str]:
    """Return the points of the rules that are not followed."""
    problems = []
    for folder, wanted in WANTED.items():
        count = sum(name.startswith(f"{folder}/") for name in names)
        if count != wanted:
            problems.append(f"{folder}: {count} images instead of {wanted}")
    with NEW_EXAM_FILE.open(encoding="utf-8", newline="") as file:
        photos = list(csv.DictReader(file))
    if {row["file_name"] for row in photos} != {n for n in names if n.startswith("phone/")}:
        problems.append("The list of phone photos and the folder are different")
    for account, count in Counter(row["account"] for row in photos).items():
        if count > MOST_FROM_ONE:
            problems.append(f"{account}: {count} photos from one photographer")
    with PHONE_LIST_FILE.open(encoding="utf-8", newline="") as file:
        training = {row["account"] for row in csv.DictReader(file) if row["part"] == "training"}
    both = training & {row["account"] for row in photos}
    return problems + [f"{account}: also in the training photos" for account in sorted(both)]


def make_copies(names: list[str]) -> None:
    """Make the compressed copies that are not here yet."""
    for name in names:
        copy = (NEW_EXAM_DIR / SHARED / name).with_suffix(".jpg")
        if not copy.exists():
            copy.parent.mkdir(parents=True, exist_ok=True)
            copy.write_bytes(compress(load_image(NEW_EXAM_DIR / name)))


def make_fingerprints() -> list[dict[str, str]]:
    """Return one row for each old app model and each part of the exam."""
    groups: dict[str, tuple[Path, list[str]]] = {
        f"model {name}": (OLD_MODELS_DIR, [name]) for name in APP_MODELS
    }
    for part in ("phone", "ai", SHARED):
        files = list_files(NEW_EXAM_DIR / part)
        names = [path.relative_to(NEW_EXAM_DIR).as_posix() for path in files]
        groups[f"images new exam {part}"] = (NEW_EXAM_DIR, names)
    return [
        {"what": what, "files": str(len(names)), "fingerprint": fingerprint(folder, names)}
        for what, (folder, names) in groups.items()
    ]


def main() -> int:
    """Lock the exam, or return 1 if there is a problem or something changed."""
    setup_logging("lock_new_exam")
    if NEW_LOCK_FILE.exists():
        with NEW_LOCK_FILE.open(encoding="utf-8", newline="") as file:
            same = list(csv.DictReader(file)) == make_fingerprints()
        logger.info("[5B.2] %s", "Nothing changed" if same else "CHANGED since it was locked")
        return 0 if same else 1

    files = [*list_files(NEW_EXAM_DIR / "phone"), *list_files(NEW_EXAM_DIR / "ai")]
    names = [path.relative_to(NEW_EXAM_DIR).as_posix() for path in files]
    problems = check_rules(names) + check_images(names)
    for problem in problems:
        logger.error("[5B.2] %s", problem)
    if problems:
        return 1
    make_copies(names)
    rows = make_fingerprints()
    with NEW_LOCK_FILE.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    logger.info("[5B.2] The exam is locked: %d images and their compressed copies", len(names))
    return 0


if __name__ == "__main__":
    sys.exit(main())
