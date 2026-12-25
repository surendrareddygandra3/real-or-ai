"""Folders and settings used across the project."""

from pathlib import Path

# config.py is in src/common/, so the project folder is two levels above it
PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data"
ORIGINAL_DIR = DATA_DIR / "original"
PREPARED_DIR = DATA_DIR / "prepared"
SOURCES_FILE = DATA_DIR / "sources.csv"
MODELS_DIR = PROJECT_ROOT / "models"
RESULTS_DIR = PROJECT_ROOT / "results"
LOGS_DIR = PROJECT_ROOT / "logs"

# Columns of sources.csv, in order
SOURCES_COLUMNS = ["file_name", "label", "source_or_tool", "link", "licence"]

# Both models take square images of this width and height, in pixels
IMAGE_SIZE = 224
