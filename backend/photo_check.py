"""Receive a photo, ask both models, and send back the main answer and both answers."""

import time
from io import BytesIO
from typing import Annotated, Literal

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from PIL import Image
from pydantic import BaseModel, Field

from src.common.config import SMALL_SIZE
from src.common.logger import get_logger
from src.light.checker import Answer, LightModel, prepare_pixels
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


def check_photo(content: bytes, models: dict[str, LightModel]) -> dict[str, Answer]:
    """Prepare the photo once and ask every model. Raises HTTPException for a wrong file."""
    if len(content) > MOST_MEGABYTES * 1024 * 1024:
        raise HTTPException(413, TOO_BIG)
    try:
        pixels = prepare_pixels(BytesIO(content))
    except ValueError as error:  # the only rule of our own is the smallest size
        raise HTTPException(422, TOO_SMALL if "too small" in str(error) else NOT_A_PHOTO) from error
    except (OSError, SyntaxError, Image.DecompressionBombError) as error:
        raise HTTPException(422, NOT_A_PHOTO) from error
    return {kind: model.check(pixels) for kind, model in models.items()}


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
    # One byte more than allowed is enough to see that the file is too big
    content = photo.file.read(MOST_MEGABYTES * 1024 * 1024 + 1)
    try:
        answers = check_photo(content, request.app.state.models)
    except HTTPException as error:
        logger.info("Refused a file of %d KB: %s", len(content) // 1024, error.detail)
        raise
    result = make_result(answers, round((time.perf_counter() - start) * 1000))
    # The name of the file can be private, so it is not in the log
    text = ", ".join(f"{a.name} {a.answer} {a.confidence:.0%}" for a in result.answers)
    size, spent = len(content) // 1024, result.milliseconds
    logger.info("Checked a photo of %d KB in %d ms: %s | %s", size, spent, result.main.answer, text)
    return result
