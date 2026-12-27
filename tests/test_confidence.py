import csv
import sys

import pytest
import torch

from scripts import correct_confidence
from src.evaluation.confidence import CorrectedModel, confidence_error, find_temperature
from src.models import create_model
from src.models.checker import load_models
from src.models.files import load_model, save_model


@pytest.fixture
def honest():
    """Return scores whose confidence is right, and labels that follow them."""
    torch.manual_seed(0)
    scores = torch.randn(20_000, dtype=torch.double) * 2
    return scores, (torch.rand(20_000) < torch.sigmoid(scores)).double()


@pytest.mark.parametrize("too_sure", [0.5, 1.0, 3.0])
def test_the_temperature_brings_back_the_honest_confidence(honest, too_sure):
    scores, labels = honest
    temperature = find_temperature(scores * too_sure, labels)
    assert temperature == pytest.approx(too_sure, rel=0.05)
    assert confidence_error(scores * too_sure / temperature, labels) < 0.015


def test_the_gap_is_the_difference_between_sure_and_right():
    # 95% sure four times, but right only three times: a gap of 20 points
    scores = torch.full((4,), 2.9444)
    assert confidence_error(scores, torch.tensor([1.0, 1, 1, 0])) == pytest.approx(0.2, abs=1e-3)


def test_the_correction_changes_the_confidence_but_never_the_answer():
    model = CorrectedModel(torch.nn.Identity(), 4.0)
    assert model(torch.tensor([8.0, -2.0])).tolist() == [2.0, -0.5]
    with pytest.raises(ValueError, match="above 0"):
        CorrectedModel(torch.nn.Identity(), 0.0)


def test_the_best_copy_of_each_model_is_saved_with_its_temperature(honest, tmp_path, monkeypatch):
    scores, labels = (values[:400].tolist() for values in honest)
    names = [f"{kind}-{seed}" for kind in ("cnn", "hybrid") for seed in (1, 2)]
    for name in names:
        kind, seed = name.split("-")
        details = {"damaged_f1": 0.9 if seed == "2" else 0.8}
        save_model(tmp_path / "all" / name / f"{kind}.pt", kind, create_model(kind, False), details)
    with (tmp_path / "scores.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["file_name", "label", "damaged", *names])
        writer.writerows(
            [f"{n}.jpg", int(label), 0, *[score * 3] * 4]
            for n, (score, label) in enumerate(zip(scores, labels, strict=True))
        )
    (tmp_path / "images.csv").write_text(
        "file_name,group\n" + "".join(f"{n}.jpg,{n // 2}\n" for n in range(400))
    )
    options = {"models": "all", "scores": "scores.csv", "images": "images.csv"}
    options |= {"output": "app", "results": "results"}
    typed = [text for key, value in options.items() for text in (f"--{key}", tmp_path / value)]
    monkeypatch.setattr(sys, "argv", ["correct_confidence", *map(str, typed)])

    assert correct_confidence.main() == 0
    for kind in ("cnn", "hybrid"):
        details = load_model(tmp_path / "app" / f"{kind}.pt")[1]
        assert details["copy"] == f"{kind}-2"
        assert load_models(tmp_path / "app", [kind])[kind].temperature == details["temperature"]
    rows = list(csv.DictReader((tmp_path / "results/confidence.csv").open()))
    assert [row["in_app"] for row in rows] == ["False", "True", "False", "True"]
    assert all(float(row["gap_after"]) < float(row["gap_before"]) for row in rows)


def test_a_mixed_model_gets_its_score_from_the_damaged_images():
    rows = [
        {"label": label, "damaged": damaged, "mix": score}
        for label, damaged, score in [("1", "1", "2"), ("0", "1", "-2"), ("1", "0", "-9")]
    ]
    assert correct_confidence.damaged_f1(rows, "mix") == 1.0
