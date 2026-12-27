"""Clean, choose, split and prepare the new training images of the second round.

Every image is measured once, and the numbers are kept for the next run.
Run from the project folder: python -m scripts.prepare_new_training
"""

import argparse
import csv
import json
import random
import shutil
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import open_clip
import torch

from src.common.config import (
    MEASUREMENTS_FILE,
    NEW_EXAM_DIR,
    NEW_TRAINING_DIR,
    NEW_TRAINING_FILE,
    PHONE_LIST_FILE,
    REAL_LIFE_DIR,
    SEED,
    SMALL_SIZE,
)
from src.common.logger import get_logger, setup_logging
from src.data.drawings import DRAWING, MODEL, PHOTO, drawing_scores
from src.data.new_training import choose_photos, choose_some, remove_copies, split_rows
from src.data.phone_files import photo_name
from src.data.photo import load_image, make_square
from src.data.photo_types import NOT_PHOTOS, SENTENCES, find_type
from src.data.prepare import fingerprint, save_image
from src.data.quality import find_reason, measure
from src.data.real_life import SHARED, list_files, read_fingerprint

logger = get_logger("scripts.prepare_new_training")

MEASURED_FILE = NEW_TRAINING_DIR / "measured.json"
PREPARED = NEW_TRAINING_DIR / "prepared"
PHONE = "Phone photo"
PHOTOS = 2400
NIGHT = 70  # average brightness of a normal night photo, or less (0 to 255)
DRAWING_LIMIT = 0.5  # chance of being a drawing, for ready-made AI images
LEAST = {"08-dark": 400, "02-plain": 400}  # rare types that are taken first
# Folder, name of the tool, images, most images of people, link, licence
COLLECTIONS = [
    (
        "ai-ready/z-image-turbo",
        "Z-Image-Turbo",
        300,
        30,
        "https://huggingface.co/datasets/lrzjason/ZImageTurboGen",
        "Apache 2.0",
    ),
    (
        "ai-ready/flux2-klein",
        "FLUX.2 klein",
        950,
        190,
        "https://huggingface.co/datasets/agentlans/FLUX.2-klein-4B-stock-photos",
        "CC0",
    ),
    (
        "ai-ready/qwen-image-2.1",
        "Qwen-Image 2.1",
        450,
        50,
        "https://huggingface.co/datasets/webshart/qwen-image-2.1-generated-images",
        "Qwen research",
    ),
    (
        "snapshots/z-image-turbo",
        "Z-Image-Turbo snapshot",
        240,
        None,
        "docs/prompts-training.md",
        "Own image",
    ),
    (
        "snapshots/flux2-klein",
        "FLUX.2 klein snapshot",
        560,
        None,
        "docs/prompts-training.md",
        "Own image",
    ),
]
COLUMNS = ["file_name", "label", "source_or_tool", "group", "split"]
MORE_COLUMNS = ["type", "link", "photographer", "licence", "phone", "year"]
# Snapshots left out after looking at them. A phone frame, camera buttons or a border
# around the picture would teach the models a wrong sign of AI.
WITH_FRAME = """
z-image-turbo-01-home-10 z-image-turbo-01-home-39 z-image-turbo-01-home-60
z-image-turbo-01-home-68 z-image-turbo-01-home-8 z-image-turbo-01-home-9
z-image-turbo-02-plain-39 z-image-turbo-02-plain-60 z-image-turbo-03-streets-10
z-image-turbo-03-streets-40 z-image-turbo-03-streets-8 z-image-turbo-04-food-30
z-image-turbo-05-nature-pets-10 z-image-turbo-05-nature-pets-30 z-image-turbo-05-nature-pets-49
z-image-turbo-06-selfies-50 z-image-turbo-06-selfies-70 z-image-turbo-08-dark-129
z-image-turbo-08-dark-18 z-image-turbo-08-dark-188 z-image-turbo-08-dark-198
z-image-turbo-08-dark-210 z-image-turbo-08-dark-220 z-image-turbo-08-dark-230
z-image-turbo-08-dark-239 z-image-turbo-08-dark-59 z-image-turbo-08-dark-60
z-image-turbo-09-blurry-18 z-image-turbo-09-blurry-19 flux2-klein-01-home-52
flux2-klein-01-home-65 flux2-klein-02-plain-45 flux2-klein-02-plain-53 flux2-klein-02-plain-65
flux2-klein-03-streets-41 flux2-klein-03-streets-5 flux2-klein-03-streets-51
flux2-klein-07-objects-1 flux2-klein-08-dark-135 flux2-klein-08-dark-145 flux2-klein-08-dark-155
flux2-klein-08-dark-191 flux2-klein-08-dark-194 flux2-klein-08-dark-195 flux2-klein-08-dark-202
flux2-klein-08-dark-254 flux2-klein-08-dark-32 flux2-klein-08-dark-35 flux2-klein-08-dark-6
flux2-klein-08-dark-91 flux2-klein-08-dark-92 flux2-klein-09-blurry-27 flux2-klein-10-random-7
""".split()
# These look like drawings, not like photos
DRAWN = """
z-image-turbo-09-blurry-8 flux2-klein-05-nature-pets-44 flux2-klein-07-objects-7
flux2-klein-08-dark-154 flux2-klein-08-dark-233 flux2-klein-10-random-12
flux2-klein-10-random-27
""".split()
# Phone photos that show only a painting
PAINTINGS = ["11fe670fc0", "373095d69e", "167efa5e8f"]
LEFT_OUT = {f"ai/snapshot-{name}.jpg" for name in WITH_FRAME + DRAWN}
LEFT_OUT |= {f"real/phone-{name}.jpg" for name in PAINTINGS}


