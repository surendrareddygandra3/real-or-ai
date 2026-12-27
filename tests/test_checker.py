import pytest
import torch
from PIL import Image
from torch import nn

from src.data.photo import load_image, make_square
from src.data.prepare import save_image
from src.models.checker import check, prepare_photo
from src.training.dataset import make_transform, normalise


class FixedScore(nn.Module):
    def __init__(self, score):
        super().__init__()
        self.score = score

    def forward(self, images):
        return torch.full((len(images),), self.score)


@pytest.fixture
def photo(tmp_path):
    path = tmp_path / "photo.png"
    Image.effect_noise((400, 300), 80).convert("RGB").save(path)
    return path


def test_a_photo_is_prepared_like_a_training_image(photo, tmp_path):
    saved = tmp_path / "prepared.jpg"
    save_image(make_square(load_image(photo)), saved)
    with Image.open(saved) as image:
        expected = normalise(make_transform(training=False)(image.convert("RGB")))
    assert torch.equal(prepare_photo(photo)[0], expected)


@pytest.mark.parametrize(("score", "label"), [(2.0, "ai"), (-2.0, "real")])
def test_the_answer_matches_the_score(photo, score, label):
    answer = check(FixedScore(score), prepare_photo(photo))
    assert answer.label == label
    assert answer.confidence == pytest.approx(0.8808, abs=1e-3)


def test_a_small_photo_is_refused(tmp_path):
    path = tmp_path / "small.jpg"
    Image.new("RGB", (100, 100)).save(path)
    with pytest.raises(ValueError, match="too small"):
        prepare_photo(path)
