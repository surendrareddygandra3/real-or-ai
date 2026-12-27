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


def mix_models(before: Path, after: Path, share: float) -> nn.Module:
    """Return a model between two saved ones. Share 0 is the first model, share 1 the second.

    This works only when the second model was trained further from the first one.
    """
    if not 0 <= share <= 1:
        raise ValueError("The share must be between 0 and 1")
    first, second = load_model(before)[0], load_model(after)[0]
    if type(first) is not type(second):
        raise ValueError("Only two models of the same kind can be mixed")
    old, mixed = first.state_dict(), second.state_dict()
    for name, values in mixed.items():
        if values.is_floating_point():  # the others only count training steps
            mixed[name] = old[name] * (1 - share) + values * share
    second.load_state_dict(mixed)
    return second


def save_safely(content: dict, path: Path) -> None:
    """Write to another name first, so a stopped program never leaves half a file."""
    unfinished = path.with_suffix(".part")
    torch.save(content, unfinished)
    unfinished.replace(path)
