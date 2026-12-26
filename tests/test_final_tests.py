"""Tests for the final tests, without using any final test image."""

import csv
import sys

import numpy as np
import pytest
from PIL import Image

from scripts import final_tests, report_final_tests
from scripts.report_final_tests import app_answer, scene_and_source
from src.evaluation import fingerprint as fingerprints


def test_the_app_answers_only_when_both_agree_and_the_best_is_sure():
    best = np.array([0.90, 0.10, 0.90, 0.65, 0.35, 0.70])
    other = np.array([0.55, 0.45, 0.40, 0.99, 0.01, 0.90])
    assert app_answer(best, other).tolist() == [1, 0, -1, -1, -1, 1]


def test_real_life_photos_get_the_right_label_and_copies(tmp_path):
    for name in ("phone/04-food/f-1.jpg", "ai/tool/04-food-1.png"):
        for path in (tmp_path / name, (tmp_path / "shared" / name).with_suffix(".jpg")):
            path.parent.mkdir(parents=True, exist_ok=True)
            Image.new("RGB", (500, 400), "red").save(path)
    for shared in (False, True):
        photos = final_tests.RealLifePhotos(tmp_path, shared)
        assert {name.removeprefix("shared/")[:2]: label for name, label in photos.items} == {
            "ph": 0.0,
            "ai": 1.0,
        }
        assert photos[0][0].shape == (3, 320, 320)


def test_both_tools_with_the_same_prompt_are_one_scene():
    first, second = (f"{f}/01-home-1.jpg" for f in ("ai/flux2-klein", "shared/ai/z-image-turbo"))
    assert scene_and_source(first, {})[0] == scene_and_source(second, {})[0]
    assert scene_and_source(second, {})[1] == "z-image-turbo"


def test_the_final_tests_do_not_run_twice(tmp_path, monkeypatch):
    (tmp_path / "test-scores.csv").write_text("already done")
    monkeypatch.setattr(sys, "argv", ["x", "--sets", "test", "--output", str(tmp_path)])
    with pytest.raises(FileExistsError, match="only once"):
        final_tests.main()


def test_a_changed_file_stops_the_tests(tmp_path, monkeypatch):
    (tmp_path / "a.jpg").write_bytes(b"one")
    lock = tmp_path / "lock.csv"
    code = fingerprints.fingerprint(tmp_path, ["a.jpg"])
    lock.write_text(f"what,files,fingerprint\nimages x,1,{code}\n")
    monkeypatch.setattr(fingerprints, "LOCK_FILE", lock)
    fingerprints.require_unchanged("images x", tmp_path, ["a.jpg"])
    (tmp_path / "a.jpg").write_bytes(b"two")
    with pytest.raises(ValueError, match="Changed"):
        fingerprints.require_unchanged("images x", tmp_path, ["a.jpg"])


def test_the_tables_are_counted_right(tmp_path, monkeypatch):
    names = ["cnn-42", "cnn-43", "cnn-44", "hybrid-42", "hybrid-43", "hybrid-44"]
    for test in ("test", "hidden", "real-life"):
        with (tmp_path / f"{test}-scores.csv").open("w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["file_name", "label", "damaged", *names])
            for damaged in (0, 1):
                for i in range(20):
                    label = i % 2
                    score = 9 if label else -9
                    # Model 1 gets 2 of the 10 AI images wrong, Model 2 gets all right
                    first = -9 if i in (1, 3) else score
                    folder = "ai/tool" if label else "phone/04-food"
                    row = [f"{folder}/{i}.jpg", label, damaged, *[first] * 3, *[score] * 3]
                    writer.writerow(row)
    options = ["x", "--scores", str(tmp_path), "--output", str(tmp_path / "out")]
    monkeypatch.setattr(sys, "argv", options)
    monkeypatch.setattr(report_final_tests, "PREPARED_FILE", tmp_path / "images.csv")
    (tmp_path / "images.csv").write_text("file_name,label,source_or_tool,group,split\n")
    assert report_final_tests.main() == 0
    rows = report_final_tests.read_rows(tmp_path / "out" / "final-scores.csv")
    first, second = rows[:2]
    assert (first["ai_found"], first["real_wrongly_called_ai"]) == ("80.0", "0.0")
    assert (second["f1"], second["range_low"], second["range_high"]) == ("100.0", "100.0", "100.0")
    app = report_final_tests.read_rows(tmp_path / "out" / "final-app-answers.csv")[0]
    assert (app["answered"], app["right_when_answered"]) == ("90.0", "100.0")
