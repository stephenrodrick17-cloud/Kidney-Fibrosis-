"""Loss functions tailored to sparse & boundary-sensitive renal fibrosis segmentation."""

from __future__ import annotations

from typing import Callable

import torch
import torch.nn.functional as F


def soft_dice_loss(logits: torch.Tensor, targets: torch.Tensor, smooth: float = 1e-6) -> torch.Tensor:
    probs = torch.sigmoid(logits)
    probs_flat = probs.reshape(probs.size(0), -1)
    t_flat = targets.reshape(targets.size(0), -1)
    intersection = (probs_flat * t_flat).sum(dim=1)
    union = probs_flat.sum(dim=1) + t_flat.sum(dim=1)
    dice = (2.0 * intersection + smooth) / (union + smooth)
    return 1.0 - dice.mean()


def bce_dice_loss(
    logits: torch.Tensor,
    targets: torch.Tensor,
    *,
    bce_weight: float = 0.5,
) -> torch.Tensor:
    bce = F.binary_cross_entropy_with_logits(logits, targets)
    return bce_weight * bce + (1.0 - bce_weight) * soft_dice_loss(logits, targets)


def focal_dice_loss(
    logits: torch.Tensor,
    targets: torch.Tensor,
    *,
    alpha: float = 0.25,
    gamma: float = 2.0,
    focal_weight: float = 0.5,
) -> torch.Tensor:
    bce = F.binary_cross_entropy_with_logits(logits, targets, reduction="none")
    probs = torch.sigmoid(logits)
    pt = torch.where(targets > 0.5, probs, 1.0 - probs)
    alpha_t = torch.where(targets > 0.5, alpha, 1.0 - alpha)
    focal = (alpha_t * ((1.0 - pt).clamp(min=1e-6) ** gamma) * bce).mean()
    return focal_weight * focal + (1.0 - focal_weight) * soft_dice_loss(logits, targets)


def tversky_loss(
    logits: torch.Tensor,
    targets: torch.Tensor,
    *,
    alpha: float = 0.3,
    beta: float = 0.7,
    smooth: float = 1e-6,
) -> torch.Tensor:
    probs = torch.sigmoid(logits)
    p = probs.reshape(probs.size(0), -1)
    t = targets.reshape(targets.size(0), -1)
    tp = (p * t).sum(dim=1)
    fp = (p * (1.0 - t)).sum(dim=1)
    fn = ((1.0 - p) * t).sum(dim=1)
    tversky = (tp + smooth) / (tp + alpha * fp + beta * fn + smooth)
    return 1.0 - tversky.mean()


def get_loss_fn(name: str) -> Callable[[torch.Tensor, torch.Tensor], torch.Tensor]:
    key = name.strip().lower()
    if key == "bce_dice":
        return bce_dice_loss
    if key == "focal_dice":
        return focal_dice_loss
    if key == "tversky":
        return tversky_loss
    raise ValueError(f"Unsupported loss '{name}'. Supported: bce_dice, focal_dice, tversky.")
