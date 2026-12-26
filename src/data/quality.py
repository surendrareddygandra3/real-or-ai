"""Measure an image, to find bad ones and to check that the dataset is fair."""

import cv2
import numpy as np
from PIL import Image

BLACK = 24  # pixels darker than this, from 0 to 255, count as black
MIN_FRAME = 2  # black rows that count as a frame
MIN_SHARPNESS = 40  # almost empty. Plain scenes such as walls are kept, because users upload them
MAX_DRAWING = 0.5  # above this, an image looks more like a drawing than a photo


def has_frame(gray: np.ndarray) -> bool:
    """Tell whether a black frame was added at one side of a photo.

    A frame ends in a straight line, with light pixels along most of it. A dark background
    of a normal photo does not.
    """
    for turn in range(4):
        light = np.rot90(gray, turn) > BLACK
        rows = light.any(axis=1)
        edge = int(rows.argmax()) if rows.any() else 0
        # Look 3 rows further, because the line itself can be soft
        if edge >= MIN_FRAME and light[min(edge + 3, len(light) - 1)].mean() > 0.6:
            return True
    return False


def measure(image: Image.Image) -> dict[str, float]:
    """Return simple numbers that describe a square, colour image."""
    pixels = np.asarray(image)
    gray = cv2.cvtColor(pixels, cv2.COLOR_RGB2GRAY)
    channels = pixels.astype(np.float32)
    return {
        "sharpness": round(float(cv2.Laplacian(gray, cv2.CV_64F).var()), 2),
        "contrast": round(float(gray.std()), 2),
        "brightness": round(float(gray.mean()), 2),
        "colour": round(float((channels.max(axis=2) - channels.min(axis=2)).mean()), 2),
        "frame": int(has_frame(gray)),
    }


def find_reason(numbers: dict[str, str], drawing: float) -> str | None:
    """Return why an image must be left out, or None when it is good."""
    if numbers["problem"]:
        return "damaged"
    if float(numbers["sharpness"]) < MIN_SHARPNESS:
        return "almost empty"
    if numbers["frame"] == "1":
        return "black frame"
    if drawing > MAX_DRAWING:
        return "drawing"
    return None
