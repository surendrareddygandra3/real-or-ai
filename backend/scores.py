"""The real scores of our tests, for the page "How it works"."""

import csv
from functools import cache

from fastapi import APIRouter
from pydantic import BaseModel, Field

from src.common.config import RESULTS_DIR
from src.light.main_answer import BEST_MODEL, SURE

router = APIRouter(prefix="/api", tags=["How it works"])


class ModelScore(BaseModel):
    """How good one model was in one test."""

    f1: float = Field(description="From 0 to 100. About 50 is guessing")
    f1_low: float = Field(description="With other images of the same kind: at least this")
    f1_high: float = Field(description="And at most this, in 95 of 100 cases")
    ai_found: float = Field(description="Percent of the AI images that it noticed")
    real_wrongly_called_ai: float = Field(description="Percent of the real photos")


class AppScore(BaseModel):
    """How often the main answer was right, in percent of all images of one test."""

    right: float
    not_sure: float
    wrong: float
    right_when_answered: float = Field(description="Without the images with the answer not sure")


class TestScore(BaseModel):
    """The scores of one test."""

    test: str
    images: int
    cnn: ModelScore
    hybrid: ModelScore
    app: AppScore


class Scores(BaseModel):
    """All tests of the models that are in the app now."""

    best_model: str
    sure_from: float = Field(description="Below this confidence the app says not sure")
    tests: list[TestScore]


@cache
def read_scores() -> Scores:
    """Read the scores from the tables of Phase 5."""
    tables = {}
    for name in ("proof-scores", "proof-app-answers"):
        with (RESULTS_DIR / f"{name}.csv").open(encoding="utf-8", newline="") as file:
            tables[name] = list(csv.DictReader(file))
    models = {(row["test"], row["model"]): row for row in tables["proof-scores"]}
    tests = []
    for app in tables["proof-app-answers"]:
        if app["app"] != "new":  # "old" is the app before the second round
            continue
        name = app["test"]
        scores = {
            kind: ModelScore(
                f1=models[name, kind]["new_f1"],
                f1_low=models[name, kind]["new_low"],
                f1_high=models[name, kind]["new_high"],
                ai_found=models[name, kind]["new_ai_found"],
                real_wrongly_called_ai=models[name, kind]["new_real_wrongly_called_ai"],
            )
            for kind in ("cnn", "hybrid")
        }
        answers = AppScore(
            right=app["Right"],
            not_sure=app["Not sure"],
            wrong=app["Wrong"],
            right_when_answered=app["right_when_answered"],
        )
        images = models[name, "cnn"]["images"]
        tests.append(TestScore(test=name, images=images, app=answers, **scores))
    return Scores(best_model=BEST_MODEL, sure_from=SURE, tests=tests)


@router.get("/scores", summary="The real scores of our tests")
def show_scores() -> Scores:
    """Return the scores of all tests. Everybody may see them, also without an account."""
    return read_scores()
