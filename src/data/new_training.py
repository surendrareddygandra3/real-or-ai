"""Choose and split the new training images of the second round. Our models are not used."""

import random
from collections import Counter, defaultdict
from collections.abc import Iterable

ALIKE = 6  # different points of two fingerprints, or less: the same picture
VALIDATION_SHARE = 0.15
PEOPLE = "06-selfies"

Rows = list[dict[str, str]]


def remove_copies(rows: Rows, older: Iterable[int]) -> Rows:
    """Leave out pictures that look the same as an older or an earlier picture."""
    seen = list(older)
    good = []
    for row in rows:
        code = int(row["fingerprint"], 16)
        if all((code ^ other).bit_count() > ALIKE for other in seen):
            seen.append(code)
            good.append(row)
    return good


def choose_some(rows: Rows, wanted: int, most_people: int | None, chooser: random.Random) -> Rows:
    """Choose pictures by chance, with a limit for pictures of people.

    One collection shows almost the same young woman again and again. Without the limit, the
    models could learn that people like her are always AI.
    """
    chosen: Rows = []
    people = 0
    for row in chooser.sample(rows, len(rows)):
        if len(chosen) == wanted:
            break
        if row["type"] == PEOPLE and most_people is not None:
            if people == most_people:
                continue
            people += 1
        chosen.append(row)
    return chosen


def choose_photos(rows: Rows, wanted: int, least: dict[str, int], chooser: random.Random) -> Rows:
    """Choose phone photos by chance, but take the rare types first."""
    mixed = chooser.sample(rows, len(rows))
    first = []
    for name, count in least.items():
        first += [row for row in mixed if row["type"] == name][:count]
    names = {row["file_name"] for row in first}
    rest = [row for row in mixed if row["file_name"] not in names]
    return [*first, *rest][:wanted]


def split_rows(rows: Rows, chooser: random.Random) -> dict[str, str]:
    """Return {group: train or validation}. About 15% of each tool goes to validation.

    A group is one photographer or one AI image, and it is always in one part only.
    """
    sizes: dict[str, Counter] = defaultdict(Counter)
    for row in rows:
        sizes[row["source_or_tool"]][row["group"]] += 1
    result = {}
    for _, groups in sorted(sizes.items()):
        names = sorted(groups)
        chooser.shuffle(names)
        wanted = VALIDATION_SHARE * groups.total()
        done = 0
        for name in names:
            result[name] = "validation" if done < wanted else "train"
            done += groups[name]
    return result
