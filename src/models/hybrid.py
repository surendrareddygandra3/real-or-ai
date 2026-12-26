"""Model 2: a CNN followed by a Transformer that compares all parts of the photo."""

import timm
import torch
from torch import nn

from src.common.config import IMAGE_SIZE
from src.models.cnn import BACKBONE


class HybridDetector(nn.Module):
    """EfficientNet-B0 features, a small Transformer encoder and one output."""

    def __init__(
        self,
        pretrained: bool = True,
        embed_dim: int = 256,
        num_layers: int = 2,
        num_heads: int = 8,
        dropout: float = 0.1,
    ) -> None:
        super().__init__()
        # The same CNN as Model 1, without its final layer
        self.backbone = timm.create_model(
            BACKBONE, pretrained=pretrained, num_classes=0, global_pool=""
        )
        # The CNN shrinks the image 32 times: 320 / 32 = 10, so 10 x 10 = 100 pieces
        num_pieces = (IMAGE_SIZE // 32) ** 2

        # Make each piece smaller, so the Transformer stays light
        self.reduce = nn.Conv2d(self.backbone.num_features, embed_dim, kernel_size=1)

        # Tells the Transformer where each piece is in the photo
        self.position = nn.Parameter(torch.zeros(1, num_pieces, embed_dim))
        nn.init.trunc_normal_(self.position, std=0.02)

        layer = nn.TransformerEncoderLayer(
            d_model=embed_dim,
            nhead=num_heads,
            dim_feedforward=embed_dim * 4,
            dropout=dropout,
            activation="gelu",
            batch_first=True,
            norm_first=True,
        )
        self.transformer = nn.TransformerEncoder(layer, num_layers, enable_nested_tensor=False)
        self.head = nn.Sequential(
            nn.LayerNorm(embed_dim), nn.Dropout(dropout), nn.Linear(embed_dim, 1)
        )

    def forward(self, images: torch.Tensor) -> torch.Tensor:
        """Return one score per image, with shape (batch,)."""
        features = self.reduce(self.backbone(images))  # (batch, embed_dim, 10, 10)
        pieces = features.flatten(2).transpose(1, 2)  # (batch, 100, embed_dim)
        pieces = self.transformer(pieces + self.position)  # every piece sees all the others
        return self.head(pieces.mean(dim=1)).squeeze(1)  # average the pieces, then score
