"""Logging to the screen and to a file, with a run ID on every line."""

import logging
import os
import subprocess
import sys
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path
from uuid import uuid4

from src.common.config import LOGS_DIR, PROJECT_ROOT

LOG_FORMAT = "%(asctime)s | %(levelname)-7s | %(run_id)s | %(name)s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
MAX_BYTES = 5 * 1024 * 1024
BACKUP_COUNT = 5
# These libraries log many details, such as every web request with its long address
QUIET_LIBRARIES = ("httpx", "httpx2", "open_clip")

# Handlers added by setup_logging, so a second call replaces them
_handlers: list[logging.Handler] = []


class _RunIdFilter(logging.Filter):
    """Adds the run ID to every log line."""

    def __init__(self, run_id: str) -> None:
        super().__init__()
        self.run_id = run_id

    def filter(self, record: logging.LogRecord) -> bool:
        record.run_id = self.run_id
        return True


def get_logger(name: str) -> logging.Logger:
    """Return the logger of a module. Call it with __name__."""
    return logging.getLogger(name)


def setup_logging(program: str, logs_dir: Path = LOGS_DIR) -> str:
    """Start logging to the screen and to logs/<program>.log, and return the run ID.

    Call it once, when a program starts. LOG_LEVEL sets the level (default INFO).
    """
    level = os.environ.get("LOG_LEVEL", "INFO").upper()
    if level not in logging.getLevelNamesMapping():
        raise ValueError(f"LOG_LEVEL is '{level}'. Use DEBUG, INFO, WARNING or ERROR.")

    run_id = f"{datetime.now():%m%d-%H%M%S}-{uuid4().hex[:4]}"
    logs_dir.mkdir(parents=True, exist_ok=True)

    root = logging.getLogger()
    # Remove the old handlers, otherwise every line would appear twice
    for handler in _handlers:
        root.removeHandler(handler)
        handler.close()
    _handlers.clear()

    _handlers.append(logging.StreamHandler(sys.stdout))
    _handlers.append(
        RotatingFileHandler(
            logs_dir / f"{program}.log",
            maxBytes=MAX_BYTES,
            backupCount=BACKUP_COUNT,
            encoding="utf-8",
        )
    )
    for handler in _handlers:
        handler.setFormatter(logging.Formatter(LOG_FORMAT, DATE_FORMAT))
        handler.addFilter(_RunIdFilter(run_id))
        root.addHandler(handler)
    root.setLevel(level)
    for name in QUIET_LIBRARIES:
        logging.getLogger(name).setLevel(logging.WARNING)

    sys.excepthook = _log_crash
    get_logger(__name__).info("Started '%s' on Git %s", program, _git_version())
    return run_id


def _log_crash(error_type, error, traceback) -> None:
    """Save the full error when a program crashes."""
    # Ctrl+C is the user stopping the program, not a crash
    if issubclass(error_type, KeyboardInterrupt):
        get_logger(__name__).warning("Stopped by the user")
        return
    get_logger(__name__).critical("Program crashed", exc_info=(error_type, error, traceback))


def _git_version() -> str:
    """Return the Git branch and commit, so a log can be traced to its code."""

    def git(*args: str) -> str:
        result = subprocess.run(
            ["git", *args], cwd=PROJECT_ROOT, capture_output=True, text=True, timeout=10, check=True
        )
        return result.stdout.strip()

    try:
        version = f"{git('branch', '--show-current')}@{git('rev-parse', '--short', 'HEAD')}"
        # Uncommitted changes mean the commit alone does not describe the code
        return f"{version} (with uncommitted changes)" if git("status", "--porcelain") else version
    except (OSError, subprocess.SubprocessError):
        return "unknown"  # for example, on Kaggle or in the delivered app
