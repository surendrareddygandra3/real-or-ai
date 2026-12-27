"""Make the tables, graphs and examples of docs/test-proof.md from the saved scores.

Run from the project folder: python -m scripts.make_proof
"""

import sys

import matplotlib

matplotlib.use("Agg")  # only saves files, opens no window

import matplotlib.pyplot as plt
import numpy as np

from scripts import report_final_tests as first
from scripts import report_new_exam as second
from scripts.make_training_charts import COLOURS, GRID, NAMES, SOFT_TEXT, TEXT
from src.common.config import DOCS_IMAGES_DIR, NEW_EXAM_DIR, NEW_EXAM_FILE, PREPARED_FILE
from src.common.config import RESULTS_DIR as RESULTS
from src.common.logger import get_logger, setup_logging
from src.data.prepare import load_image, make_square
from src.evaluation.scores import f1_and_repeats, middle_range

logger = get_logger("scripts.make_proof")

# Name of the test, files with its scores, and which copies: 0 = as it is, 1 = damaged
TESTS = {
    "Clean images": (["test-scores.csv", "test-scores-second-use.csv"], "0"),
    "Damaged images": (["test-scores.csv", "test-scores-second-use.csv"], "1"),
    "Hidden tool": (["hidden-scores.csv", "hidden-scores-second-use.csv"], "0"),
    "First real-life set": (["real-life-scores-second-use.csv"], "0"),
    "First real-life set, compressed": (["real-life-scores-second-use.csv"], "1"),
    "New exam": (["new-exam-scores.csv"], "0"),
    "New exam, compressed": (["new-exam-scores.csv"], "1"),
}
EXAM = "New exam"
OLD_NAMES = {"cnn-43": "old-cnn", "hybrid-43": "old-hybrid"}  # the app models of the first round
KINDS = ("cnn", "hybrid")
OLD_COLOUR = "#8a8a8a"
ANSWERS = {"Right": "#2a78d6", "Not sure": "#d9d9d9", "Wrong": "#c22f4e"}

# Both new models are wrong here. Real photos only with a licence that allows showing them
EXAMPLES = {
    "Real photos": [
        "phone/01-home/7e9b63849f.jpg",
        "phone/05-nature-pets/c7620b1d75.jpg",
        "phone/07-objects/39bccd58b8.jpg",
    ],
    "AI images": [
        "ai/ernie-image-turbo/02-plain-3.png",
        "ai/ernie-image-turbo/05-nature-pets-4.png",
        "ai/ernie-image-turbo/10-random-10.png",
    ],
}


def join_scores(tables: list[list[dict[str, str]]], copies: str) -> list[dict[str, str]]:
    """Return one row for each image, with the scores of the old and the new models."""
    images: dict[str, dict[str, str]] = {}
    for table in tables:
        for row in (row for row in table if row["damaged"] == copies):
            row = {OLD_NAMES.get(column, column): value for column, value in row.items()}
            images.setdefault(row["file_name"], {}).update(row)
    needed = [f"{age}-{kind}" for age in ("old", "new") for kind in KINDS]
    for name, row in images.items():
        if missing := [model for model in needed if model not in row]:
            raise ValueError(f"{name} has no score of {missing}")
    return list(images.values())


def scores_of(rows: list[dict[str, str]], model: str) -> np.ndarray:
    """Return the scores of one model. Above 0 means AI."""
    return np.array([float(row[model]) for row in rows])


def score_lines(test: str, rows: list[dict[str, str]], scenes: list[str]) -> list[dict]:
    """Return one line for each kind of model: old, new, and how much it changed."""
    is_ai = np.array([row["label"] == "1" for row in rows])
    lines = []
    for kind in KINDS:
        line, repeats = {"test": test, "model": kind, "images": len(rows)}, {}
        for age in ("old", "new"):
            says_ai = scores_of(rows, f"{age}-{kind}") > 0
            f1, repeats[age] = f1_and_repeats(says_ai, is_ai, scenes)
            low, high = middle_range(repeats[age])
            line |= {f"{age}_f1": f"{f1:.1f}", f"{age}_low": f"{low:.1f}"}
            line |= {f"{age}_high": f"{high:.1f}"}
            line[f"{age}_ai_found"] = f"{first.percent(says_ai[is_ai]):.1f}"
            line[f"{age}_real_wrongly_called_ai"] = f"{first.percent(says_ai[~is_ai]):.1f}"
            line[f"{age}_exact"] = f1
        low, high = middle_range(repeats["new"] - repeats["old"])
        line["change"] = f"{line.pop('new_exact') - line.pop('old_exact'):+.1f}"
        lines.append(line | {"change_low": f"{low:+.1f}", "change_high": f"{high:+.1f}"})
    return lines


