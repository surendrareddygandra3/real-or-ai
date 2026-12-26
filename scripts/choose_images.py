"""Choose the 20,000 images and write data/sources.csv. Only lists are read, not images.

Run from the project folder: python -m scripts.choose_images
"""

import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import partial

from src.common.logger import get_logger, setup_logging
from src.data.choose import asks_for_photo, choose_rows, same_text
from src.data.huggingface import list_files, read_list, row_link, split_link
from src.data.sources import Source, write_sources

logger = get_logger("scripts.choose_images")

# Each collection with its exact version, so that later changes on the website do not matter
PAIRS = ("Shanmuk4622/ai-detection-dataset-v2", "fcf133e2")
FACES = ("TheKernel01/140k-Real-and-Fake-Faces", "2abaf3c0")
MIDJOURNEY = ("brivangl/midjourney-v6-llava", "fd982f08")
DALLE = ("OpenDatasets/dalle-3-dataset", "96822d5c")

REAL_COUNTS = {"coco": 4500, "imagenet": 3500}
REAL_NAMES = {"coco": "COCO", "imagenet": "ImageNet"}
# Folder in the collection, short name for the file, name for sources.csv, number of images
PAIR_TOOLS = [
    ("sd15", "sd15", "Stable Diffusion 1.5", 1000),
    ("sdxl", "sdxl", "Stable Diffusion XL", 1000),
    ("flux_schnell", "flux", "Flux", 1500),
    ("kandinsky22", "kandinsky", "Kandinsky 2.2", 1500),
]
FACE_COUNT = 2000  # of each label
MIDJOURNEY_COUNT = 1500
DALLE_COUNT = 1500
MIN_SIDE = 320  # pixels. Smaller real photos look less sharp than the AI images

READS_AT_ONCE = 8


def read_lists(
    collection: tuple[str, str], files: list[str], columns: list[str]
) -> dict[str, list[dict]]:
    """Read the same columns of many files at the same time."""
    with ThreadPoolExecutor(READS_AT_ONCE) as pool:
        lists = pool.map(partial(read_list, *collection, columns=columns), files)
        return dict(zip(files, lists, strict=True))


def choose_photos() -> dict[str, dict[str, str]]:
    """Return the links of the real photos that are big enough, by collection and number."""
    columns = ["image_id", "source_dataset", "orig_width", "orig_height"]
    photos: dict[str, dict[str, str]] = {name: {} for name in REAL_COUNTS}
    for file, rows in read_lists(PAIRS, list(list_files(*PAIRS, "real")), columns).items():
        for row, item in enumerate(rows):
            if min(item["orig_width"], item["orig_height"]) >= MIN_SIDE:
                photos[item["source_dataset"]][item["image_id"]] = row_link(*PAIRS, file, row)
    for name, count in REAL_COUNTS.items():
        if len(photos[name]) < count:
            raise ValueError(f"Only {len(photos[name])} of {count} {name} photos found")
        photos[name] = dict(sorted(photos[name].items())[:count])
    return photos


def choose_pairs() -> list[Source]:
    """Take 8,000 real photos, and for 5,000 of them one AI image of the same scene."""
    photos = choose_photos()
    chosen = [
        Source(f"real/{name}-{key[5:]}.png", "real", REAL_NAMES[name], link, "Non-commercial")
        for name, links in photos.items()
        for key, link in links.items()  # key looks like real_000123
    ]
    # Each tool gets its own photos, half from COCO and half from ImageNet
    start = 0
    for folder, short, tool, count in PAIR_TOOLS:
        end = start + count // 2
        lists = read_lists(PAIRS, list(list_files(*PAIRS, f"data/{folder}")), ["source_real_id"])
        links = {
            item["source_real_id"]: row_link(*PAIRS, file, row)
            for file, rows in lists.items()
            for row, item in enumerate(rows)
        }
        chosen += [
            Source(f"ai/{name}-{key[5:]}-{short}.png", "ai", tool, links[key], "Non-commercial")
            for name in photos
            for key in list(photos[name])[start:end]
        ]
        start = end
        logger.info("[3.1] %s: %d images chosen", tool, count)
    return chosen


def choose_faces() -> list[Source]:
    """Take the first 2,000 real faces and the first 2,000 AI faces."""
    file = next(name for name in list_files(*FACES, "data") if "train" in name)
    found: Counter[str] = Counter()
    chosen = []
    for row, item in enumerate(read_list(*FACES, file, ["label"])):
        label = "ai" if item["label"] == 1 else "real"  # this collection uses 0 = real, 1 = fake
        if found[label] == FACE_COUNT:
            continue
        found[label] += 1
        ending, tool = ("-stylegan", "StyleGAN") if label == "ai" else ("", "FFHQ")
        licence = "CC (type not stated)" if label == "ai" else "CC, non-commercial"
        file_name = f"{label}/face-{row:06d}{ending}.jpg"
        chosen.append(Source(file_name, label, tool, row_link(*FACES, file, row), licence))
    return chosen


def name_by_scene(rows: list[tuple[str, int, str]], short: str) -> list[tuple[str, str, int]]:
    """Name images so that those with the same description share a group."""
    scenes: dict[str, int] = {}
    seen: Counter[str] = Counter()
    named = []
    for file, row, text in rows:
        scene = scenes.setdefault(text, len(scenes) + 1)
        seen[text] += 1
        named.append((f"ai/{short}-{scene:06d}-{seen[text]}", file, row))
    return named


def choose_midjourney() -> list[Source]:
    """Take images that the collection describes as photographs, at most 2 of one scene."""
    file, size = next(iter(list_files(*MIDJOURNEY, "data").items()))
    texts = {
        row: same_text(item["prompt"])
        for row, item in enumerate(read_list(*MIDJOURNEY, file, ["prompt", "llava"]))
        if (item["llava"] or "").strip().lower().startswith("photograph")
    }
    rows = choose_rows({file: texts}, {file: size}, MIDJOURNEY_COUNT, most=2)
    return [
        Source(f"{name}.jpg", "ai", "Midjourney v6", row_link(*MIDJOURNEY, file, row), "MIT")
        for name, file, row in name_by_scene(rows, "midjourney")
    ]


def choose_dalle() -> list[Source]:
    """Take images whose description asks for a photo, at most 3 of one scene."""
    sizes = list_files(*DALLE, "data")
    texts = {
        file: {
            row: same_text(item["caption"])
            for row, item in enumerate(rows)
            if asks_for_photo(item["caption"])
        }
        for file, rows in read_lists(DALLE, list(sizes), ["caption"]).items()
    }
    rows = choose_rows(texts, sizes, DALLE_COUNT, most=3)
    return [
        Source(f"{name}.png", "ai", "DALL-E 3", row_link(*DALLE, file, row), "CC0")
        for name, file, row in name_by_scene(rows, "dalle3")
    ]


def main() -> int:
    """Choose all images, save the list and show how many there are."""
    setup_logging("choose_images")
    logger.info("[3.1] Reading the lists of 4 collections. This takes about 2 minutes")
    sources = []
    for choose in (choose_faces, choose_midjourney, choose_dalle, choose_pairs):
        sources += choose()
        logger.info("[3.1] %d images chosen so far", len(sources))
    write_sources(sources)

    for (label, tool), count in sorted(
        Counter((s.label, s.source_or_tool) for s in sources).items()
    ):
        logger.info("[3.1] %-4s | %-20s | %d images", label, tool, count)
    files = {split_link(s.link)[:3] for s in sources}
    logger.info("[3.1] Finished: %d images in %d files to download", len(sources), len(files))
    return 0


if __name__ == "__main__":
    sys.exit(main())
