"""Tests for the new exam, without using any image of the exam."""

import csv
import sys

import pytest

from scripts import new_exam, report_new_exam
from scripts.report_new_exam import scene_and_source
from src.evaluation import fingerprint as fingerprints


def test_the_exam_does_not_run_twice(tmp_path, monkeypatch):
    (tmp_path / "new-exam-scores.csv").write_text("already done")
    monkeypatch.setattr(sys, "argv", ["x", "--output", str(tmp_path)])
    with pytest.raises(FileExistsError, match="only once"):
        new_exam.main()


def test_the_new_models_are_locked_only_once(tmp_path, monkeypatch):
    for name in ("cnn.pt", "hybrid.pt"):
        (tmp_path / name).write_bytes(b"model")
    lock = tmp_path / "lock.csv"
    monkeypatch.setattr(new_exam, "NEW_MODELS_DIR", tmp_path)
    monkeypatch.setattr(new_exam, "NEW_MODELS_LOCK_FILE", lock)
    new_exam.lock_new_models()
    fingerprints.require_unchanged("model new cnn.pt", tmp_path, ["cnn.pt"], lock)
    (tmp_path / "cnn.pt").write_bytes(b"other")
    with pytest.raises(ValueError, match="Changed"):
        fingerprints.require_unchanged("model new cnn.pt", tmp_path, ["cnn.pt"], lock)
    with pytest.raises(FileExistsError, match="locked already"):
        new_exam.lock_new_models()


def test_a_wrong_rehearsal_stops_the_exam(tmp_path, monkeypatch):
    known = tmp_path / "known.csv"
    known.write_text("file_name,label,damaged,cnn-43,hybrid-43\na.jpg,1,0,2.0,3.0\n")
    monkeypatch.setattr(new_exam, "KNOWN_SCORES", known)
    row = {"file_name": "a.jpg", "damaged": 0, "old-cnn": "2.0004", "old-hybrid": "3.0"}
    new_exam.check_rehearsal([row])
    with pytest.raises(ValueError, match="went wrong"):
        new_exam.check_rehearsal([row | {"old-hybrid": "-3.0"}])


def test_photos_of_one_photographer_belong_together():
    accounts = {"phone/04-food/a.jpg": "Ann", "phone/08-dark/b.jpg": "Ann"}
    first = scene_and_source("phone/04-food/a.jpg", accounts)
    assert first == scene_and_source("shared/phone/08-dark/b.jpg", accounts)
    assert scene_and_source("shared/ai/krea-2-turbo/x.jpg", accounts) == ("ai x", "krea-2-turbo")


def test_the_tables_compare_old_and_new(tmp_path, monkeypatch):
    models = ["old-cnn", "new-cnn", "old-hybrid", "new-hybrid"]
    with (tmp_path / "new-exam-scores.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["file_name", "label", "damaged", *models])
        for damaged in (0, 1):
            for i in range(20):
                right = 9 if i % 2 else -9
                # The old models miss 4 of the 10 AI images, the new ones miss none
                old = -9 if i in (1, 3, 5, 7) else right
                folder = "ai/tool" if i % 2 else "phone/04-food"
                writer.writerow([f"{folder}/{i}.jpg", i % 2, damaged, old, right, old, right])
    monkeypatch.setattr(report_new_exam, "read_temperatures", lambda: dict.fromkeys(models, 1.0))
    options = ["x", "--scores", str(tmp_path), "--output", str(tmp_path / "out")]
    monkeypatch.setattr(sys, "argv", options)
    assert report_new_exam.main() == 0
    old, new = report_new_exam.read_rows(tmp_path / "out" / "new-exam-results.csv")[:2]
    assert (old["model"], old["ai_found"], old["right tool"]) == ("old-cnn", "60.0", "60.0")
    assert (new["f1"], new["real_wrongly_called_ai"]) == ("100.0", "0.0")
    app = report_new_exam.read_rows(tmp_path / "out" / "new-exam-app-answers.csv")
    assert [row["right_when_answered"] for row in app[:2]] == ["80.0", "100.0"]
