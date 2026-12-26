"""Save trained models to files, and load them again."""

from pathlib import Path

import torch
from torch import nn

from src.models import create_model


def save_model(path: Path, name: str, model: nn.Module, details: dict) -> None:
    """Save the model's name and weights, with details such as its scores."""
    path.parent.mkdir(parents=True, exist_ok=True)
    save_safely({"name": name, "weights": model.state_dict(), "details": details}, path)


def load_model(path: Path) -> tuple[nn.Module, dict]:
    """Return the trained model, ready to check photos on a CPU, and its details."""
    # weights_only=True refuses files that hold program code, which could be harmful
    saved = torch.load(path, map_location="cpu", weights_only=True)
    model = create_model(saved["name"], pretrained=False)
    model.load_state_dict(saved["weights"])
    return model.eval(), saved["details"]


def save_safely(content: dict, path: Path) -> None:
    """Write to another name first, so a stopped program never leaves half a file."""
    unfinished = path.with_suffix(".part")
    torch.save(content, unfinished)
    unfinished.replace(path)
