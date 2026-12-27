import sys

import pytest
import torch

from scripts import mix_models as program
from src.common.config import IMAGE_SIZE
from src.models import MODEL_CLASSES, create_model
from src.models.files import load_model, mix_models, save_model


@pytest.mark.parametrize("name", MODEL_CLASSES)
def test_model_gives_one_score_per_image_and_can_learn(name):
    model = create_model(name, pretrained=False)
    scores = model(torch.rand(2, 3, IMAGE_SIZE, IMAGE_SIZE))
    assert scores.shape == (2,)

    # Training needs a gradient for every value in the model
    scores.sum().backward()
    without_gradient = [n for n, p in model.named_parameters() if p.grad is None]
    assert without_gradient == []


@pytest.mark.parametrize("name", MODEL_CLASSES)
def test_last_layer_starts_small(name):
    # Large start values make a new model very sure of wrong answers
    model = create_model(name, pretrained=False)
    last_layer = [module for module in model.modules() if isinstance(module, torch.nn.Linear)][-1]
    assert last_layer.out_features == 1
    assert last_layer.weight.abs().max() < 0.1


def test_unknown_model_is_refused():
    with pytest.raises(ValueError, match="Unknown model 'vgg'"):
        create_model("vgg")


@pytest.fixture
def two_rounds(tmp_path):
    """Save two CNNs, like one model before and after more training."""
    for folder in ("before", "after"):
        save_model(tmp_path / folder / "cnn-1" / "cnn.pt", "cnn", create_model("cnn", False), {})
    return tmp_path / "before", tmp_path / "after"


def test_a_mix_lies_between_the_two_models(two_rounds):
    files = [folder / "cnn-1" / "cnn.pt" for folder in two_rounds]
    before, after = (load_model(file)[0].state_dict() for file in files)
    mixes = {share: mix_models(*files, share).state_dict() for share in (0, 0.25, 1)}
    for name, values in after.items():
        assert torch.equal(mixes[0][name], before[name])
        assert torch.equal(mixes[1][name], values)
        if values.is_floating_point():
            torch.testing.assert_close(mixes[0.25][name], before[name] * 0.75 + values * 0.25)


def test_wrong_mixes_are_refused(two_rounds, tmp_path):
    cnn = two_rounds[0] / "cnn-1" / "cnn.pt"
    save_model(tmp_path / "hybrid.pt", "hybrid", create_model("hybrid", False), {})
    with pytest.raises(ValueError, match="same kind"):
        mix_models(cnn, tmp_path / "hybrid.pt", 0.5)
    with pytest.raises(ValueError, match="between 0 and 1"):
        mix_models(cnn, cnn, 1.5)


def test_the_program_saves_every_mix(two_rounds, tmp_path, monkeypatch):
    before, after = two_rounds
    options = ["--before", before, "--after", after, "--output", tmp_path / "mixes"]
    options += ["--shares", 0, 50]
    monkeypatch.setattr(sys, "argv", ["mix_models", *map(str, options)])
    assert program.main() == 0
    files = sorted((tmp_path / "mixes").glob("*/cnn.pt"))
    assert [file.parent.name for file in files] == ["cnn-1-mix-000", "cnn-1-mix-050"]
    assert load_model(files[1])[1] == {"mix": 50, "training": "cnn-1"}
