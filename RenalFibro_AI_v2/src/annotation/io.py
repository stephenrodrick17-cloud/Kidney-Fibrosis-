"""I/O engine for pathologist annotations in RenalFibro-AI.

Supports:
1. RFC 7946 compliant GeoJSON import and export with complete clinical and spatial metadata.
2. Raster mask generation (binary or multiclass) at requested resolution and target MPP.
3. Import and export of raster masks with metadata preservation.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union
import cv2
import numpy as np

from .coordinates import validate_polygon_geometry, scale_coordinates_by_downsample
from .models import (
    AnnotationClass,
    AnnotationGeometryType,
    CoordinateSpace,
    PathologistAnnotation,
    ReviewStatus,
    SlideAnnotationPackage,
)


def export_to_geojson(
    package: SlideAnnotationPackage,
    output_path: Union[str, Path],
    indent: int = 2,
) -> Path:
    """Export SlideAnnotationPackage to an RFC 7946 compliant GeoJSON FeatureCollection."""
    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)

    features = []
    for ann in package.annotations:
        if ann.geometry_type == AnnotationGeometryType.RASTER_MASK:
            # Raster masks without polygon rings are stored with null geometry or bounding box
            geometry = None
        elif ann.geometry_type == AnnotationGeometryType.MULTIPOLYGON:
            geometry = {
                "type": "MultiPolygon",
                "coordinates": ann.coordinates,  # list of polygons
            }
        else:  # POLYGON
            geometry = {
                "type": "Polygon",
                "coordinates": ann.coordinates,  # list of linear rings: [outer, hole1, ...]
            }

        properties = {
            "annotation_id": ann.annotation_id,
            "study_id": ann.study_id,
            "patient_id": ann.patient_id,
            "slide_id": ann.slide_id,
            "image_id": ann.image_id,
            "annotator_id": ann.annotator_id,
            "annotation_timestamp": ann.annotation_timestamp,
            "stain": ann.stain,
            "native_mpp_x": ann.native_mpp_x,
            "native_mpp_y": ann.native_mpp_y,
            "selected_level": ann.selected_level,
            "selected_level_mpp_x": ann.selected_level_mpp_x,
            "selected_level_mpp_y": ann.selected_level_mpp_y,
            "annotation_class": ann.annotation_class.value,
            "geometry_type": ann.geometry_type.value,
            "coordinate_space": ann.coordinate_space.value,
            "tile_origin_xy": ann.tile_origin_xy,
            "raster_origin_xy": ann.raster_origin_xy,
            "raster_shape_hw": ann.raster_shape_hw,
            "annotation_version": ann.annotation_version,
            "review_status": ann.review_status.value,
            "confidence_score": ann.confidence_score,
            "quality_notes": ann.quality_notes,
        }

        feature = {
            "type": "Feature",
            "id": ann.annotation_id,
            "geometry": geometry,
            "properties": properties,
        }
        features.append(feature)

    geojson_doc = {
        "type": "FeatureCollection",
        "name": f"Annotations_{package.slide_id}",
        "coordinate_convention": "WSI_CARTESIAN_LEVEL0_PIXELS",
        "coordinate_axes": {
            "x": "column index (horizontal left-to-right from 0)",
            "y": "row index (vertical top-to-bottom from 0)",
            "origin": "top-left (0, 0) of Level 0 WSI",
        },
        "crs": {
            "type": "name",
            "properties": {
                "name": "urn:ogc:def:crs:OGC:1.3:CRS84",
                "notes": (
                    "Declared for RFC 7946 structural parsers. Coordinates represent Cartesian "
                    "image pixels [x, y], NOT geographic longitude/latitude."
                ),
            },
        },
        "properties": {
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
            "coordinate_convention": "WSI_CARTESIAN_LEVEL0_PIXELS",
            "custom_metadata": package.metadata,
        },
        "features": features,
    }

    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(geojson_doc, f, indent=indent)

    return out_file


def import_from_geojson(file_path: Union[str, Path]) -> SlideAnnotationPackage:
    """Import a SlideAnnotationPackage from an RFC 7946 GeoJSON FeatureCollection."""
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"GeoJSON file not found: {path}")

    with open(path, "r", encoding="utf-8") as f:
        doc = json.load(f)

    if doc.get("type") != "FeatureCollection":
        raise ValueError(f"Expected GeoJSON FeatureCollection, got {doc.get('type')}")

    pkg_props = doc.get("properties", {})
    package = SlideAnnotationPackage(
        study_id=pkg_props.get("study_id", "unknown_study"),
        patient_id=pkg_props.get("patient_id", "unknown_patient"),
        slide_id=pkg_props.get("slide_id", "unknown_slide"),
        image_id=pkg_props.get("image_id", "unknown_image"),
        stain=pkg_props.get("stain", "unknown_stain"),
        native_mpp_x=float(pkg_props.get("native_mpp_x", 0.25)),
        native_mpp_y=float(pkg_props.get("native_mpp_y", 0.25)),
        slide_width_level0=int(pkg_props.get("slide_width_level0", 1000)),
        slide_height_level0=int(pkg_props.get("slide_height_level0", 1000)),
        created_at=pkg_props.get("created_at", ""),
        package_version=pkg_props.get("package_version", "1.0"),
        metadata=pkg_props.get("custom_metadata", {}),
    )

    for feat in doc.get("features", []):
        props = feat.get("properties", {})
        geom = feat.get("geometry")

        geom_type_str = props.get("geometry_type")
        if geom:
            coords = geom.get("coordinates", [])
            geom_type = (
                AnnotationGeometryType.MULTIPOLYGON
                if geom.get("type") == "MultiPolygon"
                else AnnotationGeometryType.POLYGON
            )
        else:
            coords = []
            geom_type = AnnotationGeometryType.RASTER_MASK

        ann = PathologistAnnotation(
            annotation_id=props.get("annotation_id", feat.get("id", "ann_0")),
            study_id=props.get("study_id", package.study_id),
            patient_id=props.get("patient_id", package.patient_id),
            slide_id=props.get("slide_id", package.slide_id),
            image_id=props.get("image_id", package.image_id),
            annotator_id=props.get("annotator_id", "unknown_annotator"),
            annotation_timestamp=props.get("annotation_timestamp", ""),
            stain=props.get("stain", package.stain),
            native_mpp_x=float(props.get("native_mpp_x", package.native_mpp_x)),
            native_mpp_y=float(props.get("native_mpp_y", package.native_mpp_y)),
            selected_level=int(props.get("selected_level", 0)),
            selected_level_mpp_x=float(props.get("selected_level_mpp_x", package.native_mpp_x)),
            selected_level_mpp_y=float(props.get("selected_level_mpp_y", package.native_mpp_y)),
            annotation_class=AnnotationClass(props.get("annotation_class", AnnotationClass.RENAL_TISSUE.value)),
            geometry_type=geom_type,
            coordinates=coords,
            coordinate_space=CoordinateSpace(props.get("coordinate_space", CoordinateSpace.LEVEL_0.value)),
            tile_origin_xy=tuple(props["tile_origin_xy"]) if props.get("tile_origin_xy") else None,
            raster_origin_xy=tuple(props["raster_origin_xy"]) if props.get("raster_origin_xy") else None,
            raster_shape_hw=tuple(props["raster_shape_hw"]) if props.get("raster_shape_hw") else None,
            annotation_version=props.get("annotation_version", "1.0"),
            review_status=ReviewStatus(props.get("review_status", ReviewStatus.DRAFT.value)),
            confidence_score=float(props["confidence_score"]) if props.get("confidence_score") is not None else None,
            quality_notes=props.get("quality_notes", ""),
        )
        package.annotations.append(ann)

    return package


def rasterize_annotations_to_mask(
    package: SlideAnnotationPackage,
    target_shape_hw: Tuple[int, int],
    target_mpp_x: float,
    target_mpp_y: float,
    target_class: Union[AnnotationClass, str],
    origin_level0_xy: Tuple[int, int] = (0, 0),
) -> np.ndarray:
    """Render annotations of a target class into a 2D boolean mask.
    
    Args:
        package: The annotation package.
        target_shape_hw: (height, width) of the raster mask to produce.
        target_mpp_x: Target pixel spacing X in um.
        target_mpp_y: Target pixel spacing Y in um.
        target_class: Specific AnnotationClass to render.
        origin_level0_xy: (x, y) origin in level 0 coordinates for cropped/tile rendering.
    
    Returns:
        2D boolean numpy array of shape target_shape_hw.
    """
    if target_mpp_x <= 0 or target_mpp_y <= 0:
        raise ValueError("Target MPP values must be positive.")

    cls_target = AnnotationClass(target_class) if isinstance(target_class, str) else target_class
    h, w = target_shape_hw
    mask = np.zeros((h, w), dtype=np.uint8)

    # Scale factor from Level 0 to target raster
    scale_x = package.native_mpp_x / target_mpp_x
    scale_y = package.native_mpp_y / target_mpp_y
    orig_x, orig_y = origin_level0_xy

    for ann in package.annotations:
        if ann.annotation_class != cls_target:
            continue

        if ann.geometry_type in (AnnotationGeometryType.POLYGON, AnnotationGeometryType.MULTIPOLYGON):
            # Resolve annotation-level coordinate space -> Level-0 WSI pixels before target raster scaling
            ds_ann_x = ann.selected_level_mpp_x / ann.native_mpp_x if ann.native_mpp_x > 0 else 1.0
            ds_ann_y = ann.selected_level_mpp_y / ann.native_mpp_y if ann.native_mpp_y > 0 else 1.0
            tile_ox, tile_oy = ann.tile_origin_xy if ann.tile_origin_xy is not None else (0, 0)

            def _to_level0(px: float, py: float) -> Tuple[float, float]:
                if ann.coordinate_space == CoordinateSpace.TILE:
                    return tile_ox + px * ds_ann_x, tile_oy + py * ds_ann_y
                if ann.coordinate_space == CoordinateSpace.SELECTED_LEVEL:
                    return px * ds_ann_x, py * ds_ann_y
                return px, py

            polys = ann.coordinates if ann.geometry_type == AnnotationGeometryType.MULTIPOLYGON else [ann.coordinates]
            for poly in polys:
                if not poly:
                    continue
                # Exterior ring
                outer_ring = poly[0]
                pts = []
                for x_raw, y_raw in outer_ring:
                    x_l0, y_l0 = _to_level0(x_raw, y_raw)
                    rx = int(round((x_l0 - orig_x) * scale_x))
                    ry = int(round((y_l0 - orig_y) * scale_y))
                    pts.append([rx, ry])

                if len(pts) >= 3:
                    pts_arr = np.array(pts, dtype=np.int32).reshape((-1, 1, 2))
                    cv2.fillPoly(mask, [pts_arr], 1)

                # Interior rings (holes) filled with 0
                for hole_ring in poly[1:]:
                    hole_pts = []
                    for x_raw, y_raw in hole_ring:
                        x_l0, y_l0 = _to_level0(x_raw, y_raw)
                        rx = int(round((x_l0 - orig_x) * scale_x))
                        ry = int(round((y_l0 - orig_y) * scale_y))
                        hole_pts.append([rx, ry])
                    if len(hole_pts) >= 3:
                        hole_arr = np.array(hole_pts, dtype=np.int32).reshape((-1, 1, 2))
                        cv2.fillPoly(mask, [hole_arr], 0)

        elif ann.geometry_type == AnnotationGeometryType.RASTER_MASK and ann.raster_mask is not None:
            # Paste raster mask if dimensions match
            r_mask = ann.raster_mask
            if r_mask.shape == (h, w) and orig_x == 0 and orig_y == 0:
                mask = np.maximum(mask, (r_mask > 0).astype(np.uint8))
            else:
                # Resize if necessary
                resized = cv2.resize((r_mask > 0).astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST)
                mask = np.maximum(mask, resized)

    return mask.astype(bool)


def rasterize_hierarchical_masks(
    package: SlideAnnotationPackage,
    target_shape_hw: Tuple[int, int],
    target_mpp_x: float,
    target_mpp_y: float,
    origin_level0_xy: Tuple[int, int] = (0, 0),
) -> Dict[str, Any]:
    """Rasterize overlapping hierarchical annotation layers without forcing invalid mutual exclusion.

    Returns:
      - `macro_zone_map`: int32 (H, W) with 0=background, 1=cortex, 2=medulla, 6=capsule/excluded
      - `micro_structure_masks`: dict of independent boolean masks (interstitium, glomeruli, tubules, vessels, other)
      - `pathological_masks`: dict of independent boolean masks (fibrosis_positive, collagen_positive, renal_tissue)
      - `eligible_cortex_mask`: bool (H, W) = cortex & ~excluded & ~capsule
      - `eligible_medulla_mask`: bool (H, W) = medulla & ~excluded & ~capsule
      - `eligible_interstitium_mask`: bool (H, W) = explicit interstitium OR (eligible_cortex & ~(glom|tubule|vessel))
      - `class_map_legacy_7`: int32 (H, W) compatible with COMPARTMENT_CLASSES (0..6)
    """
    h, w = target_shape_hw

    def _r(cls: AnnotationClass) -> np.ndarray:
        return rasterize_annotations_to_mask(
            package,
            target_shape_hw,
            target_mpp_x,
            target_mpp_y,
            cls,
            origin_level0_xy=origin_level0_xy,
        )

    cortex_m = _r(AnnotationClass.CORTEX)
    medulla_m = _r(AnnotationClass.MEDULLA)
    capsule_m = _r(AnnotationClass.CAPSULE_PERIRENAL)
    excluded_m = _r(AnnotationClass.EXCLUDED_OR_ARTEFACTUAL)

    interstitium_m = _r(AnnotationClass.INTERSTITIUM)
    glomeruli_m = _r(AnnotationClass.GLOMERULI)
    tubules_m = _r(AnnotationClass.TUBULES)
    vessels_m = _r(AnnotationClass.VESSELS)
    other_m = _r(AnnotationClass.OTHER_RENAL_STRUCTURE)

    fibrosis_m = _r(AnnotationClass.FIBROSIS_POSITIVE)
    collagen_m = _r(AnnotationClass.COLLAGEN_POSITIVE)
    tissue_m = _r(AnnotationClass.RENAL_TISSUE)

    invalid_m = excluded_m | capsule_m
    eligible_cortex = cortex_m & (~invalid_m)
    eligible_medulla = medulla_m & (~invalid_m) & (~eligible_cortex)
    if interstitium_m.any():
        eligible_interstitium = interstitium_m & (~invalid_m) & (~glomeruli_m) & (~tubules_m) & (~vessels_m)
    else:
        eligible_interstitium = eligible_cortex & (~glomeruli_m) & (~tubules_m) & (~vessels_m)

    macro_zone_map = np.zeros((h, w), dtype=np.int32)
    macro_zone_map[eligible_medulla] = 2
    macro_zone_map[eligible_cortex] = 1
    macro_zone_map[invalid_m] = 6

    class_map_legacy = macro_zone_map.copy()
    class_map_legacy[tubules_m & (~invalid_m)] = 4
    class_map_legacy[vessels_m & (~invalid_m)] = 5
    class_map_legacy[glomeruli_m & (~invalid_m)] = 3
    class_map_legacy[invalid_m] = 6

    return {
        "macro_zone_map": macro_zone_map,
        "micro_structure_masks": {
            "interstitium": interstitium_m,
            "glomeruli": glomeruli_m,
            "tubules": tubules_m,
            "vessels": vessels_m,
            "other_renal_structure": other_m,
        },
        "pathological_masks": {
            "fibrosis_positive": fibrosis_m,
            "collagen_positive": collagen_m,
            "renal_tissue": tissue_m,
        },
        "eligible_cortex_mask": eligible_cortex,
        "eligible_medulla_mask": eligible_medulla,
        "eligible_interstitium_mask": eligible_interstitium,
        "class_map_legacy_7": class_map_legacy,
    }


def export_to_raster_mask(
    mask: np.ndarray,
    output_path: Union[str, Path],
    metadata: Optional[Dict[str, Any]] = None,
) -> Path:
    """Save a raster mask to PNG, TIFF, or NPY with metadata sidecar."""
    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)

    suffix = out_file.suffix.lower()
    if suffix in (".png", ".tif", ".tiff"):
        img = (mask.astype(np.uint8) * 255) if mask.dtype == bool else mask.astype(np.uint8)
        cv2.imwrite(str(out_file), img)
    elif suffix in (".npy", ".npz"):
        np.save(str(out_file), mask)
    else:
        raise ValueError(f"Unsupported mask format: {suffix}")

    if metadata:
        meta_file = out_file.with_suffix(suffix + ".meta.json")
        with open(meta_file, "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=2)

    return out_file


def import_from_raster_mask(
    file_path: Union[str, Path],
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Import a raster mask from PNG/TIFF/NPY with optional metadata sidecar."""
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"Mask file not found: {path}")

    suffix = path.suffix.lower()
    if suffix in (".png", ".tif", ".tiff"):
        raw = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
        if raw is None:
            raise IOError(f"Failed to read raster image: {path}")
        mask = raw > 0
    elif suffix == ".npy":
        arr = np.load(str(path))
        mask = arr > 0
    else:
        raise ValueError(f"Unsupported mask format: {suffix}")

    meta = {}
    meta_file = path.with_suffix(suffix + ".meta.json")
    if meta_file.is_file():
        with open(meta_file, "r", encoding="utf-8") as f:
            meta = json.load(f)

    return mask, meta
