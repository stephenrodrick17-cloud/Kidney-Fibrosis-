"""Stage V3-G Quarantined Placeholder — Image-to-Gene Multimodal Prediction (DISABLED).

GOVERNANCE POLICY:
Direct inference of gene expression from routine H&E, PAS, or Masson's Trichrome images
is STRICTLY DISABLED in RenalFibro-AI v3 until:
  1. A legally cleared, multi-center paired histology + RNA-seq cohort (>=150-300 independent patients)
     is acquired and registered in DatasetRegistry.
  2. Strict patient-level cross-validation and independent external-center validation are completed.
  3. Predictions outperform simple statistical baselines (e.g., global fibrosis % linear baseline)
     with calibrated uncertainty and leakage-free evaluation.
  4. Explicit scientific & governance approval is recorded for Stage V3-G.

Note: Prior legacy Stage 1d ResNet-50 -> MLP attempt (`frozen_model_state.pt`) FAILED
cross-participant generalization (Spearman 0.1154) and MUST NOT be enabled for prediction.
"""

from __future__ import annotations

from typing import Any

from provenance import FeatureReadinessState, ValueProvenance

MULTIMODAL_PREDICTION_ENABLED: bool = False


class MultimodalPredictionDisabledError(RuntimeError):
    """Raised whenever callers attempt to invoke disabled image-to-gene prediction."""


def get_multimodal_prediction_status() -> dict[str, Any]:
    return {
        "enabled": False,
        "readiness_state": FeatureReadinessState.BLOCKED.value,
        "provenance": ValueProvenance.UNAVAILABLE.value,
        "future_provenance_tag": ValueProvenance.AI_PREDICTED_MOLECULAR_EXPERIMENTAL.value,
        "reason": (
            "Image-to-gene multimodal prediction is permanently DISABLED in Stage V3-A..V3-E. "
            "Requires >=150-300 legally cleared paired patients across centers, external hold-out "
            "validation, baseline comparisons, and Stage V3-G approval."
        ),
    }


def predict_genes_from_histology(*args: Any, **kwargs: Any) -> Any:
    """Strictly disabled stub preventing unsupported image-to-gene inference."""
    raise MultimodalPredictionDisabledError(
        "Image-to-gene prediction is DISABLED in RenalFibro-AI v3 (Stage V3-G blocked). "
        "Supply measured bulk RNA-seq or spatial transcriptomics data instead."
    )
