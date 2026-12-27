"""Mark the parts of a photo that affected the answers most.

This is a second request, because it takes some seconds. The user sees the answer first.
"""

import time
from typing import Annotated, Literal

from fastapi import APIRouter, File, Form, Request, UploadFile
from pydantic import BaseModel, Field

from backend.photo_check import MODEL_NAMES, read_photo
from src.common.logger import get_logger
from src.light.areas import find_areas, seen_square

logger = get_logger(__name__)
router = APIRouter(prefix="/api", tags=["Photo check"])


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
    milliseconds: int


@router.post("/areas", summary="Mark the parts that affected the answers most")
def create_areas(
    photo: Annotated[UploadFile, File()],
    model: Annotated[Literal["cnn", "hybrid"], Form()],
    request: Request,
) -> PhotoAreas:
    """Cover small parts of the photo one by one, and measure how much the answer changes.

    One model for each request, so that the website can show the first marks sooner.
    """
    start = time.perf_counter()
    prepared = read_photo(photo)
    areas = find_areas(request.app.state.models[model], prepared.pixels)
    left, top, width, height = seen_square(*prepared.size)
    milliseconds = round((time.perf_counter() - start) * 1000)
    logger.info("Marked the areas of a photo for %s in %d ms", MODEL_NAMES[model], milliseconds)
    return PhotoAreas(
        square=Square(left=left, top=top, width=width, height=height),
        areas=ModelAreas(
            model=model,
            name=MODEL_NAMES[model],
            grid=areas.grid,
            confidence=round(areas.confidence, 4),
            confidence_covered=round(areas.confidence_covered, 4),
            clear=areas.clear,
        ),
        milliseconds=milliseconds,
    )
