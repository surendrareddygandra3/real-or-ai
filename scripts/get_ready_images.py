"""Choose 50 Seedream 4.5 and 50 Krea 2 Turbo images by chance for the new exam.

Drawings, posters and covers are left out with rules, not with our models. Krea images are read
in small parts, so only about 0.4 GB is downloaded instead of 2 GB.
Run from the project folder: python -m scripts.get_ready_images
"""

import io
import random
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import open_clip
import pyarrow.parquet as pq
import torch
from huggingface_hub import HfFileSystem
from PIL import Image

from src.common.config import NEW_EXAM_DIR, SEED
from src.common.logger import get_logger, setup_logging
from src.data.drawings import DRAWING, MODEL, PHOTO, drawing_scores

logger = get_logger("scripts.get_ready_images")

WANTED = 50  # images of each tool
SPARE = 25  # more images, because some look like drawings
SEEDREAM = "datasets/ash12321/seedream-4.5-generated-2k@9adb0becc0de7ff618cee6b05a42d68acc1764a9"
KREA = (
    "datasets/ComplexDataLab/OpenFake@d55c35d7425ae688a161c5026000352e0e91d331"
    "/supplement/t2i/2026-11/supplement_t2i-2026-11-00003.parquet"
)
KREA_PARTS = 3  # each has 100 images and about 120 MB
NOT_PHOTOS = re.compile(
    r"poster|cover|logo|promotional|advert|screenshot|infographic|illustrat|drawing|painting"
    r"|cartoon|anime|diagram|graphic|render|artwork|sketch|collage|banner|flyer|meme|map",
    re.IGNORECASE,
)
DRAWING_LIMIT = 0.5  # chance of being a drawing
# Left out after looking at all images: a printed card, a magazine cover, and a medical picture
# of a half-dressed person, which does not belong in a college project
LEFT_OUT = {"part-00-014", "part-03-040", "part-08-039"}


def read_seedream(chooser: random.Random) -> list[tuple[str, bytes]]:
    """Return images from the Seedream collection, chosen by chance."""
    files = HfFileSystem()
    names = [f"image_{number:04}.png" for number in range(1, 201)]
    names = chooser.sample(names, WANTED + SPARE)
    with ThreadPoolExecutor(4) as pool:
        contents = pool.map(lambda name: files.cat_file(f"{SEEDREAM}/{name}"), names)
        return list(zip([name.removesuffix(".png") for name in names], contents, strict=True))


def read_krea(chooser: random.Random) -> list[tuple[str, bytes]]:
    """Return Krea images whose description is about a photo, chosen by chance."""
    found = []
    with HfFileSystem().open(KREA, block_size=2**23) as handle:
        table = pq.ParquetFile(handle, pre_buffer=False)
        for part in sorted(chooser.sample(range(table.num_row_groups), KREA_PARTS)):
            rows = table.read_row_group(part, columns=["image", "prompt", "model"]).to_pylist()
            found += [
                (f"part-{part:02}-{number:03}", row["image"]["bytes"])
                for number, row in enumerate(rows)
                if row["model"] == "krea/Krea-2-Turbo"
                and "photo" in row["prompt"].lower()
                and not NOT_PHOTOS.search(row["prompt"])
            ]
            logger.info("[5B.2] Krea part %d: %d photos so far", part, len(found))
    return chooser.sample(found, min(len(found), WANTED + SPARE))


@torch.inference_mode()
def find_drawings(images: list[Image.Image]) -> np.ndarray:
    """Return how much each image looks like a drawing, from 0 to 1."""
    model, _, transform = open_clip.create_model_and_transforms(MODEL)
    model.eval()
    sentences = model.encode_text(open_clip.get_tokenizer(MODEL)(PHOTO + DRAWING), normalize=True)
    batches = torch.stack([transform(image) for image in images]).split(16)
    seen = torch.cat([model.encode_image(batch, normalize=True) for batch in batches])
    return drawing_scores(seen.numpy(), sentences.numpy())


def main() -> int:
    """Save the first good images of both tools, exactly as they were published."""
    setup_logging("get_ready_images")
    for tool, read in (("seedream-4.5", read_seedream), ("krea-2-turbo", read_krea)):
        folder = NEW_EXAM_DIR / "ai" / tool
        if folder.exists():
            logger.info("[5B.2] %s is already here", tool)
            continue
        chosen = read(random.Random(SEED))
        images = []
        for _, content in chosen:
            with Image.open(io.BytesIO(content)) as image:
                small = image.convert("RGB")
            small.thumbnail((512, 512))
            images.append(small)
        scores = find_drawings(images)
        good = [
            item
            for item, score in zip(chosen, scores, strict=True)
            if score < DRAWING_LIMIT and item[0] not in LEFT_OUT
        ]
        if len(good) < WANTED:
            raise ValueError(f"Only {len(good)} good images of {tool}")
        folder.mkdir(parents=True)
        for name, content in good[:WANTED]:
            with Image.open(io.BytesIO(content)) as image:
                ending = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}[image.format]
            (folder / f"{name}.{ending}").write_bytes(content)
        logger.info(
            "[5B.2] %s: %d of %d are photos, saved %d", tool, len(good), len(chosen), WANTED
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
