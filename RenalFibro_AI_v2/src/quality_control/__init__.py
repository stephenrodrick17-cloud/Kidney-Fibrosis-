"""Module A — Image quality control, stain compatibility, and calibration gating."""

from quality_control.qc_engine import (
    QualityControlReport,
    TiledQcAccumulator,
    evaluate_quality_control,
    evaluate_tiled_quality_control,
    normalize_stain_key,
)

__all__ = [
    "QualityControlReport",
    "TiledQcAccumulator",
    "evaluate_quality_control",
    "evaluate_tiled_quality_control",
    "normalize_stain_key",
]
