"""Find images that look like drawings, by comparing them with sentences."""

import numpy as np

MODEL = "hf-hub:timm/vit_base_patch32_clip_224.openai"

PHOTO = [
    "a photo",
    "a photo of a person",
    "a photo of an animal",
    "a photo of food",
    "a photo of a room",
    "a photo of a computer",
    "a photo of a vehicle",
    "a photo of an object",
    "a photo of a landscape",
    "a black and white photo",
]
DRAWING = [
    "an oil painting",
    "a watercolor painting",
    "a pencil sketch",
    "a cartoon illustration",
    "an anime drawing",
    "flat vector art",
    "digital fantasy art",
]


def drawing_scores(images: np.ndarray, sentences: np.ndarray) -> np.ndarray:
    """Return how much each image looks like a drawing, from 0 to 1.

    Both inputs come from CLIP. The sentences are PHOTO followed by DRAWING.
    """
    match = 100 * images @ sentences.T
    match = np.exp(match - match.max(axis=1, keepdims=True))
    return match[:, len(PHOTO) :].sum(axis=1) / match.sum(axis=1)
