"""Clean, resize and split the images, so that both models learn from fair data."""

import random
from collections import defaultdict
from collections.abc import Callable
from functools import cache
from io import BytesIO
from pathlib import Path

import imagehash
import numpy as np
from PIL import Image, ImageOps, JpegImagePlugin

from src.common.config import PREPARED_SIZE, SEED, SMALL_SIZE
from src.data.sources import Source

SPLITS = {"train": 0.70, "validation": 0.15, "test": 0.15}
# Images of this tool are never used for training or for choosing a model. They show how
# well the models find images of an AI tool that they do not know
HIDDEN_TOOL = "Kandinsky 2.2"
JPEG_QUALITY = 95
BASIC_DETAILS = {"jfif", "jfif_version", "jfif_unit", "jfif_density"}
# Fingerprints with at most this many different parts, out of 64, may belong to copies
MAX_DIFFERENCE = 10
MAX_PIXEL_DIFFERENCE = 14.5  # average difference of two small copies, from 0 to 255


def load_image(path: Path) -> Image.Image:
    """Open an image fully, turned the right way up and in normal colours."""
    with Image.open(path) as image:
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


def save_image(image: Image.Image, path: Path) -> None:
    """Save a prepared image."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(to_jpeg(image))


def prepared_name(file_name: str) -> str:
    """Return the name of the prepared file, such as real/coco-000001.jpg."""
    return Path(file_name).with_suffix(".jpg").as_posix()


def find_file_problem(path: Path) -> str | None:
    """Check that a prepared file has the same form as all others, or return what is wrong."""
    with Image.open(path) as image:
        image.load()
        if (image.format, image.mode, image.size) != ("JPEG", "RGB", (PREPARED_SIZE,) * 2):
            return f"wrong form: {image.format}, {image.mode}, {image.size}"
        if image.quantization != _jpeg_tables() or JpegImagePlugin.get_sampling(image) != 0:
            return "wrong JPG quality"
        # Every JPG has these basic details. Anything else, such as a camera name, is hidden data
        if extra := set(image.info) - BASIC_DETAILS:
            return f"hidden data: {sorted(extra)}"
    return None


@cache
def _jpeg_tables() -> dict[int, list[int]]:
    """Return the quality tables that every prepared JPG must have."""
    with Image.open(BytesIO(to_jpeg(Image.new("RGB", (16, 16))))) as image:
        return image.quantization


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


def find_hidden_groups(all_sources: list[Source]) -> set[str]:
    """Return the scenes of the hidden tool.

    Use the full list here, with the left-out images. Otherwise a real photo would move to
    the training images as soon as its partner of the hidden tool is left out.
    """
    return {source.group for source in all_sources if source.source_or_tool == HIDDEN_TOOL}


def split_groups(sources: list[Source], hidden: set[str], seed: int = SEED) -> dict[str, str]:
    """Return {group: train, validation, test or hidden}.

    Images about the same scene stay together. Otherwise a model could remember a scene
    from training and look better in the test than it is.
    """
    members: dict[str, set[str]] = defaultdict(set)
    for source in sources:
        members[source.group].add(source.source_or_tool)

    # Split each kind of group separately, so every AI tool appears in every part
    kinds: dict[tuple[str, ...], list[str]] = defaultdict(list)
    result = {}
    for group, tools in members.items():
        if group in hidden:
            result[group] = "hidden"
        else:
            kinds[tuple(sorted(tools))].append(group)

    chooser = random.Random(seed)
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
