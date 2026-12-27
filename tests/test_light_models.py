"""Tests for the light models. They use small untrained models, so no trained file is needed."""

import subprocess
import sys

import numpy as np
import pytest
import torch
from PIL import Image

from scripts.check_light_models import check_origin, compare
from src.common.config import PROJECT_ROOT
from src.light.checker import load_light_models, prepare_pixels, to_answer
from src.light.convert import convert
from src.models import MODEL_CLASSES, checker, create_model
from src.training.dataset import normalise

TEMPERATURE = 2.5


@pytest.fixture(scope="module")
def pairs(tmp_path_factory):
    """Both models before and after the change to the light format."""
    folder = tmp_path_factory.mktemp("light")
    torch.manual_seed(0)
    before = {name: create_model(name, pretrained=False).eval() for name in MODEL_CLASSES}
    for name, model in before.items():
        convert(model, TEMPERATURE, folder / f"{name}.onnx", {"made_from": "a test"})
    after = load_light_models(folder, list(before))
    return {name: (before[name], after[name]) for name in before}


@pytest.mark.parametrize("name", list(MODEL_CLASSES))
@pytest.mark.parametrize("count", [1, 3])
def test_the_scores_stay_the_same(pairs, name, count):
    before, after = pairs[name]
    photos = np.random.default_rng(1).integers(0, 256, (count, 3, 320, 320), dtype=np.uint8)
    with torch.inference_mode():
        expected = before(normalise(torch.from_numpy(photos))).numpy() / TEMPERATURE
    scores = after.scores(photos)
    assert scores.shape == (count,)
    assert np.abs(scores - expected).max() < 1e-3


@pytest.mark.parametrize("size", [(400, 300), (257, 900), (1200, 1200)])
def test_a_photo_is_prepared_in_the_same_way(tmp_path, size):
    path = tmp_path / "photo.png"
    Image.effect_noise(size, 80).convert("RGB").save(path)
    assert np.array_equal(prepare_pixels(path), checker.prepare_pixels(path).numpy())


def test_the_file_keeps_its_details_but_no_folder_names(pairs, tmp_path):
    model = pairs["cnn"][0]
    path = tmp_path / "cnn.onnx"
    convert(model, TEMPERATURE, path, {"made_from": "a test"})
    details = load_light_models(tmp_path, ["cnn"])["cnn"].details
    assert (details["temperature"], details["made_from"]) == ("2.5", "a test")
    assert PROJECT_ROOT.name.encode() not in path.read_bytes()


def test_a_light_model_of_another_model_is_refused(pairs):
    with pytest.raises((ValueError, FileNotFoundError)):
        check_origin({"cnn": pairs["cnn"][1]})


def test_a_changed_answer_is_noticed():
    assert compare(np.array([1.0, -1.0]), np.array([1.5, 1.0])) == (1, 2.0)


def test_a_score_becomes_an_answer():
    assert to_answer(2.0).label == "ai"
    assert to_answer(-2.0).label == "real"
    assert to_answer(-2.0).confidence == pytest.approx(0.8808, abs=1e-3)


def test_the_light_checker_does_not_load_the_training_tools():
    code = (
        "import sys, src.light.checker; print([m for m in ('torch', 'timm') if m in sys.modules])"
    )
    found = subprocess.run(
        [sys.executable, "-c", code], cwd=PROJECT_ROOT, capture_output=True, text=True, check=True
    )
    assert found.stdout.strip() == "[]"
