import csv

import pytest
import torch
from PIL import Image
from torch import nn
from torchvision.transforms.v2 import functional

from src.common.config import IMAGE_SIZE
from src.models import MODEL_CLASSES, create_model
from src.models.files import load_model, save_model
from src.training import engine
from src.training.dataset import MEAN, STD, PreparedImages, normalise
from src.training.engine import Settings


class TinyModel(nn.Module):
    """Learns in a second, so the tests stay fast."""

    def __init__(self):
        super().__init__()
        self.backbone = nn.Conv2d(3, 4, 8, stride=8)
        self.drop = nn.Dropout(0.2)
        self.head = nn.Linear(4, 1)

    def forward(self, images):
        return self.head(self.drop(self.backbone(images).mean((2, 3)))).squeeze(1)


@pytest.fixture
def data(tmp_path):
    """Blue pictures are real and orange ones are AI."""
    folder = tmp_path / "data"
    rows = []
    for split, count in (("train", 12), ("validation", 4)):
        (folder / split).mkdir(parents=True)
        for number in range(count):
            label, colour = (("real", "navy"), ("ai", "orange"))[number % 2]
            name = f"{split}/{number}.jpg"
            Image.new("RGB", (384, 384), colour).save(folder / name)
            rows.append([name, label, "test", str(number), split])
    with (folder / "images.csv").open("w", newline="") as file:
        csv.writer(file).writerows(
            [["file_name", "label", "source_or_tool", "group", "split"], *rows]
        )
    return folder


@pytest.fixture
def tiny(monkeypatch):
    monkeypatch.setattr(engine, "create_model", lambda name, pretrained: TinyModel())


def settings(**changes):
    return Settings(**{"model": "cnn", "epochs": 3, "batch_size": 4, "pretrained": False} | changes)


def test_images_have_the_right_shape_and_label(data):
    image, label = PreparedImages(data, "train", training=True)[1]
    assert image.shape == (3, IMAGE_SIZE, IMAGE_SIZE)
    assert label == 1.0  # orange = AI
    assert PreparedImages(data, "train", training=False)[0][1] == 0.0


def test_numbers_are_the_ones_the_pretrained_network_expects():
    images = torch.randint(0, 256, (2, 3, 8, 8), dtype=torch.uint8)
    expected = functional.normalize(
        functional.to_dtype(images, torch.float32, scale=True), MEAN, STD
    )
    assert torch.allclose(normalise(images), expected, atol=1e-6)


def test_damaged_images_differ_only_when_asked(data):
    # Damage changes a picture with details, so give the first image some
    Image.effect_noise((384, 384), 80).convert("RGB").save(data / "validation/0.jpg")
    clean, damaged, again = (
        PreparedImages(data, "validation", training=False, damaged=choice)[0][0]
        for choice in (False, True, True)
    )
    assert not torch.equal(clean, damaged)
    assert torch.equal(damaged, again)


def test_a_split_without_ai_images_is_refused(data):
    path = data / "images.csv"
    path.write_text(path.read_text().replace(",ai,", ",real,"))
    with pytest.raises(ValueError, match="needs real and AI"):
        PreparedImages(data, "train", training=True)


def test_training_learns_and_saves_every_round(data, tiny, tmp_path):
    best = engine.train(settings(epochs=6, new_layers_rate=0.05), data, tmp_path / "out")
    assert best["f1"] == 1.0  # blue and orange are easy to tell apart
    history = (tmp_path / "out/cnn-history.csv").read_text().splitlines()
    assert len(history) == 7  # the column names and 6 rounds
    assert (tmp_path / "out/cnn.pt").exists()


def test_old_and_new_images_get_their_own_score(data, tiny, tmp_path):
    path = data / "images.csv"
    with path.open(newline="") as file:
        rows = list(csv.DictReader(file))
    for number, row in enumerate(rows):
        row["part"] = "old" if number % 4 < 2 else "new"
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, rows[0])
        writer.writeheader()
        writer.writerows(rows)
    best = engine.train(settings(epochs=1), data, tmp_path / "out")
    assert {"f1_old", "f1_new", "damaged_f1_old", "damaged_f1_new"} <= set(best)


def test_training_can_start_from_a_trained_model(data, tiny, tmp_path):
    engine.train(settings(epochs=1), data, tmp_path / "first")
    trained = tmp_path / "first/cnn.pt"
    # With a learning speed of 0 nothing changes, so the start is what we get back
    again = settings(epochs=1, start_from=str(trained), backbone_rate=0.0, new_layers_rate=0.0)
    engine.train(again, data, tmp_path / "again")

    before = torch.load(trained, weights_only=True)["weights"]
    after = torch.load(tmp_path / "again/cnn.pt", weights_only=True)["weights"]
    assert all(torch.equal(before[name], after[name]) for name in before)