def app_line(test: str, age: str, rows: list[dict], temperatures: dict[str, float]) -> dict:
    """Return how many of 100 images get a right answer, a wrong one, or "Not sure"."""
    best, other = (
        1 / (1 + np.exp(-scores_of(rows, f"{age}-{kind}") / temperatures[f"{age}-{kind}"]))
        for kind in (second.BEST, second.OTHER)
    )
    answer = first.app_answer(best, other)
    truth = np.array([int(row["label"]) for row in rows])
    given = answer >= 0
    return {
        "test": test,
        "app": age,
        "Right": f"{first.percent(answer == truth):.1f}",
        "Not sure": f"{first.percent(~given):.1f}",
        "Wrong": f"{first.percent(given & (answer != truth)):.1f}",
        "right_when_answered": f"{first.percent(answer[given] == truth[given]):.1f}",
    }


def find_mistakes(test: str, rows: list[dict], sources: list[str], temperatures: dict) -> list:
    """Return every image that at least one new model got wrong."""
    mistakes = []
    for row, source in zip(rows, sources, strict=True):
        chances = [
            1 / (1 + np.exp(-float(row[f"new-{kind}"]) / temperatures[f"new-{kind}"]))
            for kind in KINDS
        ]
        wrong = [(chance > 0.5) != (row["label"] == "1") for chance in chances]
        if any(wrong):
            line = {"test": test, "file_name": row["file_name"]}
            line |= {"truth": "ai" if row["label"] == "1" else "real", "source": source}
            line["wrong"] = "both" if all(wrong) else KINDS[wrong.index(True)]
            line |= {f"{k}_ai_chance": f"{c:.2f}" for k, c in zip(KINDS, chances, strict=True)}
            mistakes.append(line)
    return mistakes


def clean(axis) -> None:
    """Remove the lines that are not needed."""
    axis.spines[:].set_visible(False)
    axis.tick_params(length=0, labelsize=9.5, colors=TEXT)
    axis.set_axisbelow(True)


def draw_changes(axis, names: list[str], old: list[float], new: list[float], colour: str) -> None:
    """Draw one line for each name, from the old score to the new one."""
    places = np.arange(len(names))[::-1]
    axis.hlines(places, old, new, color=colour, linewidth=2, alpha=0.45)
    for values, others, dot, label in (
        (old, new, OLD_COLOUR, "Old model"),
        (new, old, colour, "New model"),
    ):
        axis.scatter(values, places, s=62, color=dot, edgecolor="white", linewidth=1.5, zorder=3)
        axis.scatter([], [], s=62, color=dot, label=label)
        for value, other, place in zip(values, others, places, strict=True):
            left = value < other or (value == other and values is old)
            shift, side = (-7, "right") if left else (7, "left")
            axis.annotate(
                f"{value:.1f}",
                (value, place),
                (shift, 0),
                textcoords="offset points",
                ha=side,
                va="center",
                fontsize=9,
                color=TEXT,
            )
    axis.set_yticks(places, names)
    axis.set_ylim(-0.6, len(names) - 0.4)
    axis.grid(axis="x", color=GRID, linewidth=0.8)
    clean(axis)


def chart_scores(lines: list[dict]):
    """Chart of the F1 score in every test, old and new, with one part for each model."""
    figure, axes = plt.subplots(1, 2, figsize=(9.6, 4.2), sharey=True)
    for axis, kind in zip(axes, KINDS, strict=True):
        mine = [line for line in lines if line["model"] == kind]
        old, new = ([float(line[f"{age}_f1"]) for line in mine] for age in ("old", "new"))
        draw_changes(axis, [line["test"] for line in mine], old, new, COLOURS[kind])
        axis.set_xlim(58, 102)
        axis.set_xlabel("F1 score", fontsize=9, color=SOFT_TEXT)
        axis.set_title(NAMES[kind], loc="left", fontsize=11, fontweight="bold", color=TEXT, pad=26)
        axis.legend(
            loc="lower left",
            bbox_to_anchor=(-0.02, 0.98),
            ncols=2,
            frameon=False,
            fontsize=9,
            labelcolor=TEXT,
            handletextpad=0.2,
            columnspacing=1.2,
        )
    return figure


