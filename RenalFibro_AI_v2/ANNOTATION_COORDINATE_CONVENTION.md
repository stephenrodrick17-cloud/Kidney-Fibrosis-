# ANNOTATION COORDINATE CONVENTION AND TRANSFORMATION AUDIT
## RenalFibro-AI (v2) Spatial Infrastructure Standard

**Document Version:** 1.0  
**Status:** Audited, Specified & Verified  
**Date:** 2026-11-19  
**System Location:** `src/annotation/coordinates.py`, `src/annotation/io.py`, `src/ingestion/loader.py`  
**Compliance Standards:** RFC 7946 GeoJSON, DICOM Supplement 145 (Whole Slide Microscopic Image IOD), OGC Simple Feature Access  

---

## 1. Executive Summary: Disambiguating WSI Image Space from Geographic Space

A critical potential point of failure in digital pathology AI systems is the semantic confusion between **RFC 7946 geographic coordinates** and **whole-slide image (WSI) pixel coordinates**:

1. **RFC 7946 Specification:**
   - Section 4 mandates that RFC 7946 GeoJSON coordinates represent geographic coordinates referenced to the World Geodetic System 1984 (`WGS 84` datum / `urn:ogc:def:crs:OGC:1.3:CRS84`), expressed as `[longitude, latitude]` in decimal degrees ($[-180, 180]$ and $[-90, 90]$).
2. **Whole-Slide Histopathology Coordinate Space:**
   - Histopathology slides represent planar, 2D Cartesian matrices of optical pixels spanning tens or hundreds of thousands of pixels (e.g. $[0, 150000]$ columns $\times [0, 100000]$ rows).
   - If an image processing pipeline writes raw pixel indices (e.g. `[12450.0, 8200.0]`) into a GeoJSON structure that blindly declares `urn:ogc:def:crs:OGC:1.3:CRS84` without disambiguation, standards-compliant GIS and geospatial parsers will either throw out-of-bounds latitude/longitude errors or severely distort the geometry.

### Explicit RenalFibro-AI Standard
RenalFibro-AI defines and enforces the **WSI Cartesian Image Coordinate Convention (`WSI_CARTESIAN_LEVEL0_PIXELS`)**:
- All vector geometry coordinates in GeoJSON feature objects are strictly **Cartesian pixel indices** on the native Whole Slide Image **Level 0 reference plane**.
- GeoJSON exports embed explicit root-level and property-level coordinate convention declarations, pixel axis definitions, native micron-per-pixel ($\mu\text{m/px}$) calibration, and a formal advisory notice to external parsers.

---

## 2. Specification of WSI Coordinate Reference Systems

```
(0, 0) Top-Left Origin
  ┌───────────────────────────────────────────────────────────────► X (Column Index, left-to-right)
  │
  │   [ Level 0 Slide Plane: Width = W0, Height = H0 ]
  │
  │       (x_origin, y_origin)
  │         ┌───────────────────────┐
  │         │ Tile Viewport         │
  │         │ (x_tile, y_tile)      │
  │         │ Width = W_tile        │
  │         │ Height = H_tile       │
  │         └───────────────────────┘
  │
  ▼
  Y (Row Index, top-to-bottom)
```

| Coordinate Dimension | Mathematical Symbol | System Definition | Units | Bounds / Domain |
| :--- | :---: | :--- | :--- | :--- |
| **Origin** | $(0, 0)$ | Top-left corner of the scanned glass slide Level 0 matrix | Pixels | Exact point $(0.0, 0.0)$ |
| **Horizontal Axis ($X$)** | $X$ | Column index, increasing strictly left to right | Pixels | $[0, \text{slide\_width\_level0} - 1]$ |
| **Vertical Axis ($Y$)** | $Y$ | Row index, increasing strictly top to bottom | Pixels | $[0, \text{slide\_height\_level0} - 1]$ |
| **Native Pixel Spacing $X$**| $\text{MPP}_x$ | Physical width of one Level 0 sensor element | $\mu\text{m}/\text{pixel}$ | Strictly positive real ($> 0$) |
| **Native Pixel Spacing $Y$**| $\text{MPP}_y$ | Physical height of one Level 0 sensor element | $\mu\text{m}/\text{pixel}$ | Strictly positive real ($> 0$) |
| **Pyramid Level** | $k$ | Resolution hierarchy index ($0 = \text{native}, 1 = \text{downsample}, \dots$) | Integer | $0 \le k < N_{\text{levels}}$ |
| **Downsample Factor $X$** | $S_{k, x}$ | Level 0 width divided by Level $k$ width | Dimensionless | $\ge 1.0$ |
| **Downsample Factor $Y$** | $S_{k, y}$ | Level 0 height divided by Level $k$ height | Dimensionless | $\ge 1.0$ |

---

