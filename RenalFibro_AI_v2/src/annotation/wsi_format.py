"""Explicit WSI Cartesian Image Coordinate annotation format for RenalFibro-AI.

Provides an unambiguous image-coordinate annotation schema:
- Does NOT claim RFC 7946 geographic compliance.
- Explicitly documents Cartesian pixel space with Level-0 origin at top-left.
- Preserves native MPP, pyramid dimensions, and downsampling parameters.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union
import numpy as np

from .models import (
    AnnotationClass,
    AnnotationGeometryType,
    CoordinateSpace,
    PathologistAnnotation,
    ReviewStatus,
    SlideAnnotationPackage,
)

WSI_IMAGE_FORMAT_VERSION = "WSI_CARTESIAN_IMAGE_V1"


def export_to_wsi_image_format(
    package: SlideAnnotationPackage,
    output_path: Union[str, Path],
    indent: int = 2,
) -> Path:
    """Export SlideAnnotationPackage to explicit WSI Cartesian Image Coordinate format."""
    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)

    annotations_list = []
    for ann in package.annotations:
        item = {
            "annotation_id": ann.annotation_id,
            "annotator_id": ann.annotator_id,
            "annotation_timestamp": ann.annotation_timestamp,
            "annotation_class": ann.annotation_class.value,
            "geometry_type": ann.geometry_type.value,
            "coordinate_space": ann.coordinate_space.value,
            "selected_level": ann.selected_level,
            "selected_level_mpp_x": ann.selected_level_mpp_x,
            "selected_level_mpp_y": ann.selected_level_mpp_y,
            "review_status": ann.review_status.value,
            "confidence_score": ann.confidence_score,
            "quality_notes": ann.quality_notes,
            "coordinates": ann.coordinates,
            "tile_origin_xy": ann.tile_origin_xy,
            "raster_origin_xy": ann.raster_origin_xy,
            "raster_shape_hw": ann.raster_shape_hw,
        }
        annotations_list.append(item)

    doc = {
        "format": WSI_IMAGE_FORMAT_VERSION,
        "format_specification": (
            "Cartesian 2D image pixel coordinates referenced to Whole Slide Image Level 0. "
            "Origin (0, 0) is at top-left. X axis is column index (left-to-right). "
            "Y axis is row index (top-to-bottom). NOT RFC 7946 geographic latitude/longitude."
        ),
        "coordinate_convention": "WSI_CARTESIAN_LEVEL0_PIXELS",
        "coordinate_axes": {
            "origin": "top_left_level_0",
            "x_axis": "column_index_left_to_right",
            "y_axis": "row_index_top_to_bottom",
            "units": "pixels",
        },
        "slide_metadata": {
            "study_id": package.study_id,
            "patient_id": package.patient_id,
            "slide_id": package.slide_id,
            "image_id": package.image_id,
            "stain": package.stain,
            "native_mpp_x": package.native_mpp_x,
            "native_mpp_y": package.native_mpp_y,
            "slide_width_level0": package.slide_width_level0,
            "slide_height_level0": package.slide_height_level0,
            "created_at": package.created_at,
            "package_version": package.package_version,
            "custom_metadata": package.metadata,
        },
        "annotations": annotations_list,
    }

    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=indent)

    return out_file


def import_from_wsi_image_format(file_path: Union[str, Path]) -> SlideAnnotationPackage:
    """Import SlideAnnotationPackage from explicit WSI Cartesian Image Coordinate format."""
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"Annotation file not found: {path}")

    with open(path, "r", encoding="utf-8") as f:
        doc = json.load(f)

    if doc.get("format") != WSI_IMAGE_FORMAT_VERSION:
        raise ValueError(
            f"Unsupported format identifier: {doc.get('format')}. Expected {WSI_IMAGE_FORMAT_VERSION}"
        )

    meta = doc.get("slide_metadata", {})
    package = SlideAnnotationPackage(
        study_id=meta.get("study_id", "unknown_study"),
        patient_id=meta.get("patient_id", "unknown_patient"),
        slide_id=meta.get("slide_id", "unknown_slide"),
        image_id=meta.get("image_id", "unknown_image"),
        stain=meta.get("stain", "unknown_stain"),
        native_mpp_x=float(meta.get("native_mpp_x", 0.25)),
        native_mpp_y=float(meta.get("native_mpp_y", 0.25)),
        slide_width_level0=int(meta.get("slide_width_level0", 1000)),
        slide_height_level0=int(meta.get("slide_height_level0", 1000)),
        created_at=meta.get("created_at", ""),
        package_version=meta.get("package_version", "1.0"),
        metadata=meta.get("custom_metadata", {}),
    )

    for item in doc.get("annotations", []):
        raw_coords = item.get("coordinates", [])
        geom_type = AnnotationGeometryType(item.get("geometry_type", AnnotationGeometryType.POLYGON.value))
        if geom_type == AnnotationGeometryType.MULTIPOLYGON:
            coords: Any = [
                [[(float(pt[0]), float(pt[1])) for pt in ring] for ring in poly]
                for poly in raw_coords
            ]
        elif geom_type == AnnotationGeometryType.POLYGON:
            coords = [
                [(float(pt[0]), float(pt[1])) for pt in ring]
                for ring in raw_coords
            ]
        else:
            coords = []
        ann = PathologistAnnotation(
            annotation_id=item.get("annotation_id", "ann_0"),
            study_id=package.study_id,
            patient_id=package.patient_id,
            slide_id=package.slide_id,
            image_id=package.image_id,
            annotator_id=item.get("annotator_id", "unknown_annotator"),
            annotation_timestamp=item.get("annotation_timestamp", ""),
            stain=package.stain,
            native_mpp_x=package.native_mpp_x,
            native_mpp_y=package.native_mpp_y,
            selected_level=int(item.get("selected_level", 0)),
            selected_level_mpp_x=float(item.get("selected_level_mpp_x", package.native_mpp_x)),
            selected_level_mpp_y=float(item.get("selected_level_mpp_y", package.native_mpp_y)),
            annotation_class=AnnotationClass(item.get("annotation_class", AnnotationClass.RENAL_TISSUE.value)),
            geometry_type=geom_type,
            coordinates=coords,
            coordinate_space=CoordinateSpace(item.get("coordinate_space", CoordinateSpace.LEVEL_0.value)),
            tile_origin_xy=tuple(item["tile_origin_xy"]) if item.get("tile_origin_xy") else None,
            raster_origin_xy=tuple(item["raster_origin_xy"]) if item.get("raster_origin_xy") else None,
            raster_shape_hw=tuple(item["raster_shape_hw"]) if item.get("raster_shape_hw") else None,
            annotation_version=item.get("annotation_version", "1.0"),
            review_status=ReviewStatus(item.get("review_status", ReviewStatus.DRAFT.value)),
            confidence_score=float(item["confidence_score"]) if item.get("confidence_score") is not None else None,
            quality_notes=item.get("quality_notes", ""),
        )
        package.annotations.append(ann)

    return package
