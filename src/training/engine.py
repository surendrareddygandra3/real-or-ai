"""Train one model, and save it after every round.

One round (epoch) means that the model has seen every training image once.
"""

import csv
import math
import random
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import accuracy_score, f1_score
from torch import nn
from torch.utils.data import DataLoader

from src.common.config import SEED
from src.common.logger import get_logger
from src.models import create_model
from src.models.files import save_model, save_safely
from src.training.dataset import PreparedImages, normalise

logger = get_logger(__name__)


@dataclass(frozen=True)
class Settings:
    """Everything that can change the result of a training. Both models use the same values."""

    model: str
    epochs: int = 3
    batch_size: int = 32
    # The CNN already knows general images, so it changes slowly. The new layers learn faster
    backbone_rate: float = 1e-4
    new_layers_rate: float = 1e-3
    weight_decay: float = 1e-2
    # Stop after this many rounds without a better score. None = always do every round
    patience: int | None = None
    seed: int = SEED
    pretrained: bool = True
    start_from: str | None = None  # a trained model file. None = start with the pretrained CNN
    limit: int | None = None  # use only some images, for a quick test


def train(settings: Settings, data: Path, output: Path, workers: int = 0) -> dict:
    """Train a model and return the details of its best round.

    Files in the output folder: <model>.pt (best round), <model>-last.pt (to continue
    after a stop) and <model>-history.csv (scores of every round).
    """
    device = "cuda" if torch.cuda.is_available() else "cpu"
    output.mkdir(parents=True, exist_ok=True)
    best_file = output / f"{settings.model}.pt"
    last_file = output / f"{settings.model}-last.pt"

    limit = settings.limit
    train_images = PreparedImages(data, "train", training=True, damaged=True, limit=limit)
    check_images = PreparedImages(data, "validation", training=False, limit=limit)
    # The same images, compressed and blurred like photos from chat apps
    damaged_images = PreparedImages(data, "validation", training=False, damaged=True, limit=limit)
    logger.info("Training images: %s", dict(train_images.counts))
    logger.info("Validation images: %s", dict(check_images.counts))
    logger.info("Settings: %s", asdict(settings))
    logger.info("Running on: %s", torch.cuda.get_device_name() if device == "cuda" else "CPU")

    order = torch.Generator()
    options = {"batch_size": settings.batch_size, "num_workers": workers}
    options |= {"pin_memory": device == "cuda", "persistent_workers": workers > 0}
    train_loader = DataLoader(
        train_images, shuffle=True, drop_last=True, generator=order, **options
    )
    check_loader = DataLoader(check_images, **options)
    damaged_loader = DataLoader(damaged_images, **options)
    if not len(train_loader):
        raise ValueError("The batch size is bigger than the number of training images")

    torch.manual_seed(settings.seed)
    model = _first_model(settings).to(device)
    optimizer = torch.optim.AdamW(_learning_rates(model, settings))
    total_steps = settings.epochs * len(train_loader)
    schedule = torch.optim.lr_scheduler.LambdaLR(optimizer, lambda s: _rate_at(s, total_steps))
    # Makes training on a GPU faster by using shorter numbers where that is safe
    scaler = torch.amp.GradScaler(device, enabled=device == "cuda")
    parts = {"model": model, "optimizer": optimizer, "schedule": schedule, "scaler": scaler}

    history: list[dict] = []
    if last_file.exists():
        history = _continue(last_file, settings, parts)

    for epoch in range(len(history) + 1, settings.epochs + 1):
        if _should_stop(history, settings.patience):
            logger.info("Stopped early: no better score in %d rounds", settings.patience)
            break
        # A start value for each round, so a continued training gives the same result
        torch.manual_seed(settings.seed + epoch)
        order.manual_seed(settings.seed + epoch)
        random.seed(settings.seed + epoch)

        start = time.perf_counter()
        train_loss = train_one_round(train_loader, device=device, **parts)
        train_seconds = time.perf_counter() - start
        scores = evaluate(model, check_loader, device)
        damaged = evaluate(model, damaged_loader, device)
        scores |= {f"damaged_{name}": value for name, value in damaged.items()}
        history.append(
            {
                "epoch": epoch,
                "train_loss": round(train_loss, 4),
                **{name: round(value, 4) for name, value in scores.items()},
                "train_seconds": round(train_seconds, 1),
                "total_seconds": round(time.perf_counter() - start, 1),
            }
        )
        row = history[-1]
        logger.info(
            "Round %d of %d | loss %.3f | validation: loss %.3f, F1 %.1f, damaged F1 %.1f | %.0f s",
            *(epoch, settings.epochs, row["train_loss"], row["loss"]),
            *(row["f1"] * 100, row["damaged_f1"] * 100, row["total_seconds"]),
        )
        if "damaged_f1_new" in row:
            old, new = row["damaged_f1_old"] * 100, row["damaged_f1_new"] * 100
            logger.info("  damaged F1 | old images %.1f | new images %.1f", old, new)
        if best_round(history) == row:
            save_model(best_file, settings.model, model, {**row, "settings": asdict(settings)})
            logger.info("Best round so far. Saved %s", best_file.name)
        states = {name: part.state_dict() for name, part in parts.items()}
        save_safely({**states, "history": history, "settings": asdict(settings)}, last_file)
        _write_history(output / f"{settings.model}-history.csv", history)

    best = best_round(history)
    logger.info("Finished '%s'. Best round: %d, damaged F1 %.1f", *_summary(settings.model, best))
    return best


