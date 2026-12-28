"""Keep the photos of saved checks in a private folder on this computer."""

import time
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image

from src.common.logger import get_logger

logger = get_logger(__name__)

LONGEST_SIDE = 1280  # pixels. Enough to look at, and much smaller than the original
QUALITY = 85
OLD_SECONDS = 60 * 60
DELETE_TRIES, DELETE_WAIT = 20, 0.1  # seconds


def make_small_copy(photo: Image.Image) -> bytes:
    """Return a smaller JPG without hidden details, such as the place where it was taken."""
    # A new image from the pixels only, so nothing else of the original file can come along
    small = Image.fromarray(np.asarray(photo))
    small.thumbnail((LONGEST_SIDE, LONGEST_SIDE), Image.Resampling.LANCZOS)
    file = BytesIO()
    small.save(file, "JPEG", quality=QUALITY)
    return file.getvalue()


def delete_file(file: Path) -> None:
    """Delete a file. Windows refuses this while another request reads it, so try a few times."""
    for tries_left in reversed(range(DELETE_TRIES)):
        try:
            file.unlink(missing_ok=True)
            return
        except PermissionError:
            if not tries_left:
                raise
            time.sleep(DELETE_WAIT)


class PhotoStore:
    """Two files for each check: a small copy to look at, and the square that the models saw."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        folder.mkdir(parents=True, exist_ok=True)

    def photo_file(self, check_id: str) -> Path:
        """Return where the copy to look at is."""
        return self.folder / f"{check_id}.jpg"

    def square_file(self, check_id: str) -> Path:
        """Return where the square for the models is."""
        return self.folder / f"{check_id}-seen.jpg"

    def save(self, check_id: str, photo: Image.Image, square: bytes) -> None:
        """Save both files of a new check."""
        self.photo_file(check_id).write_bytes(make_small_copy(photo))
        self.square_file(check_id).write_bytes(square)

    def delete(self, check_id: str) -> None:
        """Delete both files. It is fine if they are gone already."""
        for file in (self.photo_file(check_id), self.square_file(check_id)):
            delete_file(file)

    def delete_leftovers(self, saved_ids: set[str]) -> int:
        """Delete photos without a check, for example after a crash. Returns how many."""
        count = 0
        for file in self.folder.glob("*.jpg"):
            is_old = time.time() - file.stat().st_mtime > OLD_SECONDS
            if is_old and file.stem.removesuffix("-seen") not in saved_ids:
                file.unlink(missing_ok=True)
                count += 1
        return count
