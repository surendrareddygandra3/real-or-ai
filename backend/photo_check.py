"""Receive a photo, ask both models, save the check, and send back the answers."""

import time
import uuid
from dataclasses import dataclass
from datetime import datetime
from io import BytesIO
from threading import Semaphore
from typing import Annotated, Literal

import pi_heif
from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from PIL import Image
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from backend.accounts import LOG_IN_FIRST, CurrentLogin
from backend.database import Check, Database, now
from backend.photo_store import PhotoStore
from src.common.config import SMALL_SIZE
from src.common.logger import get_logger
from src.data.photo import load_image, make_square, to_jpeg
from src.light.checker import Answer, read_square
from src.light.main_answer import BEST_MODEL, find_main_answer

logger = get_logger(__name__)
router = APIRouter(prefix="/api", tags=["Photo check"])

MODEL_NAMES = {"cnn": "Model 1", "hybrid": "Model 2"}
MOST_MEGABYTES = 25  # the website has the same number in src/texts/check.ts
MOST_BYTES = MOST_MEGABYTES * 1024 * 1024
MOST_MEGAPIXELS = 64  # one such photo needs about 200 MB of memory
READABLE = ["JPEG", "PNG", "WEBP", "HEIF", "AVIF", "BMP", "GIF"]
CAN_MOVE = {"PNG", "WEBP", "AVIF", "GIF"}

pi_heif.register_heif_opener()  # iPhone photos (HEIC)
# Only two photos at a time, so that many users cannot fill the memory together
_two_at_a_time = Semaphore(2)

LONGEST_FILE_NAME = 120

NOT_A_PHOTO = "This file is not a photo we can read. Choose a JPG, PNG, WebP or HEIC file."
TOO_BIG = f"This photo is larger than {MOST_MEGABYTES} MB. Choose a smaller one."
TOO_MANY_PIXELS = (
    f"This photo has more than {MOST_MEGAPIXELS} million pixels. Choose a smaller one."
)
MOVING = "This is a moving picture. Choose a normal photo."
NOT_SAVED = "The photo could not be saved, because the storage is full or busy. Try again later."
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

    id: str
    file_name: str
    checked_at: datetime
    main: MainResult
    answers: list[ModelAnswer]
    feedback: Literal["right", "wrong"] | None = Field(
        default=None, description="What the user says about the main answer"
    )


class NewCheck(PhotoCheck):
    """The result of a check that was made just now."""

    milliseconds: int = Field(description="How long the check took")


@dataclass(frozen=True)
class PreparedPhoto:
    """A photo that is ready for the models."""

    image: Image.Image  # the whole photo
    square: bytes  # the middle of it as a JPG, which the models get
    kilobytes: int


def open_photo(content: bytes) -> Image.Image:
    """Open the photo of a user. Raises HTTPException if it cannot be used."""
    try:
        # This reads only the start of the file, so a huge photo cannot fill the memory
        with Image.open(BytesIO(content), formats=READABLE) as image:
            width, height = image.size
            is_moving = image.format in CAN_MOVE and getattr(image, "n_frames", 1) > 1
    except Image.DecompressionBombError as error:
        raise HTTPException(413, TOO_MANY_PIXELS) from error
    except Exception as error:  # damaged files fail in many different ways
        raise HTTPException(422, NOT_A_PHOTO) from error
    if width * height > MOST_MEGAPIXELS * 1_000_000:
        raise HTTPException(413, TOO_MANY_PIXELS)
    if is_moving:
        raise HTTPException(422, MOVING)
    if min(width, height) < SMALL_SIZE:
        raise HTTPException(422, TOO_SMALL)
    try:
        return load_image(BytesIO(content))
    except Exception as error:
        raise HTTPException(422, NOT_A_PHOTO) from error


def read_photo(photo: UploadFile) -> PreparedPhoto:
    """Read and prepare the photo of a user. Raises HTTPException for a wrong file."""
    # One byte more than allowed is enough to see that the file is too big
    content = photo.file.read(MOST_BYTES + 1)
    kilobytes = len(content) // 1024
    try:
        if len(content) > MOST_BYTES:
            raise HTTPException(413, TOO_BIG)
        image = open_photo(content)
    except HTTPException as error:
        logger.info("Refused a file of %d KB: %s", kilobytes, error.detail)
        raise
    return PreparedPhoto(image, to_jpeg(make_square(image)), kilobytes)


def clean_file_name(name: str | None) -> str:
    """Return a file name that is safe to show: no folders and no invisible characters."""
    name = (name or "").replace("\\", "/").split("/")[-1]
    name = "".join(letter for letter in name if letter.isprintable()).strip()
    return name[:LONGEST_FILE_NAME] or "photo"


def make_answers(answers: dict[str, Answer]) -> list[ModelAnswer]:
    """Return the answer of each model, ready to send and to save."""
    return [
        ModelAnswer(
            model=kind,
            name=MODEL_NAMES[kind],
            answer=answer.label,
            confidence=round(answer.confidence, 4),
            best_in_our_tests=kind == BEST_MODEL,
        )
        for kind, answer in answers.items()
    ]


def save_check(
    prepared: PreparedPhoto, result: NewCheck, user_id: int, database: Session, photos: PhotoStore
) -> None:
    """Save the photo and the result in the history of the user."""
    try:
        photos.save(result.id, prepared.image, prepared.square)
        width, height = prepared.image.size
        check = Check(
            id=result.id,
            user_id=user_id,
            created_at=result.checked_at,
            file_name=result.file_name,
            width=width,
            height=height,
            answers=[answer.model_dump() for answer in result.answers],
            **result.main.model_dump(),
        )
        database.add(check)
        database.commit()
    except Exception as error:
        photos.delete(result.id)  # no photo without a check
        if isinstance(error, IntegrityError):  # the account was deleted during the check
            raise HTTPException(401, LOG_IN_FIRST) from error
        if isinstance(error, (OSError, OperationalError)):
            logger.error("A check could not be saved: %s", type(error).__name__)
            raise HTTPException(507, NOT_SAVED) from error
        raise


@router.post("/checks", summary="Check a photo with both models, and save it in the history")
def create_check(
    photo: Annotated[UploadFile, File()], login: CurrentLogin, database: Database, request: Request
) -> NewCheck:
    """Return the main answer and both model answers for one photo."""
    start = time.perf_counter()
    with _two_at_a_time:
        prepared = read_photo(photo)
        pixels = read_square(prepared.square)
        answers = {kind: model.check(pixels) for kind, model in request.app.state.models.items()}
    main = find_main_answer(answers)
    result = NewCheck(
        id=uuid.uuid4().hex,
        file_name=clean_file_name(photo.filename),
        checked_at=now(),
        main=MainResult(
            answer=main.answer,
            confidence=None if main.confidence is None else round(main.confidence, 4),
            reason=main.reason,
            tip=main.tip,
        ),
        answers=make_answers(answers),
        milliseconds=round((time.perf_counter() - start) * 1000),
    )
    save_check(prepared, result, login.user_id, database, request.app.state.photos)
    # The name of the file can be private, so it is not in the log
    text = ", ".join(f"{a.name} {a.answer} {a.confidence:.0%}" for a in result.answers)
    size, spent = prepared.kilobytes, result.milliseconds
    logger.info("Checked a photo of %d KB in %d ms: %s | %s", size, spent, result.main.answer, text)
    return result
