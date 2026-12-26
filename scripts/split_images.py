"""Split the prepared images into 4 groups and write data/prepared/images.csv.

Run from the project folder: python -m scripts.split_images
"""

import csv
import sys
from collections import Counter

from src.common.config import PREPARED_DIR, PREPARED_FILE
from src.common.logger import get_logger, setup_logging
from src.data.prepare import find_hidden_groups, prepared_name, split_groups
from src.data.sources import LABELS, read_good_sources, read_sources

logger = get_logger("scripts.split_images")

COLUMNS = ["file_name", "label", "source_or_tool", "group", "split"]


def main() -> int:
    """Give every image a split and show how many there are of each kind."""
    setup_logging("split_images")
    sources = read_good_sources()
    missing = [s for s in sources if not (PREPARED_DIR / prepared_name(s.file_name)).exists()]
    if missing:
        logger.error("[3.5] %d images are not prepared yet. Run prepare_images", len(missing))
        return 1

    split_of = split_groups(sources, find_hidden_groups(read_sources()))
    with PREPARED_FILE.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(COLUMNS)
        writer.writerows(
            [prepared_name(s.file_name), s.label, s.source_or_tool, s.group, split_of[s.group]]
            for s in sources
        )

    splits = sorted(set(split_of.values()))
    labels = Counter((split_of[s.group], s.label) for s in sources)
    tools = Counter((split_of[s.group], s.source_or_tool) for s in sources)
    for split in splits:
        real, ai = (labels[split, label] for label in LABELS)
        logger.info("[3.5] %-10s | %5d images | %d real | %d AI", split, real + ai, real, ai)
        parts = [f"{tool} {tools[part, tool]}" for part, tool in sorted(tools) if part == split]
        logger.info("[3.5] %-10s | %s", split, ", ".join(parts))
    logger.info("[3.5] Finished: %d images in %d groups", len(sources), len(splits))
    return 0


if __name__ == "__main__":
    sys.exit(main())
