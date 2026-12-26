"""Clean, resize and split the images, so that both models learn from fair data."""

import random
from collections import defaultdict
from collections.abc import Callable
from io import BytesIO
from pathlib import Path

import imagehash
import numpy as np
from PIL import Image, ImageOps

from src.common.config import PREPARED_SIZE, SEED
from src.data.sources import Source

SPLITS = {"train": 0.70, "validation": 0.15, "test": 0.15}
JPEG_QUALITY = 95
# Fingerprints with at most this many different parts, out of 64, may belong to copies
MAX_DIFFERENCE = 10
MAX_PIXEL_DIFFERENCE = 14.5  # average difference of two small copies, from 0 to 255


def load_image(path: Path) -> Image.Image:
    """Open an image fully, turned the right way up and in normal colours."""
    with Image.open(path) as image:
        image.load()  # reads the whole file, so a damaged image fails here
        return ImageOps.exif_transpose(image).convert("RGB")


def make_square(image: Image.Image, size: int = PREPARED_SIZE) -> Image.Image:
    """Keep the middle square and resize it. Too-small images are refused, not stretched."""
    if min(image.size) < size:
        raise ValueError(f"too small: {image.width} x {image.height}, needs {size} x {size}")
    return ImageOps.fit(image, (size, size), Image.Resampling.LANCZOS)


def to_jpeg(image: Image.Image) -> bytes:
    """Turn every image into the same kind of JPG, so the file type cannot give the answer away."""
    # A new image from the pixels only: no camera details or other hidden information
    pixels = Image.fromarray(np.asarray(image))
    file = BytesIO()
    pixels.save(file, "JPEG", quality=JPEG_QUALITY, subsampling=0)
    return file.getvalue()


def save_image(image: Image.Image, path: Path) -> None:
    """Save a prepared image."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(to_jpeg(image))


def fingerprint(image: Image.Image) -> int:
    """Return a 64-part fingerprint that stays almost the same when an image is copied."""
    return int(str(imagehash.phash(image)), 16)


def pixel_difference(first: Image.Image, second: Image.Image) -> float:
    """Return how different two images look, from 0 (the same) to 255."""
    small = [np.asarray(image.resize((32, 32)), dtype=np.float32) for image in (first, second)]
    return float(np.abs(small[0] - small[1]).mean())


def find_copies(
    fingerprints: list[int], open_image: Callable[[int], Image.Image]
) -> dict[int, int]:
    """Return {position of a copy: position of the image to keep}. The first one is kept.

    Similar fingerprints are only a hint, because portraits of different people can have them.
    Therefore the two images are also compared directly.
    """
    values = np.array(fingerprints, dtype=np.uint64)
    copies: dict[int, int] = {}
    for i in range(len(values)):
        if i in copies:
            continue
        differences = np.bitwise_count(values[i + 1 :] ^ values[i])
        for j in np.flatnonzero(differences <= MAX_DIFFERENCE) + i + 1:
            if j in copies:
                continue
            if pixel_difference(open_image(i), open_image(j)) <= MAX_PIXEL_DIFFERENCE:
                copies[int(j)] = i
    return copies


def split_groups(sources: list[Source], seed: int = SEED) -> dict[str, str]:
    """Return {group: train, validation or test}.

    Images about the same scene stay together. Otherwise a model could remember a scene
    from training and look better in the test than it is.
    """
    members: dict[str, set[str]] = defaultdict(set)
    for source in sources:
        members[source.group].add(source.source_or_tool)

    # Split each kind of group separately, so every AI tool appears in every part
    kinds: dict[tuple[str, ...], list[str]] = defaultdict(list)
    for group, tools in members.items():
        kinds[tuple(sorted(tools))].append(group)

    chooser = random.Random(seed)
    result = {}
    for _, groups in sorted(kinds.items()):
        groups.sort()
        chooser.shuffle(groups)
        train_end = round(len(groups) * SPLITS["train"])
        validation_end = round(len(groups) * (SPLITS["train"] + SPLITS["validation"]))
        for position, group in enumerate(groups):
            if position < train_end:
                result[group] = "train"
            elif position < validation_end:
                result[group] = "validation"
            else:
                result[group] = "test"
    return result
