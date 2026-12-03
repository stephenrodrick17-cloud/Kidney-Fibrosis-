"""Image and Whole-Slide Image (WSI) ingestion module."""

from ingestion.calibration import (
    CalibrationSource,
    PhysicalCalibrationRecord,
    StageMicrometerCalibration,
    calibrate_from_stage_micrometer,
    compute_physical_area,
    extract_ome_xml_mpp,
    extract_tiff_mpp_with_source,
    get_software_provenance,
    is_valid_mpp,
    resolve_physical_calibration,
)
from ingestion.loader import (
    IngestedImage,
    SampleMetadata,
    WsiTile,
    ingest_image,
    iter_wsi_tile_records,
    iter_wsi_tiles,
    select_wsi_level_for_target_mpp,
)

__all__ = [
    "CalibrationSource",
    "IngestedImage",
    "PhysicalCalibrationRecord",
    "SampleMetadata",
    "StageMicrometerCalibration",
    "WsiTile",
    "calibrate_from_stage_micrometer",
    "compute_physical_area",
    "extract_ome_xml_mpp",
    "extract_tiff_mpp_with_source",
    "get_software_provenance",
    "ingest_image",
    "is_valid_mpp",
    "iter_wsi_tile_records",
    "iter_wsi_tiles",
    "resolve_physical_calibration",
    "select_wsi_level_for_target_mpp",
]
