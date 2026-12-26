"""Let CLIP describe every image with 512 numbers and save them in data/descriptions.npz.

CLIP is a free model that can compare images with sentences. Faces are left out, because
that collection has only portraits. Run it from the project folder, about 15 minutes:
python -m scripts.describe_images
"""

import sys

import numpy as np
import open_clip
import torch
from torch.utils.data import DataLoader, Dataset

from src.common.config import DESCRIPTIONS_FILE, ORIGINAL_DIR, SMALL_SIZE
from src.common.logger import get_logger, setup_logging
from src.data.drawings import MODEL
from src.data.prepare import load_image, make_square
from src.data.sources import read_sources

logger = get_logger("scripts.describe_images")

WORKERS = 3
BATCH_SIZE = 64


class Images(Dataset):
    """The listed images in the form that CLIP needs."""

    def __init__(self, names: list[str], transform) -> None:
        self.names = names
        self.transform = transform

    def __len__(self) -> int:
        """Return the number of images."""
        return len(self.names)

    def __getitem__(self, position: int) -> torch.Tensor:
        """Return one image."""
        return self.transform(
            make_square(load_image(ORIGINAL_DIR / self.names[position]), SMALL_SIZE)
        )


@torch.inference_mode()
def main() -> int:
    """Describe all images except the faces."""
    setup_logging("describe_images")
    names = [s.file_name for s in read_sources() if not s.group.startswith("face-")]
    model, _, transform = open_clip.create_model_and_transforms(MODEL)
    model.eval()
    logger.info("[3.3] Describing %d images", len(names))
    parts = []
    done = 0
    for images in DataLoader(Images(names, transform), BATCH_SIZE, num_workers=WORKERS):
        parts.append(model.encode_image(images, normalize=True).numpy())
        done += len(images)
        if done // 1000 > (done - len(images)) // 1000 or done == len(names):
            logger.info("[3.3] %d of %d images", done, len(names))
    np.savez(DESCRIPTIONS_FILE, names=np.array(names), values=np.concatenate(parts))
    logger.info("[3.3] Finished")
    return 0


if __name__ == "__main__":
    sys.exit(main())
