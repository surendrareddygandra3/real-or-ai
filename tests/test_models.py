import pytest
import torch

from src.common.config import IMAGE_SIZE
from src.models import MODEL_CLASSES, create_model


@pytest.mark.parametrize("name", MODEL_CLASSES)
def test_model_gives_one_score_per_image_and_can_learn(name):
    model = create_model(name, pretrained=False)
    scores = model(torch.rand(2, 3, IMAGE_SIZE, IMAGE_SIZE))
    assert scores.shape == (2,)

    # Training needs a gradient for every value in the model
    scores.sum().backward()
    without_gradient = [n for n, p in model.named_parameters() if p.grad is None]
    assert without_gradient == []


def test_unknown_model_is_refused():
    with pytest.raises(ValueError, match="Unknown model 'vgg'"):
        create_model("vgg")
