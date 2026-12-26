"""Balance sharp and soft images, so that sharpness cannot give the answer away."""

import random
from bisect import bisect
from collections import defaultdict

from src.common.config import SEED
from src.data.sources import Source

# Images are compared with others of similar sharpness. Each number starts a new band
BANDS = [100, 200, 300, 450, 650, 900, 1300, 2000, 3000]
MAX_RATIO = 1.2  # in each band, one label may have at most this many times the other
SOFT_TOOL = "Stable Diffusion XL"  # much softer than the others, so it is reduced first


def find_extra(sources: list[Source], sharpness: dict[str, float], seed: int = SEED) -> list[str]:
    """Return the file names to leave out, so that both labels are similar in every band."""
    bands: dict[int, dict[str, list[Source]]] = defaultdict(lambda: {"real": [], "ai": []})
    for source in sorted(sources, key=lambda s: s.file_name):
        bands[bisect(BANDS, sharpness[source.file_name])][source.label].append(source)

    chooser = random.Random(seed)
    extra = []
    for _, labels in sorted(bands.items()):
        for label, other in (("real", "ai"), ("ai", "real")):
            count = len(labels[label]) - int(MAX_RATIO * len(labels[other]))
            if count <= 0:
                continue
            images = labels[label]
            chooser.shuffle(images)
            images.sort(key=lambda s: s.source_or_tool != SOFT_TOOL)  # keeps the random order
            extra += [source.file_name for source in images[:count]]
    return extra
