"""Open a photo and bring it into the form that both models need.

Only small libraries are used here, because the app runs this for every photo.
"""

from io import BytesIO
from pathlib import Path
from typing import BinaryIO

import numpy as np
from PIL import Image, ImageOps

from src.common.config import PREPARED_SIZE, SMALL_SIZE

JPEG_QUALITY = 95


def load_image(file: Path | BinaryIO) -> Image.Image:
    """Open an image fully, turned the right way up and in normal colours."""
    with Image.open(file) as image:
        image.load()  # reads the whole file, so a damaged image fails here
        return ImageOps.exif_transpose(image).convert("RGB")


def make_square(image: Image.Image, size: int = PREPARED_SIZE) -> Image.Image:
    """Keep the middle square and resize it. Too-small images are refused."""
    if min(image.size) < SMALL_SIZE:
        needed = f"{SMALL_SIZE} x {SMALL_SIZE}"
        raise ValueError(f"too small: {image.width} x {image.height}, needs {needed}")
    return ImageOps.fit(image, (size, size), Image.Resampling.LANCZOS)


def to_jpeg(image: Image.Image) -> bytes:
    """Turn every image into the same kind of JPG, so the file type cannot give the answer away."""
    # A new image from the pixels only: no camera details or other hidden information
    pixels = Image.fromarray(np.asarray(image))
    file = BytesIO()
    pixels.save(file, "JPEG", quality=JPEG_QUALITY, subsampling=0)
    return file.getvalue()
