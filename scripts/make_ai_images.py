"""Make the AI images of the real-life set with one free AI tool. Needs a GPU, so run it on Kaggle.

Run from the project folder: python -m scripts.make_ai_images --tool flux2-klein --output images
"""

import argparse
import gc
import sys
from pathlib import Path

import torch
from diffusers import DiffusionPipeline
from PIL import Image, ImageStat
from torch.nn import functional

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


def read_with_tool(name: str, version: str, prompts: list[str]) -> list:
    """Turn the prompts into numbers with the text part of the tool."""
    pipeline = DiffusionPipeline.from_pretrained(
        name, revision=version, torch_dtype=torch.bfloat16, transformer=None, vae=None
    ).to("cuda")
    with torch.inference_mode():
        return [pipeline.encode_prompt(prompt, device="cuda")[0] for prompt in prompts]


def use_fast_numbers() -> None:
    """Calculate with float16, because the free Kaggle GPU (T4) is slow with bfloat16.

    Some values of Z-Image are too large for float16. Those layers use bfloat16 again.
    """
    attention = functional.scaled_dot_product_attention
    linear = functional.linear

    def fast_attention(query, key, value, **settings):
        return attention(query.half(), key.half(), value.half(), **settings).to(query.dtype)

    def fast_linear(values, weight, bias=None):
        if values.dtype != torch.bfloat16:
            return linear(values, weight, bias)
        result = linear(values.half(), weight.half(), None if bias is None else bias.half())
        if torch.isfinite(result).all():
            return result.to(values.dtype)
        return linear(values, weight, bias)

    functional.scaled_dot_product_attention = fast_attention
    functional.linear = fast_linear


def is_empty(image: Image.Image) -> bool:
    """Tell if an image has only one colour, such as black. Then the calculation failed."""
    return max(ImageStat.Stat(image).stddev) < 2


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
    # The whole tool does not fit on the GPU. So the text part reads all prompts first,
    # leaves the GPU, and then the image part makes all images
    logger.info("[3.7] %s | reading the prompts", options.tool)
    numbers = read_with_tool(name, version, list(prompts.values()))
    gc.collect()
    torch.cuda.empty_cache()
    logger.info("[3.7] %s | loading the image part", options.tool)
    use_fast_numbers()
    pipeline = DiffusionPipeline.from_pretrained(
        name, revision=version, torch_dtype=torch.bfloat16, text_encoder=None, tokenizer=None
    )
    # Some image parts leave no room for the last step, so only the part in use is on the GPU
    pipeline.enable_model_cpu_offload()
    pipeline.set_progress_bar_config(disable=True)

    for number, (file_name, prompt) in enumerate(zip(prompts, numbers, strict=True)):
        path = folder / f"{file_name}.png"
        if not path.exists():
            start = torch.Generator("cpu").manual_seed(SEED + number)
            image = pipeline(
                prompt_embeds=prompt, height=SIZE, width=SIZE, generator=start, **settings
            ).images[0]
            if is_empty(image):
                raise RuntimeError(f"The image {file_name} is empty")
            image.save(path)
        logger.info("[3.7] %s | %d of %d images", options.tool, number + 1, len(prompts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