def measure_all(names: list[str]) -> dict[str, dict]:
    """Measure every image that has no numbers yet, and look at it with CLIP."""
    done = json.loads(MEASURED_FILE.read_text(encoding="utf-8")) if MEASURED_FILE.exists() else {}
    todo = [name for name in names if name not in done]
    if not todo:
        return done
    model, _, transform = open_clip.create_model_and_transforms(MODEL)
    model.eval()
    read = open_clip.get_tokenizer(MODEL)
    lines = [line for part in SENTENCES.values() for line in part] + NOT_PHOTOS
    with torch.inference_mode():
        types = model.encode_text(read(lines), normalize=True).numpy()
        drawing = model.encode_text(read(PHOTO + DRAWING), normalize=True).numpy()

    def look(name: str) -> tuple[dict, torch.Tensor | None]:
        try:
            image = load_image(NEW_TRAINING_DIR / name)
            square = make_square(image, SMALL_SIZE)
        except (OSError, ValueError) as error:
            return {"problem": str(error)}, None
        numbers = {key: round(value, 2) for key, value in measure(square).items()}
        return {"problem": "", "fingerprint": f"{fingerprint(square):016x}"} | numbers, transform(
            image
        )

    with ThreadPoolExecutor(3) as pool:
        for start in range(0, len(todo), 32):
            part = todo[start : start + 32]
            results = list(pool.map(look, part))
            good = [n for n, (_, view) in enumerate(results) if view is not None]
            if good:
                with torch.inference_mode():
                    views = torch.stack([results[n][1] for n in good])
                    seen = model.encode_image(views, normalize=True).numpy()
                for place, view in zip(good, seen, strict=True):
                    numbers = results[place][0]
                    numbers["type"] = find_type(types @ view, numbers) or "scan"
                    numbers["drawing"] = float(drawing_scores(view[None], drawing)[0].round(3))
            done |= {name: numbers for name, (numbers, _) in zip(part, results, strict=True)}
            if start % 320 == 0:
                logger.info("[5B.3] Measured %d of %d images", start + len(part), len(todo))
                MEASURED_FILE.write_text(json.dumps(done), encoding="utf-8")
    MEASURED_FILE.write_text(json.dumps(done), encoding="utf-8")
    return done


def read_older() -> list[int]:
    """Return the fingerprints of the images of round 1 and of both exams."""
    with MEASUREMENTS_FILE.open(encoding="utf-8", newline="") as file:
        older = [int(row["fingerprint"], 16) for row in csv.DictReader(file) if row["fingerprint"]]
    for folder in (REAL_LIFE_DIR, NEW_EXAM_DIR / "phone", NEW_EXAM_DIR / "ai"):
        files = [path for path in list_files(folder) if SHARED not in path.parts]
        with ThreadPoolExecutor(3) as pool:
            codes = pool.map(lambda path: read_fingerprint(path)[0], files)
        older += [code for code in codes if code is not None]
    return older


