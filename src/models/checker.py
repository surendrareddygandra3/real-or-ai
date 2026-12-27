"""Check one photo with the trained models."""

from io import BytesIO
from pathlib import Path

import torch
from PIL import Image
from torch import nn

from src.data.photo import load_image, make_square, to_jpeg
from src.evaluation.confidence import CorrectedModel
from src.light.checker import Answer, to_answer
from src.models.files import load_model
from src.training.dataset import make_transform, normalise


def load_models(folder: Path, names: list[str]) -> dict[str, nn.Module]:
    """Load the trained models from <name>.pt files, with their corrected confidence."""
    models = {}
    for name in names:
        model, details = load_model(folder / f"{name}.pt")
        # A model that was not corrected yet has no temperature. Dividing by 1 changes nothing
        models[name] = CorrectedModel(model, details.get("temperature", 1.0)).eval()
    return models


def prepare_pixels(path: Path) -> torch.Tensor:
    """Prepare a photo in exactly the same way as the training images, as whole numbers."""
    jpeg = to_jpeg(make_square(load_image(path)))
    with Image.open(BytesIO(jpeg)) as image:
        return make_transform(training=False)(image.convert("RGB"))


def prepare_photo(path: Path) -> torch.Tensor:
    """Prepare a photo for the models."""
    return normalise(prepare_pixels(path)).unsqueeze(0)


@torch.inference_mode()
def check(model: nn.Module, photo: torch.Tensor) -> Answer:
    """Ask one model about a prepared photo."""
    return to_answer(model(photo).item())