def test_starting_from_the_other_model_is_refused(data, tiny, tmp_path):
    save_model(tmp_path / "hybrid.pt", "hybrid", TinyModel(), {})
    with pytest.raises(ValueError, match="not 'cnn'"):
        engine.train(settings(start_from=str(tmp_path / "hybrid.pt")), data, tmp_path / "out")


def test_stopped_training_continues_with_the_same_result(data, tiny, tmp_path, monkeypatch):
    engine.train(settings(), data, tmp_path / "full")

    original, calls = engine.train_one_round, []

    def stop_in_round_2(*args, **kwargs):
        calls.append(1)
        if len(calls) == 2:
            raise KeyboardInterrupt
        return original(*args, **kwargs)

    monkeypatch.setattr(engine, "train_one_round", stop_in_round_2)
    with pytest.raises(KeyboardInterrupt):
        engine.train(settings(), data, tmp_path / "stopped")
    monkeypatch.setattr(engine, "train_one_round", original)
    engine.train(settings(), data, tmp_path / "stopped")

    full = torch.load(tmp_path / "full/cnn-last.pt", weights_only=True)["model"]
    continued = torch.load(tmp_path / "stopped/cnn-last.pt", weights_only=True)["model"]
    assert all(torch.equal(full[name], continued[name]) for name in full)


@pytest.mark.parametrize(("start_scale", "skipped"), [(2.0**127, True), (1.0, False)])
def test_learning_speed_waits_when_a_step_is_skipped(start_scale, skipped):
    # On a GPU, a step is skipped when the numbers get too big. A huge scale causes that here
    model = TinyModel()
    optimizer = torch.optim.SGD(model.parameters(), lr=1.0)
    schedule = torch.optim.lr_scheduler.LambdaLR(optimizer, lambda step: 1 / (step + 1))
    scaler = torch.amp.GradScaler("cpu", init_scale=start_scale)
    before = model.head.weight.clone()
    loader = [(torch.ones(2, 3, IMAGE_SIZE, IMAGE_SIZE) * 6000, torch.tensor([0.0, 1.0]))]

    engine.train_one_round(loader, model, optimizer, schedule, scaler, "cpu")

    assert torch.equal(before, model.head.weight) == skipped
    assert optimizer.param_groups[0]["lr"] == (1.0 if skipped else 0.5)


def test_continuing_with_other_settings_is_refused(data, tiny, tmp_path):
    engine.train(settings(epochs=1), data, tmp_path)
    with pytest.raises(ValueError, match="other settings"):
        engine.train(settings(epochs=2), data, tmp_path)


def test_training_that_stopped_early_can_do_its_remaining_rounds(data, tiny, tmp_path):
    engine.train(settings(epochs=3), data, tmp_path / "full")
    engine.train(settings(epochs=3, patience=0), data, tmp_path / "early")
    history = tmp_path / "early/cnn-history.csv"
    assert len(history.read_text().splitlines()) == 2  # the column names and 1 round

    engine.train(settings(epochs=3), data, tmp_path / "early")
    assert len(history.read_text().splitlines()) == 4
    full = torch.load(tmp_path / "full/cnn-last.pt", weights_only=True)["model"]
    continued = torch.load(tmp_path / "early/cnn-last.pt", weights_only=True)["model"]
    assert all(torch.equal(full[name], continued[name]) for name in full)


def test_training_stops_when_the_score_does_not_improve():
    scores = [0.6, 0.8, 0.7, 0.7]
    rows = [{"epoch": n, "damaged_f1": f1, "damaged_loss": 0.5} for n, f1 in enumerate(scores, 1)]
    assert engine.best_round(rows)["epoch"] == 2
    assert engine._should_stop(rows, patience=2)
    assert not engine._should_stop(rows, patience=3)
    assert not engine._should_stop(rows, patience=None)


@pytest.mark.parametrize("name", MODEL_CLASSES)
def test_every_layer_learns_and_only_known_layers_learn_slowly(name):
    model = create_model(name, pretrained=False)
    known, new = engine._learning_rates(model, settings(model=name))
    assert len(known["params"]) + len(new["params"]) == len(list(model.parameters()))
    assert known["lr"] < new["lr"]
    if name == "cnn":
        assert len(new["params"]) == 2  # only the last layer is new
    else:
        assert len(known["params"]) == len(list(model.backbone.parameters()))


def test_saved_model_gives_the_same_answers(tmp_path):
    model = create_model("hybrid", pretrained=False).eval()
    save_model(tmp_path / "hybrid.pt", "hybrid", model, {"f1": 0.5})
    loaded, details = load_model(tmp_path / "hybrid.pt")
    images = torch.rand(1, 3, IMAGE_SIZE, IMAGE_SIZE)
    with torch.inference_mode():
        assert torch.equal(model(images), loaded(images))
    assert details == {"f1": 0.5}
