"""Correct the confidence of a trained model, so that "90% sure" is right about 9 times in 10.

Trained models are often too sure of themselves. Dividing every score by one number, the
temperature, corrects this. It never changes an answer, only how sure the model is.
"""

import torch
from torch import nn

GROUPS = 10  # the answers are compared in groups of similar confidence


class CorrectedModel(nn.Module):
    """A trained model that divides its scores by its temperature."""

    def __init__(self, model: nn.Module, temperature: float) -> None:
        super().__init__()
        if temperature <= 0:
            raise ValueError(f"The temperature must be above 0, not {temperature}")
        self.model = model
        self.temperature = temperature

    def forward(self, images: torch.Tensor) -> torch.Tensor:
        """Return the corrected scores. Above 0 means AI."""
        return self.model(images) / self.temperature


def find_temperature(scores: torch.Tensor, labels: torch.Tensor) -> float:
    """Return the temperature that fits the scores best. Above 1 = the model was too sure.

    Scores are the model's numbers before they become a chance. Labels: 1 = AI, 0 = real.
    """
    scores, labels = scores.double(), labels.double()
    # Searching for its logarithm keeps the temperature above 0
    log_temperature = torch.zeros(1, dtype=torch.double, requires_grad=True)
    search = torch.optim.LBFGS([log_temperature], max_iter=100, line_search_fn="strong_wolfe")
    measure = nn.BCEWithLogitsLoss()

    def step() -> torch.Tensor:
        search.zero_grad()
        loss = measure(scores / log_temperature.exp(), labels)
        loss.backward()
        return loss

    search.step(step)
    return log_temperature.exp().item()


def confidence_error(scores: torch.Tensor, labels: torch.Tensor) -> float:
    """Return the average gap between how sure the model is and how often it is right.

    0.05 means: when it says 90%, it is right about 85% or 95% of the time.
    """
    chances = torch.sigmoid(scores.double())
    confidence = torch.maximum(chances, 1 - chances)  # from 0.5 (no idea) to 1 (fully sure)
    right = ((scores > 0) == (labels > 0.5)).double()
    group = ((confidence - 0.5) * 2 * GROUPS).long().clamp(max=GROUPS - 1)
    gap = 0.0
    for number in group.unique():
        inside = group == number
        gap += (confidence[inside].mean() - right[inside].mean()).abs().item() * inside.sum().item()
    return gap / len(scores)
