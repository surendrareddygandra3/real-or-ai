"""Tests for the scores of the page "How it works"."""

import csv

from src.common.config import RESULTS_DIR


def test_the_scores_are_the_ones_of_our_tests(start_server):
    result = start_server().get("/api/scores").json()  # no login needed
    assert result["best_model"] == "cnn"
    assert result["sure_from"] == 0.7
    tests = {test["test"]: test for test in result["tests"]}
    assert len(tests) == 7
    with (RESULTS_DIR / "new-exam-results.csv").open(encoding="utf-8") as file:
        rows = {row["model"]: row for row in csv.DictReader(file) if row["images"] == "as they are"}
    for kind in ("cnn", "hybrid"):
        assert tests["New exam"][kind]["f1"] == float(rows[f"new-{kind}"]["f1"])
        assert tests["New exam"][kind]["ai_found"] == float(rows[f"new-{kind}"]["ai_found"])
    for test in tests.values():
        app = test["app"]
        assert abs(app["right"] + app["not_sure"] + app["wrong"] - 100) < 0.25
