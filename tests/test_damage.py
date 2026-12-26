import random

import numpy as np
import pytest
from PIL import Image

from src.data import damage


@pytest.fixture
def photo():
    pixels = np.random.default_rng(0).integers(0, 256, (64, 80, 3), dtype=np.uint8)
    return Image.fromarray(pixels)


@pytest.mark.parametrize(
    "change",
    [
        lambda image: damage.resize(image, 0.5),
        lambda image: damage.blur(image, 1.0),
        lambda image: damage.add_noise(image, 5, seed=1),
        lambda image: damage.compress(image, 60),
        damage.damage_for_checking,
    ],
)
def test_damage_changes_the_pixels_but_not_the_form(photo, change):
    result = change(photo)
    assert (result.size, result.mode) == (photo.size, "RGB")
    assert not np.array_equal(np.asarray(result), np.asarray(photo))


def test_random_damage_can_be_repeated(photo):
    first, second = (damage.damage_randomly(photo, random.Random(7)) for _ in range(2))
    assert np.array_equal(np.asarray(first), np.asarray(second))


def test_every_training_image_is_damaged_in_another_way(photo):
    results = {damage.damage_randomly(photo, random.Random(n)).tobytes() for n in range(20)}
    assert len(results | {photo.tobytes()}) == 21


def test_checking_damage_is_always_the_same(photo):
    first, second = damage.damage_for_checking(photo), damage.damage_for_checking(photo)
    assert np.array_equal(np.asarray(first), np.asarray(second))
