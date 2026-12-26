"""Measure how fast images are loaded, and which step is slow.

The GPU waits if this is too slow. Example: python -m scripts.loading_speed --workers 4
"""

import argparse
import os
import random
import sys
import time
from collections.abc import Callable, Iterable
from io import BytesIO
from pathlib import Path

import torch
from PIL import Image
from torch.utils.data import DataLoader

from src.common.config import PREPARED_DIR
from src.data import damage
from src.training.dataset import PreparedImages, make_transform, normalise


def clock(name: str, work: Callable, items: Iterable) -> list:
    """Do the work for every item, and print the average time."""
    start = time.perf_counter()
    results = [work(item) for item in items]
    each = (time.perf_counter() - start) / len(results) * 1000
    print(f"{name:32} {each:7.2f} ms per image", flush=True)
    return results


def open_image(content: bytes) -> Image.Image:
    """Turn the content of a JPG file into an image."""
    return Image.open(BytesIO(content)).convert("RGB")


def measure_steps(images: PreparedImages) -> None:
    """Time each step on its own, with one program."""
    torch.set_num_threads(1)
    paths = [images.folder / name for name, _ in images.items[:300]]
    contents = clock("Read the file, first time", Path.read_bytes, paths)
    clock("Read the file, second time", Path.read_bytes, paths)
    opened = clock("Open the JPG", open_image, contents)
    pixels = clock("Cut and turn into numbers", make_transform(training=True), opened)
    clock("Decimal numbers (now on the GPU)", normalise, pixels)
    small = [image.resize((320, 320)) for image in opened]
    clock("Damage: resize", lambda image: damage.resize(image, random.uniform(0.5, 1)), small)
    clock("Damage: blur (20% of images)", lambda image: damage.blur(image, 1), small)
    clock("Damage: noise (15% of images)", lambda image: damage.add_noise(image, 5, 1), small)
    clock("Damage: JPG", lambda image: damage.compress(image, 75), small)
    clock("Damage: all, as in training", damage.damage_randomly, small)


def measure_loader(images: PreparedImages, workers: int) -> None:
    """Time the real loading, with several programs at once."""
    start = time.perf_counter()
    count = sum(len(batch) for batch, _ in DataLoader(images, 32, num_workers=workers))
    print(f"{workers} programs: {count / (time.perf_counter() - start):.0f} images per second")


def main() -> int:
    """Measure the training images."""
    parser = argparse.ArgumentParser(description="Measure how fast images are loaded")
    parser.add_argument("--data", type=Path, default=PREPARED_DIR, help="folder with images.csv")
    parser.add_argument("--workers", type=int, default=4, help="programs that load images")
    parser.add_argument("--limit", type=int, default=2000, help="number of images")
    options = parser.parse_args()

    print("Processors:", os.cpu_count())
    images = PreparedImages(options.data, "train", training=True, damaged=True, limit=options.limit)
    measure_steps(images)
    measure_loader(images, options.workers)
    measure_loader(images, options.workers)
    return 0


if __name__ == "__main__":
    sys.exit(main())
