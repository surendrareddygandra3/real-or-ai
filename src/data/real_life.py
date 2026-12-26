"""Check the real-life set: the user's own photos, new AI images and their WhatsApp copies."""

import re
from pathlib import Path

import numpy as np
from PIL import Image

from src.data.prepare import fingerprint, load_image, make_square

PHONE_TYPES = (
    "00-new",  # photos that are not sorted yet
    "01-home",
    "02-plain",
    "03-streets",
    "04-food",
    "05-nature-pets",
    "06-selfies",
    "07-objects",
    "08-dark",
    "09-blurry",
    "10-random",
)
AI_TOOLS = ("z-image-turbo", "flux2-klein", "chatgpt", "gemini", "other")
FOLDERS = (
    *(f"phone/{name}" for name in PHONE_TYPES),
    *(f"ai/{name}" for name in AI_TOOLS),
    "whatsapp",
)
# WhatsApp makes a photo smaller and less sharp, so a copy is never exactly the same.
# 10 of 64 parts may differ, as in the search for copies in the dataset
MAX_DIFFERENCE = 10


def read_prompts(path: Path) -> dict[str, str]:
    """Return {file name: prompt} from the guide, such as 01-home-1. Types keep their order."""
    prompts = {}
    types = iter(PHONE_TYPES[1:])
    folder = ""
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("### "):
            folder = next(types)
        elif match := re.match(r"(\d)\. (.+)", line):
            prompts[f"{folder}-{match[1]}"] = match[2]
    return prompts


def make_folders(folder: Path) -> None:
    """Create the empty folders for the user. Existing files stay as they are."""
    for name in FOLDERS:
        (folder / name).mkdir(parents=True, exist_ok=True)


def list_files(folder: Path) -> list[Path]:
    """Return all files in a folder and its subfolders, without hidden computer files."""
    skip = {"desktop.ini", "thumbs.db", ".ds_store"}
    return sorted(p for p in folder.rglob("*") if p.is_file() and p.name.lower() not in skip)


def read_fingerprint(path: Path) -> tuple[int | None, str | None]:
    """Return the fingerprint of an image, or the reason why it cannot be used."""
    try:
        return fingerprint(make_square(load_image(path))), None
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        if path.suffix.lower() in {".heic", ".heif"}:
            return None, "iPhone format (HEIC), please save it as JPG"
        return None, str(error)


def match_copies(originals: list[int], copies: list[int]) -> list[int | None]:
    """Return the position of the closest original of each copy, or None when none is close."""
    if not originals:
        return [None] * len(copies)
    values = np.array(originals, dtype=np.uint64)
    result = []
    for copy in copies:
        differences = np.bitwise_count(values ^ np.uint64(copy))
        best = int(differences.argmin())
        result.append(best if differences[best] <= MAX_DIFFERENCE else None)
    return result
