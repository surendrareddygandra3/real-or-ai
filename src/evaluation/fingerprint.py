"""Fingerprints of files, to prove that the models and the test images were not changed."""

import hashlib
from collections.abc import Iterable
from pathlib import Path


def fingerprint(folder: Path, names: Iterable[str]) -> str:
    """Return one short code for all these files. Any change in a file gives another code."""
    total = hashlib.sha256()
    for name in sorted(names):
        content = hashlib.sha256((folder / name).read_bytes()).hexdigest()
        total.update(f"{name} {content}\n".encode())
    return total.hexdigest()
