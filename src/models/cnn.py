"""Model 1: a CNN that looks at small details."""

import timm
import torch
from torch import nn

BACKBONE = "efficientnet_b0"


class CNNDetector(nn.Module):
    """EfficientNet-B0 with one output."""

    def __init__(self, pretrained: bool = True) -> None:
        super().__init__()
        self.network = timm.create_model(BACKBONE, pretrained=pretrained, num_classes=1)
        # timm starts this layer with large values, so the model begins with very wrong answers.
        # Small values give a fair start, close to "no idea"
        nn.init.trunc_normal_(self.network.classifier.weight, std=0.02)

    def forward(self, images: torch.Tensor) -> torch.Tensor:
        """Return one score per image, with shape (batch,)."""
        return self.network(images).squeeze(1)
