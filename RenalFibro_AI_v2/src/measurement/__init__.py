"""Module E — Explicit Multi-Denominator Area Measurement & Agreement Engine."""

from measurement.engine import (
    DenominatorMeasurement,
    MaskAgreementResult,
    QuantificationAgreementStats,
    QuantitativeMeasurementReport,
    aggregate_tiled_measurements,
    compute_mask_spatial_agreement,
    compute_quantification_agreement,
    compute_quantitative_measurements,
)

__all__ = [
    "DenominatorMeasurement",
    "MaskAgreementResult",
    "QuantificationAgreementStats",
    "QuantitativeMeasurementReport",
    "aggregate_tiled_measurements",
    "compute_mask_spatial_agreement",
    "compute_quantification_agreement",
    "compute_quantitative_measurements",
]
