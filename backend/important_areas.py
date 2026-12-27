"""Mark the parts of a photo that affected the answers most.

This is a second request, because it takes some seconds. The user sees the answer first.
"""

import time
from threading import Lock
from typing import Literal

from fastapi import APIRouter, FastAPI, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from backend.database import Check, Database
from backend.history import NO_CHECK, OwnCheck
from backend.photo_check import MODEL_NAMES
from src.common.logger import get_logger
from src.light.areas import find_areas, seen_square
from src.light.checker import read_square

logger = get_logger(__name__)
router = APIRouter(prefix="/api/checks", tags=["History"])
_one_at_a_time = Lock()


class Square(BaseModel):
    """The part of the photo that the models see, as shares of its width and height."""

    left: float
    top: float
    width: float
    height: float


class ModelAreas(BaseModel):
    """What was important for one model."""

    model: Literal["cnn", "hybrid"]
    name: str = Field(examples=["Model 1"])
    grid: list[list[float]] = Field(
        description="Rows of cells inside the square, from 0 to 1 (the most important)"
    )
    confidence: float = Field(description="How sure the model is of its answer")
    confidence_covered: float = Field(
        description="The same, with the most important part covered. Below 0.5 the answer changes"
    )
    clear: bool = Field(description="False if no single part made a real difference")


class PhotoAreas(BaseModel):
    """The important areas of one photo, for one model."""

    square: Square
    areas: ModelAreas


def get_areas(check: Check, model: str, database: Session, app: FastAPI) -> ModelAreas:
    """Return the important parts of a saved photo, for one model.

    The first time, small parts of the photo are covered one by one, and the change of the answer
    is measured. The result is saved, so the next time it is there at once.
    """
    if saved := check.areas.get(model):
        return ModelAreas(**saved)
    check_id = check.id
    database.commit()  # the database must not wait for the models
    # One at a time, because each needs the whole processor for some seconds
    with _one_at_a_time:
        return measure_areas(check_id, model, database, app)


def measure_areas(check_id: str, model: str, database: Session, app: FastAPI) -> ModelAreas:
    """Find the important parts and save them."""
    known = database.scalar(select(Check.areas).where(Check.id == check_id))
    if known is None:  # deleted while this request was waiting
        raise HTTPException(404, NO_CHECK)
    if saved := known.get(model):  # another request has just done it
        return ModelAreas(**saved)
    database.commit()
    start = time.perf_counter()
    try:
        pixels = read_square(app.state.photos.square_file(check_id).read_bytes())
    except FileNotFoundError as error:
        raise HTTPException(404, NO_CHECK) from error
    found = find_areas(app.state.models[model], pixels)
    areas = ModelAreas(
        model=model,
        name=MODEL_NAMES[model],
        grid=found.grid,
        confidence=round(found.confidence, 4),
        confidence_covered=round(found.confidence_covered, 4),
        clear=found.clear,
    )
    # This changes nothing if the user has deleted the check in the meantime
    new = {**known, model: areas.model_dump()}
    database.execute(update(Check).where(Check.id == check_id).values(areas=new))
    database.commit()
    milliseconds = (time.perf_counter() - start) * 1000
    logger.info("Marked the areas of a photo for %s in %d ms", MODEL_NAMES[model], milliseconds)
    return areas


@router.get("/{check_id}/areas/{model}", summary="Mark the parts that affected the answer most")
def read_areas(
    check: OwnCheck, model: Literal["cnn", "hybrid"], database: Database, request: Request
) -> PhotoAreas:
    """Return the important parts of a saved photo, for one model."""
    left, top, width, height = seen_square(check.width, check.height)
    square = Square(left=left, top=top, width=width, height=height)
    return PhotoAreas(square=square, areas=get_areas(check, model, database, request.app))
