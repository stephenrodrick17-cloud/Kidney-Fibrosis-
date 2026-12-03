"""Module D — Collagen-associated staining quantification (independent of AI fibrosis U-Net)."""

from collagen_quantification.quantifier import (
    CollagenQuantificationResult,
    quantify_collagen_staining,
)

__all__ = [
    "CollagenQuantificationResult",
    "quantify_collagen_staining",
]
