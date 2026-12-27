"""Find the parts of a photo that affected the answer of a model most.

One small square of the photo is covered at a time. If the model is then much less sure of its
answer, that square was important. This shows what the model used. It does not prove that this
part of the photo is fake.
"""

import math
from dataclasses import dataclass

import numpy as np
from PIL import Image

from src.common.config import IMAGE_SIZE, PREPARED_SIZE
from src.light.checker import LightModel, to_answer

# Chosen with validation images: covering the marked parts changed the answer more than covering
# random parts, in 39 of 40 comparisons
STEP = 32  # pixels between two places of the cover
COVER = 64  # width and height of the cover
GREY = (124, 116, 104)  # the average colour of the images that the models first learned from

CELLS = IMAGE_SIZE // STEP  # the result is a grid of 10 x 10 cells
WEAKEST = 0.5  # parts below this share of the strongest effect are not marked
CLEAR = 0.05  # if the confidence falls less than this, no single part was important
COLOUR = (214, 36, 110)
STRONGEST_COLOUR = 0.65  # how much of the photo the colour hides at most


@dataclass(frozen=True)
class Areas:
    """How important each part of the photo was for one model."""

    grid: list[list[float]]  # rows of cells, from 0 (not marked) to 1 (the most important)
    confidence: float  # in the answer, for the whole photo
    confidence_covered: float  # in the same answer, with the most important part covered

    @property
    def clear(self) -> bool:
        """Return True if one part of the photo really made a difference."""
        return self.confidence - self.confidence_covered >= CLEAR


def measure_effects(model: LightModel, pixels: np.ndarray) -> tuple[np.ndarray, float, float]:
    """Cover every part of a prepared photo once, and measure how much the answer changes.

    Returns the effect of each cell, the score of the whole photo, and the lowest support for the
    same answer. The support is below 0 if the answer changes.
    """
    score = float(model.scores(pixels[None])[0])
    direction = 1 if score > 0 else -1
    total, times = np.zeros((CELLS, CELLS)), np.zeros((CELLS, CELLS))
    wide = COVER // STEP
    lowest = abs(score)
    for row in range(CELLS - wide + 1):
        for column in range(CELLS - wide + 1):
            top, left = row * STEP, column * STEP
            covered = pixels.copy()
            covered[:, top : top + COVER, left : left + COVER] = np.array(GREY)[:, None, None]
            # One at a time, because groups of photos were slower on the laptop
            support = float(model.scores(covered[None])[0]) * direction
            total[row : row + wide, column : column + wide] += abs(score) - support
            times[row : row + wide, column : column + wide] += 1
            lowest = min(lowest, support)
    return total / times, score, lowest


def mark(effects: np.ndarray, weakest: float = WEAKEST) -> np.ndarray:
    """Turn the effects into a grid from 0 to 1, where only the strongest parts are above 0."""
    strongest = effects.max()
    if strongest <= 0:
        return np.zeros_like(effects)
    return np.clip((effects / strongest - weakest) / (1 - weakest), 0, 1)


def find_areas(model: LightModel, pixels: np.ndarray) -> Areas:
    """Return the parts of a prepared photo that affected the answer of a model most."""
    effects, score, lowest = measure_effects(model, pixels)
    after = 1 / (1 + math.exp(-lowest))
    return Areas(mark(effects).round(3).tolist(), to_answer(score).confidence, after)


def seen_square(width: int, height: int) -> tuple[float, float, float, float]:
    """Return left, top, width and height of the part that the models see, as shares of 1.

    The models get the middle of the photo as a square, without a small edge.
    """
    side = min(width, height) * IMAGE_SIZE / PREPARED_SIZE
    wide, high = side / width, side / height
    return (1 - wide) / 2, (1 - high) / 2, wide, high


def draw_areas(photo: Image.Image, grid: list[list[float]]) -> Image.Image:
    """Return a copy of the photo with the important parts in colour."""
    left, top, wide, high = seen_square(*photo.size)
    corner = round(left * photo.width), round(top * photo.height)
    size = round(wide * photo.width), round(high * photo.height)
    strength = Image.fromarray((np.array(grid) * STRONGEST_COLOUR * 255).astype(np.uint8))
    mask = Image.new("L", photo.size, 0)
    mask.paste(strength.resize(size, Image.Resampling.BICUBIC), corner)
    result = photo.copy()
    result.paste(COLOUR, (0, 0), mask)
    return result
