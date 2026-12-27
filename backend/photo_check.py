"""Receive a photo, ask both models, and send back the main answer and both answers."""

import time
from dataclasses import dataclass
from io import BytesIO
from typing import Annotated, Literal

import numpy as np
from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from PIL import Image
from pydantic import BaseModel, Field

from src.common.config import SMALL_SIZE
from src.common.logger import get_logger
from src.data.photo import load_image
from src.light.checker import Answer, prepare_image
from src.light.main_answer import BEST_MODEL, find_main_answer

logger = get_logger(__name__)
router = APIRouter(prefix="/api", tags=["Photo check"])

MODEL_NAMES = {"cnn": "Model 1", "hybrid": "Model 2"}
MOST_MEGABYTES = 10

NOT_A_PHOTO = "This file is not a photo we can read. Choose a JPG or PNG file."
TOO_BIG = f"This photo is larger than {MOST_MEGABYTES} MB. Choose a smaller one."
TOO_SMALL = f"This photo is too small. It needs at least {SMALL_SIZE} x {SMALL_SIZE} pixels."


class ModelAnswer(BaseModel):
    """What one model says about the photo."""

    model: Literal["cnn", "hybrid"]
    name: str = Field(examples=["Model 1"])
    answer: Literal["ai", "real"]
    confidence: float = Field(description="From 0.5 (no idea) to 1 (fully sure)", examples=[0.93])
    best_in_our_tests: bool


class MainResult(BaseModel):
    """The one answer that the user sees first."""

    answer: Literal["ai", "real", "not_sure"]
    confidence: float | None = Field(description="Of the best model. Empty for not_sure")
    reason: str
    tip: str | None


class PhotoCheck(BaseModel):
    """The result of one check."""

    main: MainResult
    answers: list[ModelAnswer]
    milliseconds: int = Field(description="How long the check took")


@dataclass(frozen=True)
class PreparedPhoto:
    """A photo that is ready for the models."""

    pixels: np.ndarray
    size: tuple[int, int]  # width and height of the whole photo
    kilobytes: int


def read_photo(photo: UploadFile) -> PreparedPhoto:
    """Read and prepare the photo of a user. Raises HTTPException for a wrong file."""
    # One byte more than allowed is enough to see that the file is too big
    content = photo.file.read(MOST_MEGABYTES * 1024 * 1024 + 1)
    kilobytes = len(content) // 1024
    try:
        if len(content) > MOST_MEGABYTES * 1024 * 1024:
            raise HTTPException(413, TOO_BIG)
        try:
            image = load_image(BytesIO(content))
        except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as error:
            raise HTTPException(422, NOT_A_PHOTO) from error
        if min(image.size) < SMALL_SIZE:
            raise HTTPException(422, TOO_SMALL)
    except HTTPException as error:
        logger.info("Refused a file of %d KB: %s", kilobytes, error.detail)
        raise
    return PreparedPhoto(prepare_image(image), image.size, kilobytes)


def make_result(answers: dict[str, Answer], milliseconds: int) -> PhotoCheck:
    """Return the main answer and the answer of each model, ready to send."""
    main = find_main_answer(answers)
    return PhotoCheck(
        main=MainResult(
            answer=main.answer,
            confidence=None if main.confidence is None else round(main.confidence, 4),
            reason=main.reason,
            tip=main.tip,
        ),
        answers=[
            ModelAnswer(
                model=kind,
                name=MODEL_NAMES[kind],
                answer=answer.label,
                confidence=round(answer.confidence, 4),
                best_in_our_tests=kind == BEST_MODEL,
            )
            for kind, answer in answers.items()
        ],
        milliseconds=milliseconds,
    )


@router.post("/checks", summary="Check a photo with both models")
def create_check(photo: Annotated[UploadFile, File()], request: Request) -> PhotoCheck:
    """Return the main answer and both model answers for one photo."""
    start = time.perf_counter()
    prepared = read_photo(photo)
    answers = {k: model.check(prepared.pixels) for k, model in request.app.state.models.items()}
    result = make_result(answers, round((time.perf_counter() - start) * 1000))
    # The name of the file can be private, so it is not in the log
    text = ", ".join(f"{a.name} {a.answer} {a.confidence:.0%}" for a in result.answers)
    size, spent = prepared.kilobytes, result.milliseconds
    logger.info("Checked a photo of %d KB in %d ms: %s | %s", size, spent, result.main.answer, text)
    return result