def read_candidates() -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Return the phone photos and the AI images that are on this computer."""
    with PHONE_LIST_FILE.open(encoding="utf-8", newline="") as file:
        rows = [row for row in csv.DictReader(file) if row["part"] == "training"]
    photos = [
        row
        | {
            "file": f"spare/{photo_name(row['page'])}",
            "file_name": f"real/phone-{photo_name(row['page'])}",
            "label": "real",
            "source_or_tool": PHONE,
            "group": f"photographer {row['account']}",
            "link": row["page"],
        }
        for row in rows
        if (NEW_TRAINING_DIR / "spare" / photo_name(row["page"])).exists()
    ]
    images = []
    for folder, tool, _, _, link, licence in COLLECTIONS:
        kind = "snapshot" if folder.startswith("snapshots") else "ready"
        for path in list_files(NEW_TRAINING_DIR / folder):
            name = f"{kind}-{path.parent.name}-{path.stem}"
            images.append(
                {
                    "file": f"{folder}/{path.name}",
                    "file_name": f"ai/{name}.jpg",
                    "label": "ai",
                    "source_or_tool": tool,
                    "group": name,
                    "link": link,
                    "licence": licence,
                }
            )
    return photos, images


def is_good(row: dict[str, str], numbers: dict) -> bool:
    """Tell if an image can be used. Dark and plain photos are normal for a phone."""
    if numbers["problem"] or row["file_name"] in LEFT_OUT:
        return False
    if row["file"].startswith("snapshots"):
        return True  # they come from our own prompts, which ask for photos only
    if numbers["type"] == "scan":  # or a document, a map or a logo
        return False
    if row["label"] == "ai":
        if numbers["drawing"] > DRAWING_LIMIT:
            return False
        values = {key: str(value) for key, value in numbers.items()}
        values["frame"] = str(int(numbers["frame"]))
        return find_reason(values, numbers["drawing"]) is None
    return True


def main() -> int:
    """Measure everything, and then write the chosen images and their list."""
    parser = argparse.ArgumentParser(description="Prepare the new training images")
    parser.add_argument("--only-measure", action="store_true")
    options = parser.parse_args()
    setup_logging("prepare_new_training")
    photos, images = read_candidates()
    numbers = measure_all([row["file"] for row in photos + images])
    if options.only_measure:
        return 0

    good = [row for row in photos + images if is_good(row, numbers[row["file"]])]
    for row in good:
        row |= {key: str(numbers[row["file"]][key]) for key in ("fingerprint", "type")}
        if numbers[row["file"]]["brightness"] < NIGHT:
            row["type"] = "08-dark"
    single = remove_copies(good, read_older())
    logger.info(
        "[5B.3] %d images, %d good, %d without copies",
        len(photos) + len(images),
        len(good),
        len(single),
    )
    chooser = random.Random(SEED)
    chosen = choose_photos([r for r in single if r["label"] == "real"], PHOTOS, LEAST, chooser)
    for _, tool, wanted, most_people, _, _ in COLLECTIONS:
        rows = [row for row in single if row["source_or_tool"] == tool]
        chosen += choose_some(rows, wanted, most_people, chooser)
    parts = split_rows(chosen, chooser)
    for row in chosen:
        row["split"] = parts[row["group"]]
    chosen.sort(key=lambda row: row["file_name"])

    shutil.rmtree(PREPARED, ignore_errors=True)  # made by an earlier run of this script
    for label in ("real", "ai"):
        (PREPARED / label).mkdir(parents=True)

    def prepare(row: dict[str, str]) -> None:
        save_image(
            make_square(load_image(NEW_TRAINING_DIR / row["file"])), PREPARED / row["file_name"]
        )

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(prepare, chosen))
    for path, columns in (
        (PREPARED / "images.csv", COLUMNS),
        (NEW_TRAINING_FILE, COLUMNS + MORE_COLUMNS),
    ):
        with path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(
                file, columns, restval="", extrasaction="ignore", lineterminator="\n"
            )
            writer.writeheader()
            writer.writerows(chosen)
    counts = Counter((row["split"], row["source_or_tool"]) for row in chosen)
    for (split, tool), count in sorted(counts.items()):
        logger.info("[5B.3] %-10s | %-24s | %d", split, tool, count)
    for label in ("real", "ai"):
        kinds = Counter(row["type"] for row in chosen if row["label"] == label)
        logger.info("[5B.3] %s types: %s", label, dict(sorted(kinds.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
