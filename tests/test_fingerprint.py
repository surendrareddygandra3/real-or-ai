"""Tests for the fingerprints of files."""

from src.evaluation.fingerprint import fingerprint


def test_same_files_give_the_same_code_in_any_order(tmp_path):
    (tmp_path / "a.jpg").write_bytes(b"one")
    (tmp_path / "b.jpg").write_bytes(b"two")
    assert fingerprint(tmp_path, ["a.jpg", "b.jpg"]) == fingerprint(tmp_path, ["b.jpg", "a.jpg"])


def test_any_change_gives_another_code(tmp_path):
    (tmp_path / "a.jpg").write_bytes(b"one")
    (tmp_path / "b.jpg").write_bytes(b"two")
    before = fingerprint(tmp_path, ["a.jpg", "b.jpg"])
    assert fingerprint(tmp_path, ["a.jpg"]) != before  # an image is missing
    (tmp_path / "b.jpg").write_bytes(b"twp")
    assert fingerprint(tmp_path, ["a.jpg", "b.jpg"]) != before  # an image was changed
