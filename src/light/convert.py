"""Turn a trained model into the light format (ONNX)."""

from pathlib import Path

import onnx
import torch
from torch import nn

from src.common.config import IMAGE_SIZE
from src.evaluation.confidence import CorrectedModel
from src.training.dataset import normalise


class WholeModel(nn.Module):
    """A model that takes the pixels of a photo and gives the corrected score.

    The preparation of the colours and the temperature are inside, so the app cannot forget them.
    """

    def __init__(self, model: nn.Module, temperature: float) -> None:
        super().__init__()
        self.model = CorrectedModel(model, temperature)

    def forward(self, photos: torch.Tensor) -> torch.Tensor:
        """Return one score for each photo. Above 0 means AI."""
        return self.model(normalise(photos))


def convert(model: nn.Module, temperature: float, path: Path, details: dict[str, str]) -> None:
    """Save the model in the light format, together with its details."""
    whole = WholeModel(model, temperature).eval()
    example = torch.zeros(2, 3, IMAGE_SIZE, IMAGE_SIZE, dtype=torch.uint8)
    program = torch.onnx.export(
        whole,
        (example,),
        input_names=["photos"],
        output_names=["scores"],
        dynamic_shapes=({0: torch.export.Dim("count", min=1)},),  # any number of photos
        dynamo=True,
        verbose=False,
    )
    light = program.model_proto
    for part in (light.graph, *light.graph.node, *light.graph.value_info, *light.functions):
        del part.metadata_props[:]  # notes of the converter, with folder names of this computer
    onnx.helper.set_model_props(light, {"temperature": str(temperature), **details})
    onnx.checker.check_model(light)
    path.parent.mkdir(parents=True, exist_ok=True)
    unfinished = path.with_suffix(".part")  # a stopped program never leaves half a file
    onnx.save(light, unfinished)
    unfinished.replace(path)
