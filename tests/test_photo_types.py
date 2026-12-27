import random
from collections import Counter

import numpy as np

from src.data.commons import read_photo
from src.data.photo_types import NOT_PHOTOS, SENTENCES, choose_evenly, find_type

COUNT = sum(len(lines) for lines in SENTENCES.values()) + len(NOT_PHOTOS)
NORMAL = {"brightness": 120, "sharpness": 500}


def match(place):
    values = np.zeros(COUNT)
    values[place] = 1
    return values


def test_types_come_from_sentences_and_numbers():
    assert find_type(match(0), NORMAL) == "01-home"
    assert find_type(match(COUNT - 1), NORMAL) is None
    assert find_type(match(0), NORMAL | {"brightness": 20}) == "08-dark"
    assert find_type(match(0), NORMAL | {"sharpness": 5}) == "09-blurry"


def test_choice_is_even_and_limits_each_photographer():
    photos = [
        {"type": kind, "account": f"{kind}-{number // 5}"}
        for kind, count in (("a", 100), ("b", 100), ("c", 6))
        for number in range(count)
    ]
    chosen = choose_evenly(photos, 40, 2, random.Random(1))
    assert Counter(photo["type"] for photo in chosen) == {"a": 19, "b": 18, "c": 3}
    assert max(Counter(photo["account"] for photo in chosen).values()) == 2


def test_leaving_out_one_photo_keeps_the_other_choices():
    photos = [
        {"type": "ab"[number % 2], "account": str(number), "file_name": f"{number}.jpg"}
        for number in range(60)
    ]
    first = choose_evenly(photos, 20, 2, random.Random(1))
    bad = first[5]["file_name"]
    second = choose_evenly(photos, 20, 2, random.Random(1), {bad})
    kept = {photo["file_name"] for photo in first} & {photo["file_name"] for photo in second}
    assert len(second) == 20
    assert len(kept) == 19
    assert bad not in kept


def page(**changes):
    camera = {"Make": "Google", "Model": "Pixel 7", "DateTimeOriginal": "2023:05:01 10:00:00"}
    info = {
        "mime": "image/jpeg",
        "width": 4000,
        "height": 3000,
        "user": "someone",
        "url": "u",
        "descriptionurl": "d",
        "extmetadata": {"LicenseShortName": {"value": changes.pop("licence", "CC BY 4.0")}},
    }
    camera |= changes
    info["commonmetadata"] = [{"name": n, "value": v} for n, v in camera.items()]
    return {"title": "File:A street.jpg", "imageinfo": [info]}


def test_only_free_new_unedited_phone_photos_are_used():
    assert read_photo(page())["phone"] == "Google Pixel 7"
    assert read_photo(page(Software="HDR+ 1.0")) is not None
    assert read_photo(page(Software="Adobe Photoshop 25")) is None
    assert read_photo(page(DateTimeOriginal="2014:01:01 10:00:00")) is None
    assert read_photo(page(licence="Fair use")) is None
