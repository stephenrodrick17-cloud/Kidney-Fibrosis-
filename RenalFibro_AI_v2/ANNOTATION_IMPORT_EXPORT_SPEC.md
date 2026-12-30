# ANNOTATION IMPORT AND EXPORT SPECIFICATION
## RenalFibro-AI (v2) Data Interoperability Engine

**Module Location:** `src/annotation/io.py` & `src/annotation/coordinates.py`  
**Standards:** RFC 7946 GeoJSON, OGC Simple Features, TIFF Baseline 6.0, PNG ISO/IEC 15948  
**Package Version:** 1.0  
**Status:** Implemented & Verified  

---

## 1. Scope and Functional Requirements

This specification governs the serialization, deserialization, coordinate projection, and raster rendering of expert ground-truth annotations in `RenalFibro-AI`. It establishes bidirectional translation between:
1. Standard vector polygon formats exported by digital pathology software (QuPath, ASAP, Aperio ImageScope, Cytomine).
2. Dense raster masks (TIFF, PNG, NumPy NPY) required for deep-learning evaluation and confusion matrix computation.

---

## 2. Vector Import/Export Specification (RFC 7946 GeoJSON)

### 2.1 File Structure
All exported annotations are written as valid GeoJSON `FeatureCollection` documents:
- **Root Object:** Must be `{"type": "FeatureCollection", ...}`.
- **Top-Level `properties`:** Contains study, patient, slide metadata, native micron-per-pixel dimensions, and slide level-0 pixel extents.
- **`features` Array:** Contains individual annotations as GeoJSON `Feature` objects.

### 2.2 Feature Geometry
- Polygons are represented in standard GeoJSON ring order:
  - Ring 0: Linear ring of the exterior boundary.
  - Ring 1 to $N$: Linear rings representing interior boundaries (holes/islands).
- MultiPolygons represent disconnected structures belonging to a single annotation entity.
- Rings must be closed ($P_{\text{first}} = P_{\text{last}}$) with vertices specified as $[X, Y]$ in Level 0 slide pixel coordinates.

### 2.3 Geometric Validation on Ingestion
Before an imported polygon is accepted, `validate_polygon_geometry` performs the following checks:
1. **Coordinate Verification:** All vertices must have $X \ge 0, Y \ge 0$.
2. **Dimension Boundary Verification:** If slide bounds are supplied, vertices exceeding slide dimensions are rejected.
3. **Ring Closure:** Open rings are automatically closed if `allow_auto_close=True`, or rejected if strict mode is active.
4. **Degeneracy Check:** Rings with $< 3$ distinct vertices or zero area are rejected.
5. **Self-Intersection Check:** Non-simple polygons (e.g. self-intersecting loops) are rejected via Shapely OGC validity checks.

---

## 3. Raster Mask Generation & Export

### 3.1 Rasterization Engine (`rasterize_annotations_to_mask`)
Vector annotations are rendered into binary 2D boolean masks ($H \times W$) via OpenCV polygon scanline rasterization:
$$\text{Scale}_X = \frac{\text{MPP}_{\text{native}, x}}{\text{MPP}_{\text{target}, x}}, \quad \text{Scale}_Y = \frac{\text{MPP}_{\text{native}, y}}{\text{MPP}_{\text{target}, y}}$$
$$X_{\text{raster}} = \lfloor (X_{\text{level0}} - X_{\text{origin}}) \times \text{Scale}_X \rceil$$
$$Y_{\text{raster}} = \lfloor (Y_{\text{level0}} - Y_{\text{origin}}) \times \text{Scale}_Y \rceil$$

- Outer boundaries are filled with value `1` (`cv2.fillPoly`).
- Interior holes are immediately filled with value `0` (`cv2.fillPoly`), restoring negative space.
- Tiles and crops are rendered accurately by passing `origin_level0_xy = (X_origin, Y_origin)`.

### 3.2 Raster Mask Formats
1. **PNG (`.png`):** 8-bit single-channel image (`0` = negative, `255` = positive).
2. **TIFF (`.tif`, `.tiff`):** Uncompressed or LZW-compressed 8-bit single-channel raster.
3. **NumPy Array (`.npy`):** Boolean or uint8 array preserving exact raw values.

### 3.3 Metadata Sidecar (`.meta.json`)
Every exported raster mask is accompanied by an immutable JSON sidecar preserving physical and clinical metadata:
```json
{
  "target_class": "fibrosis_positive",
  "slide_id": "SLIDE_C01",
  "patient_id": "PAT_9921",
  "native_mpp_x": 0.25,
  "native_mpp_y": 0.25,
  "target_mpp_x": 0.25,
  "target_mpp_y": 0.25,
  "raster_shape_hw": [1000, 1000],
  "origin_level0_xy": [0, 0]
}
```

---

## 4. Coordinate Transformations

```
             ┌─────────────────────────┐
             │ Physical Space (um)    │
             └───────────┬─────────────┘
                         │ (mpp_x, mpp_y)
                         ▼
             ┌─────────────────────────┐
             │ Slide Level 0 (pixels)  │
             └───────────┬─────────────┘
                         │
         ┌───────────────┴───────────────┐
         ▼                               ▼
┌─────────────────────────┐     ┌─────────────────────────┐
│ Pyramid Level k (pixels)│     │ Tile Viewport (pixels)  │
│ (downsample = S_k)      │     │ (origin_x, origin_y)    │
└─────────────────────────┘     └─────────────────────────┘
```

1. **Physical to Level 0 Pixels:**
   `physical_um_to_pixels(x_um, y_um, mpp_x, mpp_y)`
2. **Level 0 Pixels to Physical:**
   `pixels_to_physical_um(x_px, y_px, mpp_x, mpp_y)`
3. **Tile to Level 0 Slide Pixels:**
   `tile_to_slide_level0(coords, tile_origin_x, tile_origin_y, tile_downsample=1.0)`
4. **Level 0 Slide Pixels to Tile:**
   `slide_level0_to_tile(coords, tile_origin_x, tile_origin_y, tile_downsample=1.0)`
5. **Pyramid Level Scaling:**
   `scale_coordinates_by_downsample(coords, from_downsample, to_downsample)`
   `level0_to_level_k(coords, downsample_k)`
   `level_k_to_level0(coords, downsample_k)`
