"""Check photos with the light models. The training tools (PyTorch) are not needed here."""

import math
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import BinaryIO

import numpy as np
import onnxruntime
from PIL import Image

from src.common.config import IMAGE_SIZE
from src.data.photo import load_image, make_square, to_jpeg


@dataclass(frozen=True)
class Answer:
    """What one model says about a photo."""

    label: str  # "ai" or "real"
    confidence: float  # 0.5 = no idea, 1.0 = fully sure


def to_answer(score: float) -> Answer:
    """Turn a corrected score into an answer. Above 0 means AI."""
    confidence = 1 / (1 + math.exp(-abs(score)))
    return Answer("ai" if score > 0 else "real", confidence)


def prepare_pixels(file: Path | BinaryIO) -> np.ndarray:
    """Prepare a photo like the training images: whole numbers with shape (3, 320, 320)."""
    return prepare_image(load_image(file))


def prepare_image(photo: Image.Image) -> np.ndarray:
    """Do the same for a photo that is open already."""
    return read_square(to_jpeg(make_square(photo)))


def read_square(square: bytes) -> np.ndarray:
    """Do the last part: open the square JPG of a photo, and keep the middle."""
    with Image.open(BytesIO(square)) as image:
        pixels = np.asarray(image.convert("RGB"))
    start = (len(pixels) - IMAGE_SIZE) // 2  # keep the middle
    middle = pixels[start : start + IMAGE_SIZE, start : start + IMAGE_SIZE]
    return middle.transpose(2, 0, 1)  # the models want the colours first


class LightModel:
    """One trained model in the light format."""

    def __init__(self, path: Path, threads: int = 0) -> None:
        settings = onnxruntime.SessionOptions()
        settings.intra_op_num_threads = threads  # 0 = as many as the processor has cores
        self.session = onnxruntime.InferenceSession(
            path.read_bytes(), settings, providers=["CPUExecutionProvider"]
        )
        self.details = self.session.get_modelmeta().custom_metadata_map

    def scores(self, photos: np.ndarray) -> np.ndarray:
        """Return one corrected score for each photo. Photos have shape (count, 3, 320, 320)."""
        return self.session.run(None, {"photos": photos})[0]

    def check(self, pixels: np.ndarray) -> Answer:
        """Return the answer for one prepared photo."""
        return to_answer(float(self.scores(pixels[None])[0]))


def load_light_models(folder: Path, names: list[str], threads: int = 0) -> dict[str, LightModel]:
    """Load the models from <name>.onnx files."""
    return {name: LightModel(folder / f"{name}.onnx", threads) for name in names}
