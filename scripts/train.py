"""Train one model.

Example: python -m scripts.train --model cnn --epochs 3
Teach a trained model more: python -m scripts.train --model cnn --start-from models/cnn.pt
Quick test without a GPU: python -m scripts.train --model cnn --epochs 1 --limit 32 --from-scratch
"""

import argparse
import sys
from pathlib import Path

from src.common.config import MODELS_DIR, PREPARED_DIR, SEED
from src.common.logger import setup_logging
from src.models import MODEL_CLASSES
from src.training.engine import Settings, train


def read_options() -> argparse.Namespace:
    """Read the options typed after the program name."""
    parser = argparse.ArgumentParser(description="Train one model")
    parser.add_argument("--model", required=True, choices=MODEL_CLASSES)
    parser.add_argument("--epochs", type=int, default=3, help="number of rounds")
    parser.add_argument("--batch-size", type=int, default=32, help="images shown at once")
    parser.add_argument("--seed", type=int, default=SEED, help="start value for random choices")
    parser.add_argument("--start-from", type=Path, help="a trained model that learns more")
    parser.add_argument("--backbone-rate", type=float, default=Settings.backbone_rate)
    parser.add_argument("--new-layers-rate", type=float, default=Settings.new_layers_rate)
    parser.add_argument("--data", type=Path, default=PREPARED_DIR, help="folder with images.csv")
    parser.add_argument("--output", type=Path, default=MODELS_DIR / "trial")
    parser.add_argument("--workers", type=int, default=0, help="programs that load images")
    parser.add_argument("--limit", type=int, help="use only this many images, for a quick test")
    parser.add_argument(
        "--from-scratch", action="store_true", help="do not download the pretrained CNN"
    )
    return parser.parse_args()


def main() -> int:
    """Train the chosen model."""
    options = read_options()
    setup_logging(f"train_{options.model}")
    settings = Settings(
        model=options.model,
        epochs=options.epochs,
        batch_size=options.batch_size,
        backbone_rate=options.backbone_rate,
        new_layers_rate=options.new_layers_rate,
        seed=options.seed,
        pretrained=not options.from_scratch,
        start_from=str(options.start_from) if options.start_from else None,
        limit=options.limit,
    )
    train(settings, options.data, options.output, options.workers)
    return 0


if __name__ == "__main__":
    sys.exit(main())
