"""Clean and balance the dataset. Every image left out gets a reason in data/left_out.csv.

The cleaning rules are the same for real and AI images. No image file is deleted.
Run from the project folder: python -m scripts.find_bad_images
"""

import csv
import re
import sys
from collections import Counter
from functools import lru_cache

import numpy as np
import open_clip
import torch
from PIL import Image

from src.common.config import (
    DESCRIPTIONS_FILE,
    LEFT_OUT_FILE,
    MEASUREMENTS_FILE,
    ORIGINAL_DIR,
    SMALL_SIZE,
)
from src.common.logger import get_logger, setup_logging
from src.data.balance import find_extra
from src.data.drawings import DRAWING, MODEL, PHOTO, drawing_scores
from src.data.photo import load_image, make_square
from src.data.prepare import find_copies, find_hidden_groups
from src.data.quality import find_reason
from src.data.sources import read_sources

logger = get_logger("scripts.find_bad_images")


def read_measurements() -> dict[str, dict[str, str]]:
    """Load the measured numbers of every image."""
    with MEASUREMENTS_FILE.open(encoding="utf-8", newline="") as file:
        return {row["file_name"]: row for row in csv.DictReader(file)}


@torch.inference_mode()
def read_drawing_scores() -> dict[str, float]:
    """Compare what CLIP saw in each image with the sentences about photos and drawings."""
    model = open_clip.create_model(MODEL).eval()
    sentences = model.encode_text(open_clip.get_tokenizer(MODEL)(PHOTO + DRAWING), normalize=True)
    with np.load(DESCRIPTIONS_FILE) as file:
        scores = drawing_scores(file["values"], sentences.numpy())
        return dict(zip(file["names"].tolist(), scores.tolist(), strict=True))


def main() -> int:
    """Find bad images, then copies among the good ones, and then balance the rest."""
    setup_logging("find_bad_images")
    sources = read_sources()
    numbers = read_measurements()
    drawings = read_drawing_scores()
    # The face collection has only portraits, so its images have no drawing score
    drawings |= {s.file_name: 0.0 for s in sources if s.group.startswith("face-")}
    if missing := [s.file_name for s in sources if s.file_name not in numbers.keys() & drawings]:
        logger.error("[3.3] %d images are not measured, such as %s", len(missing), missing[0])
        return 1

    left_out: dict[str, str] = {}
    for source in sources:
        name = source.file_name
        if reason := find_reason(numbers[name], drawings[name]):
            left_out[name] = reason
    good = [s.file_name for s in sources if s.file_name not in left_out]
    logger.info("[3.3] Looking for copies among %d images", len(good))

    @lru_cache(maxsize=2000)  # one image can be compared with many others
    def open_small(position: int) -> Image.Image:
        return make_square(load_image(ORIGINAL_DIR / good[position]), SMALL_SIZE).resize((32, 32))

    copies = find_copies([int(numbers[name]["fingerprint"], 16) for name in good], open_small)
    left_out |= {good[copy]: f"copy of {good[kept]}" for copy, kept in copies.items()}

    # Faces are already balanced. The hidden tool is balanced on its own, because it is a test
    hidden = find_hidden_groups(sources)
    scenes = [s for s in sources if s.file_name not in left_out and not s.group.startswith("face-")]
    sharpness = {s.file_name: float(numbers[s.file_name]["sharpness"]) for s in scenes}
    for is_hidden in (False, True):
        part = [s for s in scenes if (s.group in hidden) == is_hidden]
        left_out |= dict.fromkeys(find_extra(part, sharpness), "extra, to balance sharpness")

    with LEFT_OUT_FILE.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["file_name", "reason"])
        writer.writerows(sorted(left_out.items()))

    tools = {s.file_name: (s.label, s.source_or_tool) for s in sources}
    counts = Counter(
        (tools[name], re.split(" of |,", reason)[0]) for name, reason in left_out.items()
    )
    for ((label, tool), reason), count in sorted(counts.items()):
        logger.info("[3.3] %-4s | %-20s | %-12s | %d left out", label, tool, reason, count)
    for label in ("real", "ai"):
        kept = sum(s.label == label and s.file_name not in left_out for s in sources)
        logger.info("[3.3] %-4s | %d images kept", label, kept)
    logger.info("[3.3] Finished: %d kept, %d left out", len(sources) - len(left_out), len(left_out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
