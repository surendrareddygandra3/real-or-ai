"""Check one photo with the trained models."""

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

import torch
from PIL import Image
from torch import nn

from src.data.prepare import load_image, make_square, to_jpeg
from src.evaluation.confidence import CorrectedModel
from src.models.files import load_model
from src.training.dataset import make_transform, normalise


@dataclass(frozen=True)
class Answer:
    """What one model says about a photo."""

    label: str  # "ai" or "real"
    confidence: float  # 0.5 = no idea, 1.0 = fully sure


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
    ai_chance = torch.sigmoid(model(photo)).item()
    if ai_chance > 0.5:
        return Answer("ai", ai_chance)
    return Answer("real", 1 - ai_chance)