## 3. Mathematical Transformation Engine & Anisotropic Scaling

The transformation engine (`src/annotation/coordinates.py`) guarantees bidirectional, loss-less spatial conversion across all four coordinate domains:

### 3.1 Domain 1: Level 0 Pixels $\longleftrightarrow$ Physical Micrometers ($\mu\text{m}$)
Physical measurements are derived directly from native calibrated pixel spacing:
$$\begin{aligned}
X_{\mu\text{m}} &= X_{\text{px}} \times \text{MPP}_x \\
Y_{\mu\text{m}} &= Y_{\text{px}} \times \text{MPP}_y
\end{aligned}
\quad \Longleftrightarrow \quad
\begin{aligned}
X_{\text{px}} &= \frac{X_{\mu\text{m}}}{\text{MPP}_x} \\
Y_{\text{px}} &= \frac{Y_{\mu\text{m}}}{\text{MPP}_y}
\end{aligned}$$
*Area element:* $\text{d}A_{\mu\text{m}^2} = \text{MPP}_x \times \text{MPP}_y \times \text{d}A_{\text{pixels}}$.

### 3.2 Domain 2: Tile-Local Coordinates $\longleftrightarrow$ Level 0 Slide Coordinates
For a regional tile extracted at Level 0 origin $(X_{\text{origin}}, Y_{\text{origin}})$ with anisotropic downsample factors $(S_{\text{down}, x}, S_{\text{down}, y})$:
$$\begin{aligned}
X_{\text{slide}} &= X_{\text{origin}} + (X_{\text{tile}} \times S_{\text{down}, x}) \\
Y_{\text{slide}} &= Y_{\text{origin}} + (Y_{\text{tile}} \times S_{\text{down}, y})
\end{aligned}
\quad \Longleftrightarrow \quad
\begin{aligned}
X_{\text{tile}} &= \frac{X_{\text{slide}} - X_{\text{origin}}}{S_{\text{down}, x}} \\
Y_{\text{tile}} &= \frac{Y_{\text{slide}} - Y_{\text{origin}}}{S_{\text{down}, y}}
\end{aligned}$$

### 3.3 Domain 3: Pyramid Level $k_1 \longleftrightarrow$ Pyramid Level $k_2$
When transferring annotations between multi-resolution pyramid levels (supporting scanner-induced anisotropic level decimation):
$$X_{k_2} = X_{k_1} \times \frac{S_{k_1, x}}{S_{k_2, x}}, \quad Y_{k_2} = Y_{k_1} \times \frac{S_{k_1, y}}{S_{k_2, y}}$$
In particular, from Level 0 ($S_0 = 1.0$) to Level $k$:
$$X_k = \frac{X_0}{S_{k, x}}, \quad Y_k = \frac{Y_0}{S_{k, y}}$$

---

## 4. GeoJSON RFC 7946 Serialization Schema

When serializing annotations to GeoJSON (`src/annotation/io.py`), the following metadata structure is emitted:

```json
{
  "type": "FeatureCollection",
  "name": "Annotations_SLIDE_C01",
  "coordinate_convention": "WSI_CARTESIAN_LEVEL0_PIXELS",
  "coordinate_axes": {
    "x": "column index (horizontal left-to-right from 0)",
    "y": "row index (vertical top-to-bottom from 0)",
    "origin": "top-left (0, 0) of Level 0 WSI"
  },
  "crs": {
    "type": "name",
    "properties": {
      "name": "urn:ogc:def:crs:OGC:1.3:CRS84",
      "notes": "Declared for RFC 7946 structural parsers. Coordinates represent Cartesian image pixels [x, y], NOT geographic longitude/latitude."
    }
  },
  "properties": {
    "study_id": "STUDY_KPMP_01",
    "patient_id": "PAT_9921",
    "slide_id": "SLIDE_C01",
    "image_id": "IMG_C01_TRI",
    "stain": "massons_trichrome",
    "native_mpp_x": 0.25,
    "native_mpp_y": 0.28,
    "slide_width_level0": 45000,
    "slide_height_level0": 32000,
    "coordinate_convention": "WSI_CARTESIAN_LEVEL0_PIXELS"
  },
  "features": [...]
}
```

---

## 5. Verification Evidence

1. **Anisotropic Transformation Parity:** Verified in `test_anisotropic_coordinate_transformations`. Exact round-trip consistency maintained across physical $\mu\text{m}$, tile-local coordinates, and pyramid downsamples.
2. **Metadata Integrity:** Verified in `test_geojson_explicit_cartesian_metadata`. Exported documents unambiguously specify coordinate axes and reject GIS confusion.
3. **No Double-Rescaling:** Checked via `tiling.verify_no_double_rescaling`. Downsampled arrays carry actual array MPP ($= \text{native\_mpp} \times \text{downsample}$), never native Level 0 MPP.
