"""Mix trained models with the same models after more training, and save every mix.

A model that learns new images forgets a little about the old ones. A mix of its numbers
from before and after can keep both. Takes a few seconds, without a GPU.
Example: python -m scripts.mix_models --before <folder> --after <folder> --output <folder>
"""

import argparse
import sys
from pathlib import Path

from src.common.logger import get_logger, setup_logging
from src.models.files import mix_models, save_model

logger = get_logger(__name__)


def read_options() -> argparse.Namespace:
    """Read the options typed after the program name."""
    parser = argparse.ArgumentParser(description="Mix models from before and after a training")
    parser.add_argument("--before", type=Path, required=True, help="folder with <name>/<model>.pt")
    parser.add_argument("--after", type=Path, required=True, help="the same models, trained more")
    parser.add_argument("--output", type=Path, required=True, help="folder for the mixed models")
    parser.add_argument(
        "--shares",
        type=int,
        nargs="+",
        default=range(0, 101, 10),
        help="how many percent of the mix come from the model after the training",
    )
    return parser.parse_args()


def main() -> int:
    """Save one model for every share."""
    options = read_options()
    setup_logging("mix_models")
    files = [path for path in options.after.glob("*/*.pt") if not path.stem.endswith("-last")]
    if not files:
        raise FileNotFoundError(f"No trained models in {options.after}")
    for after in sorted(files):
        name = after.parent.name
        before = options.before / name / after.name
        for share in options.shares:
            model = mix_models(before, after, share / 100)
            path = options.output / f"{name}-mix-{share:03}" / after.name
            save_model(path, after.stem, model, {"mix": share, "training": name})
        logger.info("%s: %d mixes saved", name, len(options.shares))
    return 0


if __name__ == "__main__":
    sys.exit(main())
