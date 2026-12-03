"""Module C — Fibrosis segmentation package exports."""

from fibrosis_segmentation.architectures import (
    AttentionUNet,
    DeepLabV3Wrapper,
    UNetBaseline,
    UNetPlusPlus,
    build_fibrosis_model,
    count_parameters,
)
from fibrosis_segmentation.baseline_loader import (
    BaselineInferenceResult,
    load_ensemble_unets,
    load_verified_baseline_unet,
    predict_probability_map,
)
from fibrosis_segmentation.losses import (
    bce_dice_loss,
    focal_dice_loss,
    get_loss_fn,
    soft_dice_loss,
    tversky_loss,
)
from fibrosis_segmentation.metrics import SegmentationMetrics, compute_binary_segmentation_metrics
from fibrosis_segmentation.trainer import FibrosisTrainer, TrainingConfig

__all__ = [
    "AttentionUNet",
    "BaselineInferenceResult",
    "DeepLabV3Wrapper",
    "FibrosisTrainer",
    "SegmentationMetrics",
    "TrainingConfig",
    "UNetBaseline",
    "UNetPlusPlus",
    "bce_dice_loss",
    "build_fibrosis_model",
    "compute_binary_segmentation_metrics",
    "count_parameters",
    "focal_dice_loss",
    "get_loss_fn",
    "load_ensemble_unets",
    "load_verified_baseline_unet",
    "predict_probability_map",
    "soft_dice_loss",
    "tversky_loss",
]
