"""Fingerprints of files, to prove that the models and the test images were not changed."""

import csv
import hashlib
from collections.abc import Iterable
from pathlib import Path

from src.common.config import RESULTS_DIR

LOCK_FILE = RESULTS_DIR / "fingerprints.csv"  # made before the final tests
NEW_LOCK_FILE = RESULTS_DIR / "fingerprints-round-2.csv"  # made before the second round
NEW_MODELS_LOCK_FILE = RESULTS_DIR / "fingerprints-new-models.csv"  # made before the new exam


def fingerprint(folder: Path, names: Iterable[str]) -> str:
    """Return one short code for all these files. Any change in a file gives another code."""
    total = hashlib.sha256()
    for name in sorted(names):
        content = hashlib.sha256((folder / name).read_bytes()).hexdigest()
        total.update(f"{name} {content}\n".encode())
    return total.hexdigest()


def require_unchanged(
    what: str, folder: Path, names: Iterable[str], lock_file: Path | None = None
) -> None:
    """Stop if these files are not the same as when the rules were written."""
    with (lock_file or LOCK_FILE).open(encoding="utf-8", newline="") as file:
        locked = {row["what"]: row["fingerprint"] for row in csv.DictReader(file)}
    if locked.get(what) != fingerprint(folder, names):
        raise ValueError(f"Changed since the rules were written: {what}")
