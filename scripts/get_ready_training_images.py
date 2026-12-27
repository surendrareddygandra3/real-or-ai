"""Download ready-made AI images for training: Z-Image-Turbo, FLUX.2 klein and Qwen-Image 2.1.

Drawings are left out with rules, not with our models. Qwen images are read one by one out of
big files, so that only about 0.9 GB is downloaded instead of 33 GB.
Run from the project folder: python -m scripts.get_ready_training_images
"""

import json
import random
import sys
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from huggingface_hub import HfFileSystem
from PIL import Image

from scripts.get_ready_images import DRAWING_LIMIT, NOT_PHOTOS, find_drawings
from src.common.config import NEW_TRAINING_DIR, SEED
from src.common.logger import get_logger, setup_logging

logger = get_logger("scripts.get_ready_training_images")

ZIMAGE = "datasets/lrzjason/ZImageTurboGen@b9340d56fa3dbd14726e8cb0871be889463bde8d"
FLUX = "datasets/agentlans/FLUX.2-klein-4B-stock-photos@e34e34b67dae3f2f6dc1b04d61403f2812eb1667/"
QWEN = (
    "datasets/webshart/qwen-image-2.1-generated-images@7fb60061955890fbcc697214cbfe9f9f5fd44ce9"
    "/data"
)
QWEN_SIZES = ["1024x1024", "768x1344", "1344x768"]
CANDIDATES = {"z-image-turbo": 800, "flux2-klein": 800, "qwen-image-2.1": 490}
READERS = 6  # downloads at the same time
READY_DIR = NEW_TRAINING_DIR / "ai-ready"
DRAWINGS_FILE = READY_DIR / "drawings.json"  # images that look like drawings

# A file name for us, and the place to read: path, first byte, last byte
Place = tuple[str, str, int | None, int | None]


def list_zimage(files: HfFileSystem) -> list[Place]:
    """List all Z-Image pictures. Their collection has no useful descriptions."""
    del files
    return [(f"{n}.webp", f"{ZIMAGE}/zimage_{n}.webp", None, None) for n in range(3000)]


def list_flux(files: HfFileSystem) -> list[Place]:
    """List the FLUX.2 pictures whose description is not about a drawing or a poster."""
    lines = files.cat_file(f"{FLUX}metadata.jsonl").decode().splitlines()
    rows = [json.loads(line) for line in lines if line]
    return [
        (row["file_name"].rsplit("/", 1)[-1], FLUX + row["file_name"], None, None)
        for row in rows
        if not NOT_PHOTOS.search(row["prompt"])
    ]


def list_qwen(files: HfFileSystem) -> list[Place]:
    """List the Qwen pictures whose description is not about a drawing or a poster."""
    found: list[Place] = []
    for size in QWEN_SIZES:
        for path in sorted(files.glob(f"{QWEN}/{size}/*.json")):
            for name, item in json.loads(files.cat_file(path))["files"].items():
                if name.endswith(".png") and not NOT_PHOTOS.search(" ".join(item["captions"])):
                    start = item["offset"]
                    big_file = path.removesuffix(".json") + ".tar"
                    found.append((name, big_file, start, start + item["length"]))
    return found


def get_all(tool: str, list_images: Callable[[HfFileSystem], list[Place]]) -> None:
    """Download pictures of one tool, chosen by chance. Pictures that are here are skipped."""
    files = HfFileSystem()
    folder = READY_DIR / tool
    folder.mkdir(parents=True, exist_ok=True)
    places = list_images(files)
    chosen = random.Random(SEED).sample(places, CANDIDATES[tool])

    def get(place: Place) -> None:
        name, path, start, end = place
        if not (folder / name).exists():
            (folder / name).write_bytes(files.cat_file(path, start=start, end=end))

    with ThreadPoolExecutor(READERS) as pool:
        for done, _ in enumerate(pool.map(get, chosen), start=1):
            if done % 200 == 0:
                logger.info("[5B.3] %s: %d of %d images", tool, done, len(chosen))
    size = sum(path.stat().st_size for path in folder.iterdir()) // 1_000_000
    logger.info("[5B.3] %s: %d of %d listed, %d MB", tool, len(chosen), len(places), size)


def main() -> int:
    """Download the pictures of all tools and note which ones look like drawings."""
    setup_logging("get_ready_training_images")
    lists = {"z-image-turbo": list_zimage, "flux2-klein": list_flux, "qwen-image-2.1": list_qwen}
    for tool, list_images in lists.items():
        get_all(tool, list_images)
    paths = sorted(path for tool in lists for path in (READY_DIR / tool).iterdir())
    drawings = []
    for start in range(0, len(paths), 200):  # in parts, to save memory
        part = paths[start : start + 200]
        images = []
        for path in part:
            with Image.open(path) as image:
                small = image.convert("RGB")
            small.thumbnail((512, 512))
            images.append(small)
        drawings += [
            path.relative_to(READY_DIR).as_posix()
            for path, score in zip(part, find_drawings(images), strict=True)
            if score >= DRAWING_LIMIT
        ]
    DRAWINGS_FILE.write_text(json.dumps(drawings, indent=1), encoding="utf-8")
    logger.info("[5B.3] %d of %d images look like drawings", len(drawings), len(paths))
    return 0


if __name__ == "__main__":
    sys.exit(main())
