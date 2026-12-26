"""Make the AI images of the real-life set with one free AI tool. Needs a GPU, so run it on Kaggle.

Run from the project folder: python -m scripts.make_ai_images --tool flux2-klein --output images
"""

import argparse
import sys
from pathlib import Path

import torch
from diffusers import DiffusionPipeline

from src.common.config import PROJECT_ROOT, SEED
from src.common.logger import get_logger, setup_logging
from src.data.real_life import read_prompts

logger = get_logger("scripts.make_ai_images")

# Collection, fixed version, and the settings from the page of each tool
TOOLS = {
    "z-image-turbo": (
        "Tongyi-MAI/Z-Image-Turbo",
        "f332072aa78be7aecdf3ee76d5c247082da564a6",
        {"num_inference_steps": 9, "guidance_scale": 0.0},
    ),
    "flux2-klein": (
        "black-forest-labs/FLUX.2-klein-4B",
        "e7b7dc27f91deacad38e78976d1f2b499d76a294",
        {"num_inference_steps": 4, "guidance_scale": 1.0},
    ),
}
SIZE = 1024


def main() -> int:
    """Make one image for every prompt. Images that already exist are skipped."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tool", choices=TOOLS, required=True)
    parser.add_argument("--output", type=Path, required=True)
    options = parser.parse_args()
    setup_logging("make_ai_images")

    prompts = read_prompts(PROJECT_ROOT / "docs" / "real-life-set.md")
    folder = options.output / options.tool
    folder.mkdir(parents=True, exist_ok=True)
    name, version, settings = TOOLS[options.tool]
    logger.info("[3.7] Loading %s", name)
    pipeline = DiffusionPipeline.from_pretrained(name, revision=version, torch_dtype=torch.bfloat16)
    # The tool is bigger than the GPU memory, so only the part in use is on the GPU
    pipeline.enable_model_cpu_offload()
    pipeline.set_progress_bar_config(disable=True)

    for number, (file_name, prompt) in enumerate(prompts.items()):
        path = folder / f"{file_name}.png"
        if not path.exists():
            start = torch.Generator("cpu").manual_seed(SEED + number)
            # The prompt is named, because the first input of some tools is an image
            result = pipeline(prompt=prompt, height=SIZE, width=SIZE, generator=start, **settings)
            image = result.images[0]
            image.save(path)
        logger.info("[3.7] %s | %d of %d images", options.tool, number + 1, len(prompts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
