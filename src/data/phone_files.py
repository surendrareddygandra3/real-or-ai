"""Download listed phone photos and sort them into types. Our models are not used."""

import hashlib
import time
from pathlib import Path

import numpy as np
import open_clip
import torch

from src.common.config import SMALL_SIZE
from src.common.logger import get_logger
from src.data.commons import PAUSE, download
from src.data.drawings import MODEL
from src.data.photo import load_image, make_square
from src.data.photo_types import NOT_PHOTOS, SENTENCES, find_type
from src.data.prepare import fingerprint
from src.data.quality import measure

logger = get_logger("src.data.phone_files")

ALIKE = 6  # different points of two fingerprints, or less: the same picture


def photo_name(page: str) -> str:
    """Return a file name made from the link, so that it stays the same when the list grows."""
    return f"{hashlib.sha256(page.encode()).hexdigest()[:10]}.jpg"


def download_all(rows: list[dict[str, str]], folder: Path, step: str, most_bytes: float) -> None:
    """Download the photos that are not here yet. Stop when the folder is too big."""
    folder.mkdir(parents=True, exist_ok=True)
    size = sum(path.stat().st_size for path in folder.iterdir())
    for done, row in enumerate(rows, start=1):
        path = folder / row["file_name"]
        if not path.exists():
            if size > most_bytes:
                logger.warning("[%s] Stopped at %d MB", step, size // 1_000_000)
                return
            try:
                download(row["file_link"], path)
                size += path.stat().st_size
            except OSError as error:  # it is left out later, because the file is missing
                logger.warning("[%s] Could not get %s: %s", step, row["file_name"], error)
            time.sleep(PAUSE)
        if done % 100 == 0 or done == len(rows):
            logger.info("[%s] %d of %d photos, %d MB", step, done, len(rows), size // 1_000_000)


@torch.inference_mode()
def sort_photos(photos: list[dict[str, str]], folder: Path) -> list[dict[str, str]]:
    """Add the type to every usable photo. Broken photos, copies and scans are left out."""
    model, _, transform = open_clip.create_model_and_transforms(MODEL)
    model.eval()
    lines = [line for lines in SENTENCES.values() for line in lines] + NOT_PHOTOS
    sentences = model.encode_text(open_clip.get_tokenizer(MODEL)(lines), normalize=True)
    good = []
    seen: list[int] = []
    for photo in photos:
        try:
            image = load_image(folder / photo["file_name"])
            square = make_square(image, SMALL_SIZE)
        except (OSError, ValueError) as error:
            logger.warning("Left out %s: %s", photo["file_name"], error)
            continue
        code = fingerprint(square)
        match = model.encode_image(transform(image)[None], normalize=True) @ sentences.T
        kind = find_type(np.asarray(match[0]), measure(square))
        if kind and all((code ^ other).bit_count() > ALIKE for other in seen):
            seen.append(code)
            good.append(photo | {"type": kind})
    return good
