import logging
import sys

import pytest

from src.common.logger import get_logger, setup_logging


@pytest.fixture(autouse=True)
def restore_logging(monkeypatch):
    """Keep one test's log settings away from the others."""
    monkeypatch.delenv("LOG_LEVEL", raising=False)
    monkeypatch.setattr(sys, "excepthook", sys.excepthook)
    level = logging.getLogger().level
    yield
    logging.getLogger().setLevel(level)


def test_every_line_has_the_run_id(tmp_path):
    run_id = setup_logging("demo", tmp_path)
    get_logger("my.module").info("hello")
    lines = (tmp_path / "demo.log").read_text("utf-8").splitlines()
    assert all(run_id in line for line in lines)
    assert "my.module | hello" in lines[-1]


def test_second_setup_does_not_repeat_lines(tmp_path):
    first = setup_logging("demo", tmp_path)
    second = setup_logging("demo", tmp_path)
    get_logger("x").info("only once")
    text = (tmp_path / "demo.log").read_text("utf-8")
    assert first != second
    assert text.count("only once") == 1


def test_web_addresses_of_libraries_are_not_logged(tmp_path):
    setup_logging("demo", tmp_path)
    logging.getLogger("httpx2").info("GET https://example.com/secret-key")
    logging.getLogger("httpx2").warning("slow website")
    text = (tmp_path / "demo.log").read_text("utf-8")
    assert "secret-key" not in text
    assert "slow website" in text


def test_crash_is_saved_with_the_full_error(tmp_path):
    setup_logging("demo", tmp_path)
    try:
        raise ValueError("broken image")
    except ValueError:
        sys.excepthook(*sys.exc_info())
    text = (tmp_path / "demo.log").read_text("utf-8")
    assert "Program crashed" in text
    assert "Traceback" in text
    assert "ValueError: broken image" in text


def test_log_level_comes_from_the_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("LOG_LEVEL", "warning")
    setup_logging("demo", tmp_path)
    get_logger("x").info("hidden")
    get_logger("x").warning("shown")
    text = (tmp_path / "demo.log").read_text("utf-8")
    assert "hidden" not in text
    assert "shown" in text


def test_wrong_log_level_is_refused(tmp_path, monkeypatch):
    monkeypatch.setenv("LOG_LEVEL", "LOUD")
    with pytest.raises(ValueError, match="LOUD"):
        setup_logging("demo", tmp_path)
