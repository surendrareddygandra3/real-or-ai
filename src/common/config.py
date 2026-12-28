"""Folders and settings used across the project."""

from pathlib import Path

# config.py is in src/common/, so the project folder is two levels above it
PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data"
ORIGINAL_DIR = DATA_DIR / "original"
PREPARED_DIR = DATA_DIR / "prepared"
SOURCES_FILE = DATA_DIR / "sources.csv"
LEFT_OUT_FILE = DATA_DIR / "left_out.csv"  # bad images, each with a reason
PREPARED_FILE = PREPARED_DIR / "images.csv"  # lists the prepared images and their groups
MEASUREMENTS_FILE = DATA_DIR / "measurements.csv"  # sharpness, colours and more
DESCRIPTIONS_FILE = DATA_DIR / "descriptions.npz"  # what CLIP sees in each image
REAL_LIFE_DIR = DATA_DIR / "real-life"  # own photos and new AI images, private
NEW_EXAM_DIR = DATA_DIR / "new-exam"  # exam of the second round, never for training
NEW_TRAINING_DIR = DATA_DIR / "new-training"  # images added in the second round
PHONE_PHOTOS_FILE = DATA_DIR / "phone_photos.csv"  # where each phone photo came from
PHONE_LIST_FILE = DATA_DIR / "phone_list.csv"  # links of phone photos for the second round
NEW_EXAM_FILE = DATA_DIR / "new_exam_photos.csv"  # where its phone photos came from
NEW_TRAINING_FILE = DATA_DIR / "new_training_images.csv"  # the new training images
UPLOAD_DIR = DATA_DIR / "upload"  # zip files for Kaggle
DOWNLOAD_DIR = DATA_DIR / "download"  # collection files, removed after use
MODELS_DIR = PROJECT_ROOT / "models"  # cnn.pt and hybrid.pt here are the ones in the app
OLD_MODELS_DIR = MODELS_DIR / "first-round"  # the app models before the second round
NEW_MODELS_DIR = MODELS_DIR / "second-round"  # where the app models of now came from
LIGHT_MODELS_DIR = MODELS_DIR / "light"  # the app models in a light format, for the backend
RESULTS_DIR = PROJECT_ROOT / "results"
LOGS_DIR = PROJECT_ROOT / "logs"
STORAGE_DIR = PROJECT_ROOT / "storage"  # accounts and photos of the app, private
DATABASE_FILE = STORAGE_DIR / "app.db"
WEBSITE_DIR = PROJECT_ROOT / "frontend" / "dist"  # the finished website
DOCS_IMAGES_DIR = PROJECT_ROOT / "docs" / "images"  # pictures of the guides and reports

# Columns of sources.csv, in order
SOURCES_COLUMNS = ["file_name", "label", "source_or_tool", "link", "licence"]

# Both models take square images of this width and height, in pixels
IMAGE_SIZE = 320

# Prepared images are a little bigger, so that training can crop them in different places
PREPARED_SIZE = 384

# Images are cleaned and compared at this size. Smaller photos are refused
SMALL_SIZE = 256

# Start value for random choices, so that every run gives the same result
SEED = 42
