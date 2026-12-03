"""Module B — Renal Tissue Compartment Segmentation with strict availability gating."""

from tissue_segmentation.compartments import (
    COMPARTMENT_CLASSES,
    CompartmentAvailabilityStatus,
    CompartmentSegmentationResult,
    CompartmentUNet,
    segment_compartments,
)

__all__ = [
    "COMPARTMENT_CLASSES",
    "CompartmentAvailabilityStatus",
    "CompartmentSegmentationResult",
    "CompartmentUNet",
    "segment_compartments",
]
