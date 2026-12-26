"""Rules for choosing images from the collections."""

import re
from collections import Counter

PHOTO = re.compile(r"photo|35mm|dslr|canon|nikon|realistic|candid|iphone", re.IGNORECASE)
NOT_PHOTO = re.compile(
    r"illustrat|paint|draw|cartoon|anime|render|3d|vector|logo|sketch|poster|comic|pixel|collage"
    r"|clay|toy|lego|sculpt|surreal|fantasy|concept art|cgi|unreal|nude|naked|gore|blood",
    re.IGNORECASE,
)


def asks_for_photo(description: str | None) -> bool:
    """Tell whether a description asks for a photo, and not for a drawing or an unsafe image."""
    text = description or ""
    return bool(PHOTO.search(text)) and not NOT_PHOTO.search(text)


def same_text(description: str | None) -> str:
    """Return the start of a description in a simple form, so that small changes do not matter."""
    return re.sub(r"\W+", " ", (description or "").lower()).strip()[:80]


def take_some(texts: dict[int, str], most: int, used: Counter[str]) -> list[int]:
    """Return the rows to take when each description may be used only a few times."""
    count = Counter(used)
    taken = []
    for row, text in texts.items():
        if count[text] < most:
            count[text] += 1
            taken.append(row)
    return taken


def choose_rows(
    files: dict[str, dict[int, str]], sizes: dict[str, int], target: int, most: int
) -> list[tuple[str, int, str]]:
    """Choose images as (file, row, description), with as little to download as possible.

    Each step takes the file that gives the most new images for its size.
    """
    used: Counter[str] = Counter()
    left = dict(files)
    chosen: list[tuple[str, int, str]] = []
    while len(chosen) < target:
        gains = {name: take_some(texts, most, used) for name, texts in left.items()}
        best = max(gains, key=lambda name: len(gains[name]) / sizes[name], default=None)
        if best is None or not gains[best]:
            raise ValueError(f"Only {len(chosen)} of {target} images found")
        texts = left.pop(best)
        chosen += [(best, row, texts[row]) for row in gains[best]]
        used.update(texts[row] for row in gains[best])
    return chosen[:target]
