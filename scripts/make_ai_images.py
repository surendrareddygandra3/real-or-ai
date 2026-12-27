"""Make AI images like phone photos with one free AI tool. Needs a GPU, so run it on Kaggle.

Run from the project folder: python -m scripts.make_ai_images --tool flux2-klein --output images
"""

import argparse
import gc
import random
import sys
from pathlib import Path

import torch
from diffusers import DiffusionPipeline, ErnieImagePipeline, PipelineQuantizationConfig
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
    # Only for the exam of the second round, never for training
    "ernie-image-turbo": (
        "baidu/ERNIE-Image-Turbo",
        "bc68c81e2a1730a394d5fc9fae70713dee940140",
        {"num_inference_steps": 8, "guidance_scale": 1.0},
    ),
}
# Tools that are too big for one Kaggle GPU. Their image part is loaded with 4-bit numbers,
# because 8-bit numbers are much slower on this GPU
BIG = ["ernie-image-turbo"]
# ERNIE has a part that rewrites prompts. It is left out, so that the prompts stay simple
LEFT_OUT = {"ernie-image-turbo": {"pe": None, "pe_tokenizer": None}}
# Only its own class can leave parts out. The general class would load them anyway
OWN_CLASS = {"ernie-image-turbo": ErnieImagePipeline}
SIZE = 1024


def read_with_tool(loader: type, name: str, version: str, prompts: list, left_out: dict) -> list:
    """Turn the prompts into numbers with the text part of the tool."""
    pipeline = loader.from_pretrained(
        name, revision=version, torch_dtype=torch.bfloat16, transformer=None, vae=None, **left_out
    ).to("cuda")
    with torch.inference_mode():
        numbers = [pipeline.encode_prompt(prompt, device="cuda")[0] for prompt in prompts]
    # Some tools keep their text part in memory. This removes its weights for sure
    pipeline.text_encoder.to("meta")
    return numbers


def use_fast_numbers() -> None:
    """Calculate with float16, because the free Kaggle GPU (T4) is slow with bfloat16.

    Some values of Z-Image are too large for float16. Those layers use bfloat16 again.
    """
    attention = functional.scaled_dot_product_attention
    linear = functional.linear

    def fast_attention(query, key, value, **settings):
        if query.dtype != torch.bfloat16:
            return attention(query, key, value, **settings)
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


def undo_ernie_form(raw: torch.Tensor, decoder: torch.nn.Module) -> torch.Tensor:
    """Bring raw ERNIE images back to the form that the decoder needs."""
    raw = raw.float()
    numbers = decoder.bn
    raw = raw * torch.sqrt(numbers.running_var.view(1, -1, 1, 1).to(raw) + 1e-5)
    raw = raw + numbers.running_mean.view(1, -1, 1, 1).to(raw)
    count, channels, height, width = raw.shape
    raw = raw.reshape(count, channels // 4, 2, 2, height, width).permute(0, 1, 4, 2, 5, 3)
    return raw.reshape(count, channels // 4, height * 2, width * 2)


def is_empty(image: Image.Image) -> bool:
    """Tell if an image has only one colour, such as black. Then the calculation failed."""
    return max(ImageStat.Stat(image).stddev) < 2


def empty_gpu() -> None:
    """Free the GPU memory of parts that are not used any more."""
    gc.collect()
    torch.cuda.empty_cache()


def main() -> int:
    """Make one image for every prompt. Images that already exist are skipped."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tool", choices=TOOLS, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--prompts", default="real-life-set.md", help="guide in docs with prompts")
    parser.add_argument("--count", type=int, help="make only the first images, for a trial")
    parser.add_argument(
        "--part", type=int, nargs="+", default=[0], help="parts of the prompts, from 0"
    )
    parser.add_argument("--parts", type=int, default=1, help="split the prompts for more GPUs")
    parser.add_argument("--size", type=int, default=SIZE, help="width and height in pixels")
    options = parser.parse_args()
    setup_logging("make_ai_images")

    prompts = read_prompts(PROJECT_ROOT / "docs" / options.prompts)
    folder = options.output / options.tool
    folder.mkdir(parents=True, exist_ok=True)
    todo = [
        (number, folder / f"{file_name}.png", prompt)
        for number, (file_name, prompt) in enumerate(prompts.items())
        if number % options.parts in options.part and not (folder / f"{file_name}.png").exists()
    ]
    # In mixed order, so that every type is there when the time is over
    todo.sort(key=lambda item: random.Random(item[0]).random())
    todo = todo[: options.count]
    name, version, settings = TOOLS[options.tool]
    left_out = LEFT_OUT.get(options.tool, {})
    loader = OWN_CLASS.get(options.tool, DiffusionPipeline)

    # The whole tool does not fit on the GPU, so its three parts work one after the other.
    # Part 1 reads all prompts
    logger.info("[3.7] %s | reading %d prompts", options.tool, len(todo))
    use_fast_numbers()
    numbers = read_with_tool(loader, name, version, [prompt for _, _, prompt in todo], left_out)
    empty_gpu()
    left = torch.cuda.memory_allocated() / 1e9
    logger.info("[3.7] %s | %.1f GB still used after reading", options.tool, left)

    # Part 2 makes all images in a small raw form
    logger.info("[3.7] %s | loading the image part", options.tool)
    small_numbers = PipelineQuantizationConfig(
        quant_backend="bitsandbytes_4bit",
        quant_kwargs={
            "load_in_4bit": True,
            "bnb_4bit_quant_type": "nf4",
            "bnb_4bit_compute_dtype": torch.bfloat16,
        },
        components_to_quantize=["transformer"],
    )
    pipeline = loader.from_pretrained(
        name,
        revision=version,
        torch_dtype=torch.bfloat16,
        text_encoder=None,
        tokenizer=None,
        quantization_config=small_numbers if options.tool in BIG else None,
        **left_out,
    ).to("cuda")
    pipeline.set_progress_bar_config(disable=True)
    used = torch.cuda.memory_allocated() / 1e9
    logger.info("[3.7] %s | the image part uses %.1f GB", options.tool, used)
    raw_images = []
    for (number, _, _), prompt in zip(todo, numbers, strict=True):
        start = torch.Generator("cpu").manual_seed(SEED + number)
        result = pipeline(
            prompt_embeds=[prompt] if options.tool in BIG else prompt,
            height=options.size,
            width=options.size,
            generator=start,
            output_type="latent",
            **settings,
        )
        raw_images.append(result.images)
        logger.info("[3.7] %s | %d of %d images", options.tool, len(raw_images), len(todo))

    # Part 3 turns the raw images into normal ones
    decoder, processor = pipeline.vae, pipeline.image_processor
    del pipeline
    empty_gpu()
    decoder.to(torch.float32)
    for (_, path, _), raw in zip(todo, raw_images, strict=True):
        if options.tool == "z-image-turbo":  # FLUX.2 klein does this step itself
            raw = raw / decoder.config.scaling_factor + decoder.config.shift_factor
        elif options.tool == "ernie-image-turbo":
            raw = undo_ernie_form(raw, decoder)
        with torch.inference_mode():
            image = processor.postprocess(decoder.decode(raw.float()).sample)[0]
        if is_empty(image):
            raise RuntimeError(f"The image {path.name} is empty")
        image.save(path)
    logger.info("[3.7] %s | Finished: %d images saved", options.tool, len(todo))
    return 0


if __name__ == "__main__":
    sys.exit(main())
