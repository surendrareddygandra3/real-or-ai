"""Turn the two models of the app into the light format for the backend.

Run from the project folder: python -m scripts.convert_models
"""

import argparse
import logging
import sys
from pathlib import Path

from src.common.config import LIGHT_MODELS_DIR, MODELS_DIR
from src.common.logger import get_logger, setup_logging
from src.evaluation.fingerprint import NEW_MODELS_LOCK_FILE, fingerprint, require_unchanged
from src.light.convert import convert
from src.models import MODEL_CLASSES
from src.models.files import load_model

logger = get_logger("scripts.convert_models")


def main() -> int:
    """Convert both models, after checking that they are the ones that took the new exam."""
    parser = argparse.ArgumentParser(description="Turn the app models into the light format")
    parser.add_argument("--output", type=Path, default=LIGHT_MODELS_DIR)
    options = parser.parse_args()
    setup_logging("convert_models")
    for name in ("onnx_ir", "onnxscript"):  # they write hundreds of small notes
        logging.getLogger(name).setLevel(logging.WARNING)
    for kind in MODEL_CLASSES:
        name = f"{kind}.pt"
        require_unchanged(f"model new {name}", MODELS_DIR, [name], NEW_MODELS_LOCK_FILE)
        model, details = load_model(MODELS_DIR / name)
        path = options.output / f"{kind}.onnx"
        # The fingerprint shows later which trained model this file was made from
        convert(model, details["temperature"], path, {"made_from": fingerprint(MODELS_DIR, [name])})
        before, after = (file.stat().st_size / 1e6 for file in (MODELS_DIR / name, path))
        logger.info("[6.1] %s: %.1f MB, before %.1f MB", path.name, after, before)
    return 0


if __name__ == "__main__":
    sys.exit(main())
