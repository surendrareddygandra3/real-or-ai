"""Check the real-life set: phone photos, new AI images and their compressed copies."""

import re
from io import BytesIO
from pathlib import Path

from PIL import Image

from src.common.config import SMALL_SIZE
from src.data.photo import load_image, make_square
from src.data.prepare import fingerprint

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
)
SHARED = "shared"  # compressed copies, with the same folders and names as the originals
SHARED_SIZE = 1600  # longest side in pixels
SHARED_QUALITY = 70


def read_prompts(path: Path) -> dict[str, str]:
    """Return {file name: prompt} from the guide, such as 01-home-1. Types keep their order."""
    prompts = {}
    types = iter(PHONE_TYPES[1:])
    folder = ""
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("### "):
            folder = next(types)
        elif match := re.match(r"(\d+)\. (.+)", line):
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
        return fingerprint(make_square(load_image(path), SMALL_SIZE)), None
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        if path.suffix.lower() in {".heic", ".heif"}:
            return None, "iPhone format (HEIC), please save it as JPG"
        return None, str(error)


def compress(image: Image.Image) -> bytes:
    """Make a photo smaller and less sharp, in the way that chat apps do before sending it."""
    copy = image.copy()
    copy.thumbnail((SHARED_SIZE, SHARED_SIZE), Image.Resampling.LANCZOS)
    file = BytesIO()
    copy.save(file, "JPEG", quality=SHARED_QUALITY, subsampling="4:2:0")
    return file.getvalue()
