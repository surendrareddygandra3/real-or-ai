"""Write docs/prompts-training.md: 800 prompts for AI images that look like quick phone photos.

Run from the project folder: python -m scripts.write_snapshot_prompts
"""

import random
import sys

from src.common.config import PROJECT_ROOT, SEED
from src.common.logger import get_logger, setup_logging
from src.data.real_life import read_prompts
from src.data.snapshot_prompts import write_prompts

logger = get_logger("scripts.write_snapshot_prompts")

FILE = PROJECT_ROOT / "docs" / "prompts-training.md"
EXAMS = ["prompts-new-exam.md", "real-life-set.md"]  # their prompts are never used for training
START = """# Prompts for the training images of the second round

FLUX.2 klein makes images from 7 of every 10 prompts, and Z-Image-Turbo from the other 3. \
The images are used only for training and validation. None of the prompts is used in an exam. \
The list is written by `python -m scripts.write_snapshot_prompts`.
"""


def main() -> int:
    """Write the prompts and check that no exam has one of them."""
    setup_logging("write_snapshot_prompts")
    prompts = write_prompts(random.Random(SEED))
    lines = [START]
    for name, texts in prompts.items():
        lines += [f"### {name}", *(f"{n}. {text}" for n, text in enumerate(texts, start=1)), ""]
    FILE.write_text("\n".join(lines), encoding="utf-8", newline="\n")

    saved = read_prompts(FILE)
    used = {text for name in EXAMS for text in read_prompts(FILE.with_name(name)).values()}
    same = used & set(saved.values())
    logger.info("[5B.3] %d prompts, %d different", len(saved), len(set(saved.values())))
    if same:
        logger.error("[5B.3] In an exam too: %s", same)
    return int(bool(same))


if __name__ == "__main__":
    sys.exit(main())
