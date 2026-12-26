"""Give the prepared images to the models."""

import csv
import random
from collections import Counter
from pathlib import Path

import torch
from PIL import Image
from torch.utils.data import Dataset
from torchvision.transforms import v2

from src.common.config import IMAGE_SIZE, PREPARED_FILE, SEED
from src.data.damage import damage_for_checking, damage_randomly

# Average colour and spread of the images that EfficientNet-B0 first learned from
MEAN = (0.485, 0.456, 0.406)
STD = (0.229, 0.224, 0.225)


def make_transform(training: bool, damaged: bool = False) -> v2.Compose:
    """Return the steps that turn an image into numbers for the models.

    damaged=True gives random damage in training, and otherwise always the same damage.
    """
    if training:
        # Small changes each time, so the model learns the signs of AI and not the exact image
        steps = [v2.RandomCrop(IMAGE_SIZE), v2.RandomHorizontalFlip()]
    else:
        steps = [v2.CenterCrop(IMAGE_SIZE)]
    if damaged:
        # After cutting, because a smaller picture is damaged faster
        steps.append(damage_randomly if training else damage_for_checking)
    return v2.Compose(
        [*steps, v2.ToImage(), v2.ToDtype(torch.float32, scale=True), v2.Normalize(MEAN, STD)]
    )


class PreparedImages(Dataset):
    """The images of one split (train, validation or test), listed in images.csv."""

    def __init__(
        self,
        folder: Path,
        split: str,
        training: bool,
        damaged: bool = False,
        limit: int | None = None,
    ) -> None:
        self.folder = folder
        self.transform = make_transform(training, damaged)
        with (folder / PREPARED_FILE.name).open(encoding="utf-8", newline="") as file:
            rows = [row for row in csv.DictReader(file) if row["split"] == split]
        if limit is not None:
            # A quick test needs only a few images, but of both labels
            rows = random.Random(SEED).sample(rows, min(limit, len(rows)))
        self.items = [(row["file_name"], float(row["label"] == "ai")) for row in rows]
        self.counts = Counter(row["label"] for row in rows)
        if len(self.counts) != 2:
            raise ValueError(f"'{split}' needs real and AI images, but has {dict(self.counts)}")

    def __len__(self) -> int:
        """Return the number of images."""
        return len(self.items)

    def __getitem__(self, position: int) -> tuple[torch.Tensor, float]:
        """Return one image as numbers, and its label: 1 = AI, 0 = real."""
        file_name, label = self.items[position]
        with Image.open(self.folder / file_name) as image:
            return self.transform(image.convert("RGB")), label