def chart_sources(rows: list[dict[str, str]]):
    """Chart of how many images of each tool the best model gets right, old and new."""
    names = {
        "phone photos": "Real phone photos",
        "ernie-image-turbo": "ERNIE-Image-Turbo",
        "seedream-4.5": "Seedream 4.5",
        "krea-2-turbo": "Krea 2 Turbo",
    }
    values = {
        age: next(
            row for row in rows if row["images"] == "as they are" and row["model"] == f"{age}-cnn"
        )
        for age in ("old", "new")
    }
    old, new = ([float(values[age][f"right {name}"]) for name in names] for age in ("old", "new"))
    figure, axis = plt.subplots(figsize=(7.6, 2.9))
    draw_changes(axis, list(names.values()), old, new, COLOURS["cnn"])
    axis.set_xlim(30, 100)
    axis.set_xlabel("Right answers of Model 1 (%)", fontsize=9, color=SOFT_TEXT)
    axis.legend(
        loc="lower left",
        bbox_to_anchor=(-0.02, 0.98),
        ncols=2,
        frameon=False,
        fontsize=9,
        labelcolor=TEXT,
    )
    return figure


def chart_app(answers: list[dict]):
    """Chart of what the app would say about 100 images of the new exam."""
    figure, axis = plt.subplots(figsize=(7.6, 2.3))
    lines = {line["app"]: line for line in answers if line["test"] == EXAM}
    for place, age in ((1, "old"), (0, "new")):
        start = 0.0
        for name, colour in ANSWERS.items():
            size = float(lines[age][name])
            axis.barh(place, size, left=start, height=0.52, color=colour, edgecolor="white")
            ink = TEXT if name == "Not sure" else "white"
            axis.text(start + size / 2, place, f"{size:.0f}", ha="center", va="center", color=ink)
            start += size
    for name, colour in ANSWERS.items():
        axis.scatter([], [], s=62, marker="s", color=colour, label=name)
    axis.set_yticks([1, 0], ["Old models", "New models"])
    axis.set_xlim(0, 100)
    axis.set_xlabel("Of 100 images", fontsize=9, color=SOFT_TEXT)
    axis.legend(
        loc="lower left",
        bbox_to_anchor=(-0.02, 0.98),
        ncols=3,
        frameon=False,
        fontsize=9,
        labelcolor=TEXT,
    )
    clean(axis)
    return figure


def picture_mistakes(mistakes: list[dict]):
    """Picture with real photos called AI above, and AI images called real below."""
    chances = {
        line["file_name"]: [float(line[f"{kind}_ai_chance"]) for kind in KINDS]
        for line in mistakes
        if line["test"] == EXAM and line["wrong"] == "both"
    }
    figure, axes = plt.subplots(2, 3, figsize=(7.6, 5.6))
    for line, (title, names) in zip(axes, EXAMPLES.items(), strict=True):
        for axis, name in zip(line, names, strict=True):
            axis.imshow(make_square(load_image(NEW_EXAM_DIR / name)))
            axis.set_xticks([])
            axis.set_yticks([])
            axis.spines[:].set_visible(False)
            one, two = (f"{chance:.0%}" for chance in chances[name])
            axis.set_xlabel(f"AI chance: {one} and {two}", fontsize=9.5, color=TEXT)
        line[0].set_ylabel(title, fontsize=10.5, fontweight="bold", color=TEXT)
    return figure


def main() -> int:
    """Make every table and picture of the proof."""
    setup_logging("make_proof")
    prepared = {row["file_name"]: row for row in first.read_rows(PREPARED_FILE)}
    accounts = {row["file_name"]: row["account"] for row in first.read_rows(NEW_EXAM_FILE)}
    temperatures = second.read_temperatures()
    lines, answers, mistakes = [], [], []
    for test, (files, copies) in TESTS.items():
        rows = join_scores([first.read_rows(RESULTS / file) for file in files], copies)
        places = [
            second.scene_and_source(row["file_name"], accounts)
            if test.startswith(EXAM)
            else first.scene_and_source(row["file_name"], prepared)
            for row in rows
        ]
        scenes, sources = (list(part) for part in zip(*places, strict=True))
        lines += score_lines(test, rows, scenes)
        answers += [app_line(test, age, rows, temperatures) for age in ("old", "new")]
        mistakes += find_mistakes(test, rows, sources, temperatures)
        for line in lines[-2:]:
            logger.info("[5.5] %s", " | ".join(f"{k} {v}" for k, v in line.items()))
    first.write_rows(RESULTS / "proof-scores.csv", lines)
    first.write_rows(RESULTS / "proof-app-answers.csv", answers)
    first.write_rows(RESULTS / "mistakes-round-2.csv", mistakes)

    plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]
    pictures = {
        "proof-scores.png": chart_scores(lines),
        "proof-tools.png": chart_sources(first.read_rows(RESULTS / "new-exam-results.csv")),
        "proof-app.png": chart_app(answers),
        "proof-mistakes.jpg": picture_mistakes(mistakes),
    }
    for name, figure in pictures.items():
        figure.tight_layout()
        figure.savefig(DOCS_IMAGES_DIR / name, dpi=170, facecolor="white")
        logger.info("[5.5] Saved docs/images/%s", name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
