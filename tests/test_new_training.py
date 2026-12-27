import random
from collections import Counter

from src.data.new_training import choose_photos, choose_some, remove_copies, split_rows


def make(count, **values):
    return [{"file_name": str(n), "type": "03-streets"} | values for n in range(count)]


def test_copies_of_older_and_earlier_pictures_are_left_out():
    rows = [{"fingerprint": code} for code in ("ff00", "ff01", "000000ffffff", "abcdef123456")]
    good = remove_copies(rows, [0xABCDEF123456])
    assert [row["fingerprint"] for row in good] == ["ff00", "000000ffffff"]


def test_people_have_a_limit():
    rows = make(50, type="06-selfies") + make(50)
    chosen = choose_some(rows, 40, 5, random.Random(1))
    assert len(chosen) == 40
    assert Counter(row["type"] for row in chosen)["06-selfies"] <= 5


def test_rare_photos_come_first():
    rows = make(100) + [{"file_name": f"dark {n}", "type": "08-dark"} for n in range(10)]
    chosen = choose_photos(rows, 30, {"08-dark": 20}, random.Random(1))
    assert len(chosen) == 30
    assert sum(row["type"] == "08-dark" for row in chosen) == 10


def test_one_photographer_is_in_one_part():
    rows = [{"source_or_tool": "phone", "group": f"person {n % 40}"} for n in range(400)]
    rows += [{"source_or_tool": "tool", "group": f"image {n}"} for n in range(100)]
    parts = split_rows(rows, random.Random(1))
    counts = Counter((row["source_or_tool"], parts[row["group"]]) for row in rows)
    assert counts["tool", "validation"] == 15
    assert counts["phone", "validation"] == 60
