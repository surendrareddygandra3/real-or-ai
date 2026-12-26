"""Download the 500 images of the small trial and list them in data/sources.csv.

Run from the project folder: python -m scripts.get_trial_images
"""

import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed

from src.common.config import ORIGINAL_DIR
from src.common.logger import get_logger, setup_logging
from src.data.huggingface import get_rows, row_link, save_image
from src.data.sources import Source, write_sources

logger = get_logger("scripts.get_trial_images")

SCENES = "NasrinImp/COCO_AI"
FACES = "TheKernel01/140k-Real-and-Fake-Faces"
SCENE_COUNT = 150  # real photos, and the same number of AI images
FACE_COUNT = 100  # of each label
DOWNLOADS_AT_ONCE = 8

# Column in the collection, short name for the file, name for sources.csv
AI_TOOLS = [
    ("sdxl_image", "sdxl", "Stable Diffusion XL"),
    ("dalle_image", "dalle3", "DALL-E 3"),
    ("midjourney_image", "midjourney", "Midjourney"),
]


def choose_scenes() -> list[tuple[Source, str]]:
    """Take 150 real photos, and one AI image made from the same description as each."""
    chosen = []
    for row in get_rows(SCENES, 0, SCENE_COUNT):
        number = row["row_number"]
        link = row_link(SCENES, number)
        # Take the tools in turn, so that each one gives 50 images
        column, short, tool = AI_TOOLS[number % len(AI_TOOLS)]
        real = Source(f"real/coco-{number:05d}.jpg", "real", "COCO", link, "not stated")
        ai = Source(f"ai/coco-{number:05d}-{short}.jpg", "ai", tool, link, "not stated")
        chosen += [(real, row["coco_image"]["src"]), (ai, row[column]["src"])]
    return chosen


def choose_faces() -> list[tuple[Source, str]]:
    """Take the first 100 real faces and the first 100 AI faces."""
    chosen: list[tuple[Source, str]] = []
    found: Counter[str] = Counter()
    start = 0
    while min(found["real"], found["ai"]) < FACE_COUNT:
        for row in get_rows(FACES, start, 100):
            number = row["row_number"]
            label = "ai" if row["label"] == 1 else "real"  # this collection uses 0 = real, 1 = fake
            if found[label] == FACE_COUNT:
                continue
            found[label] += 1
            name, tool = ("-stylegan", "StyleGAN") if label == "ai" else ("", "FFHQ")
            licence = "CC (type not stated)" if label == "ai" else "CC, non-commercial only"
            file_name = f"{label}/face-{number:05d}{name}.jpg"
            source = Source(file_name, label, tool, row_link(FACES, number), licence)
            chosen.append((source, row["image"]["src"]))
        start += 100
    return chosen


def main() -> int:
    """Choose the images, download them and save the list."""
    setup_logging("get_trial_images")
    logger.info("[2.1] Choosing images from 2 Hugging Face collections")
    chosen = choose_scenes() + choose_faces()

    logger.info("[2.1] Downloading %d images to data/original", len(chosen))
    total_bytes = 0
    with ThreadPoolExecutor(DOWNLOADS_AT_ONCE) as pool:
        jobs = [pool.submit(save_image, url, ORIGINAL_DIR / s.file_name) for s, url in chosen]
        for done, job in enumerate(as_completed(jobs), start=1):
            total_bytes += job.result()
            if done % 50 == 0 or done == len(jobs):
                logger.info("[2.1] %d of %d images, %.1f MB", done, len(jobs), total_bytes / 1e6)

    # Saved last, so the list never names an image that was not downloaded
    sources = [source for source, _ in chosen]
    write_sources(sources)
    for (label, tool), count in sorted(
        Counter((s.label, s.source_or_tool) for s in sources).items()
    ):
        logger.info("[2.1] %-4s | %-19s | %d images", label, tool, count)
    logger.info("[2.1] Finished. sources.csv lists %d images", len(sources))
    return 0


if __name__ == "__main__":
    sys.exit(main())
