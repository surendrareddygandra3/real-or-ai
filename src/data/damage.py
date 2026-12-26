"""Damage images in the way that chat apps, screenshots and bad cameras do.

Real and AI images get the same kinds of damage, so damage never gives the answer away.
"""

import random
from io import BytesIO

import numpy as np
from PIL import Image, ImageFilter

# How often each kind of damage is used in training. Every image is resized, because the real
# photos of the collections were enlarged before we got them. Their finest details are weaker,
# and without this step a model would learn "fine details = AI"
CHANCES = {"resize": 1.0, "blur": 0.2, "noise": 0.15, "compress": 0.9}


def resize(image: Image.Image, scale: float) -> Image.Image:
    """Make the image smaller and then bigger again, which loses small details."""
    small = (max(1, round(image.width * scale)), max(1, round(image.height * scale)))
    return image.resize(small, Image.Resampling.BILINEAR).resize(
        image.size, Image.Resampling.BICUBIC
    )


def blur(image: Image.Image, radius: float) -> Image.Image:
    """Make the image less sharp."""
    return image.filter(ImageFilter.GaussianBlur(radius))


def add_noise(image: Image.Image, strength: float, seed: int) -> Image.Image:
    """Add grain, like a photo taken in the dark."""
    pixels = np.asarray(image, dtype=np.float32)
    grain = np.random.default_rng(seed).standard_normal(pixels.shape, dtype=np.float32)
    return Image.fromarray((pixels + strength * grain).clip(0, 255).round().astype(np.uint8))


def compress(image: Image.Image, quality: int) -> Image.Image:
    """Save the image as a smaller JPG, like a chat app does, and open it again."""
    file = BytesIO()
    image.save(file, "JPEG", quality=quality)
    with Image.open(file) as smaller:
        return smaller.convert("RGB")


def damage_randomly(image: Image.Image, chooser: random.Random | None = None) -> Image.Image:
    """Return the image with random damage. Used only in training."""
    chooser = chooser or random
    if chooser.random() < CHANCES["resize"]:
        image = resize(image, chooser.uniform(0.5, 1.0))
    if chooser.random() < CHANCES["blur"]:
        image = blur(image, chooser.uniform(0.3, 1.5))
    if chooser.random() < CHANCES["noise"]:
        image = add_noise(image, chooser.uniform(2, 10), chooser.getrandbits(32))
    # Last, because apps compress a photo after everything else
    if chooser.random() < CHANCES["compress"]:
        image = compress(image, chooser.randint(40, 98))
    return image


def damage_for_checking(image: Image.Image) -> Image.Image:
    """Return the image with fixed damage: always the same, so that scores can be compared."""
    return compress(blur(image, 0.7), 75)
