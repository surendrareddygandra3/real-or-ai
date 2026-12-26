"""The two detection models.

Both take images of shape (batch, 3, 320, 320) and return one number per image.
A number above 0 means "AI-generated", and below 0 means "real".
"""

from torch import nn

from src.models.cnn import CNNDetector
from src.models.hybrid import HybridDetector

MODEL_CLASSES = {"cnn": CNNDetector, "hybrid": HybridDetector}


def create_model(name: str, pretrained: bool = True) -> nn.Module:
    """Create a model by name: "cnn" (Model 1) or "hybrid" (Model 2).

    pretrained=True downloads weights already trained on general images.
    """
    if name not in MODEL_CLASSES:
        raise ValueError(f"Unknown model '{name}'. Choose from: {', '.join(MODEL_CLASSES)}")
    return MODEL_CLASSES[name](pretrained=pretrained)
