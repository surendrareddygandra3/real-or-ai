"""Sort phone photos into the types of the real-life set, without using our models."""

import random
from collections import Counter, defaultdict
from collections.abc import Container

import numpy as np

# Sentences for CLIP. Dark and blurry photos are found with numbers instead
SENTENCES = {
    "01-home": ["a photo of a room in a home", "a photo of furniture", "a photo of a kitchen"],
    "02-plain": ["a photo of a plain wall", "a photo of a floor", "a photo of an empty sky"],
    "03-streets": ["a photo of a street", "a photo of a building", "a photo of a house"],
    "04-food": ["a photo of food on a plate", "a photo of a drink", "a photo of fruit"],
    "05-nature-pets": ["a photo of an animal", "a photo of plants", "a photo of a landscape"],
    "06-selfies": ["a selfie", "a photo of a person", "a photo of a group of people"],
    "07-objects": ["a close photo of an object", "a photo of a tool", "a photo of a device"],
    "10-random": ["a photo of a vehicle", "a photo of an event", "a photo of a sign"],
}
NOT_PHOTOS = ["a scanned document", "a screenshot", "a page of a book", "a map", "a drawing"]
DARK = 50  # brightness, from 0 to 255
BLURRY = 40  # sharpness. Most photos have several hundred


def find_type(match: np.ndarray, numbers: dict[str, float]) -> str | None:
    """Return the type of a photo, or None when it looks like a scan or a screenshot.

    The matches come from CLIP: one for each sentence, NOT_PHOTOS last.
    """
    places = [name for name, sentences in SENTENCES.items() for _ in sentences]
    best = int(match.argmax())
    if best >= len(places):
        return None
    if numbers["brightness"] < DARK:
        return "08-dark"
    if numbers["sharpness"] < BLURRY:
        return "09-blurry"
    return places[best]


def choose_evenly(
    photos: list[dict[str, str]],
    wanted: int,
    most_from_one: int,
    chooser: random.Random,
    left_out: Container[str] = (),
) -> list[dict[str, str]]:
    """Choose photos by chance, with the same number of each type as far as possible.

    Photos in left_out are skipped after the shuffle, so that the other choices stay the same.
    """
    types = defaultdict(list)
    for photo in chooser.sample(photos, len(photos)):
        if photo.get("file_name") not in left_out:
            types[photo["type"]].append(photo)
    chosen: list[dict[str, str]] = []
    accounts: Counter = Counter()
    while len(chosen) < wanted and any(types.values()):
        for name in sorted(types):
            while types[name]:
                photo = types[name].pop()
                if accounts[photo["account"]] < most_from_one:
                    accounts[photo["account"]] += 1
                    chosen.append(photo)
                    break
            if len(chosen) == wanted:
                break
    return chosen