def train_one_round(
    loader: DataLoader,
    model: nn.Module,
    optimizer: torch.optim.Optimizer,
    schedule: torch.optim.lr_scheduler.LRScheduler,
    scaler: torch.amp.GradScaler,
    device: str,
) -> float:
    """Show every training image once, and return the average loss (lower is better)."""
    model.train()
    measure = nn.BCEWithLogitsLoss()
    total = 0.0
    for step, (images, labels) in enumerate(loader, start=1):
        images = normalise(images.to(device, non_blocking=True))
        labels = labels.to(device, dtype=torch.float32, non_blocking=True)
        with torch.autocast(device, enabled=scaler.is_enabled()):
            loss = measure(model(images), labels)
        if not torch.isfinite(loss):
            raise RuntimeError(f"Training failed: the loss became {loss.item()} at step {step}")

        optimizer.zero_grad(set_to_none=True)
        scaler.scale(loss).backward()
        scaler.unscale_(optimizer)
        # Very large changes can ruin the model, so they are cut
        nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        scale_before = scaler.get_scale()
        scaler.step(optimizer)
        scaler.update()
        # A smaller scale means the step was skipped because its numbers were too big.
        # The learning speed must then wait too
        if scaler.get_scale() >= scale_before:
            schedule.step()

        total += loss.item()
        if step % max(1, len(loader) // 4) == 0:
            logger.info("  step %d of %d | loss %.3f", step, len(loader), loss.item())
    return total / len(loader)


@torch.inference_mode()
def evaluate(model: nn.Module, loader: DataLoader, device: str) -> dict[str, float]:
    """Return the loss, accuracy and F1 score on images that the model did not learn from.

    When the images have parts (old and new), every part also gets its own F1 score.
    """
    model.eval()
    scores, labels = [], []
    for images, batch_labels in loader:
        with torch.autocast(device, enabled=device == "cuda"):
            scores.append(model(normalise(images.to(device))).float().cpu())
        labels.append(batch_labels.float())
    all_scores, all_labels = torch.cat(scores), torch.cat(labels)
    answers = (all_scores > 0).int().numpy()  # above 0 means AI
    truth = all_labels.int().numpy()
    result = {
        "loss": nn.functional.binary_cross_entropy_with_logits(all_scores, all_labels).item(),
        "accuracy": float(accuracy_score(truth, answers)),
        "f1": float(f1_score(truth, answers, average="macro")),
    }
    parts = np.array(loader.dataset.parts)
    for name in sorted(set(parts) - {""}):
        chosen = parts == name
        result[f"f1_{name}"] = float(f1_score(truth[chosen], answers[chosen], average="macro"))
    return result


def best_round(history: list[dict]) -> dict:
    """Return the round with the highest F1 on damaged images.

    People often upload damaged photos. If two rounds are equal, the lower loss wins.
    """
    return max(history, key=lambda row: (row["damaged_f1"], -row["damaged_loss"]))


def _summary(name: str, best: dict) -> tuple[str, int, float]:
    return name, best["epoch"], best["damaged_f1"] * 100


def _first_model(settings: Settings) -> nn.Module:
    """Return the model as it is before the first round."""
    if settings.start_from is None:
        return create_model(settings.model, settings.pretrained)
    saved = torch.load(settings.start_from, map_location="cpu", weights_only=True)
    if saved["name"] != settings.model:
        raise ValueError(f"{settings.start_from} is a '{saved['name']}', not '{settings.model}'")
    model = create_model(settings.model, pretrained=False)
    model.load_state_dict(saved["weights"])
    logger.info("Starting from the trained model %s", settings.start_from)
    return model


def _learning_rates(model: nn.Module, settings: Settings) -> list[dict]:
    """Put the layers in two groups: the CNN that already learned, and the new layers."""
    known, new = [], []
    for name, values in model.named_parameters():
        is_new = not name.startswith(("network.", "backbone.")) or ".classifier." in name
        (new if is_new else known).append(values)
    decay = settings.weight_decay
    return [
        {"params": known, "lr": settings.backbone_rate, "weight_decay": decay},
        {"params": new, "lr": settings.new_layers_rate, "weight_decay": decay},
    ]


def _rate_at(step: int, total_steps: int) -> float:
    """Start gently in the first 10% of the steps, then slow down along a cosine curve."""
    warm_up = max(1, total_steps // 10)
    if step < warm_up:
        return (step + 1) / warm_up
    progress = (step - warm_up) / max(1, total_steps - warm_up)
    return 0.5 * (1 + math.cos(math.pi * min(1.0, progress)))


def _should_stop(history: list[dict], patience: int | None) -> bool:
    if patience is None or not history:
        return False
    return history[-1]["epoch"] - best_round(history)["epoch"] >= patience


def _continue(last_file: Path, settings: Settings, parts: dict) -> list[dict]:
    """Load a training that was stopped, and return its history."""
    saved = torch.load(last_file, map_location="cpu", weights_only=True)
    # Patience only decides when to stop. It does not change the rounds already done
    if saved["settings"] | {"patience": None} != asdict(settings) | {"patience": None}:
        raise ValueError(
            f"{last_file.name} was made with other settings. Use another output folder, "
            "or delete it to start again"
        )
    for name, part in parts.items():
        part.load_state_dict(saved[name])
    logger.info("Continuing after round %d", len(saved["history"]))
    return saved["history"]


def _write_history(path: Path, history: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, history[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(history)
