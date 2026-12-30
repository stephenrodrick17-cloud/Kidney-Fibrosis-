# PATHOLOGIST ANNOTATION SCHEMA AND DATA DICTIONARY
## RenalFibro-AI (v2) Annotation Specification

**Standard:** RFC 7946 GeoJSON / OGC Simple Features / W3C PROV-O  
**Target Module:** `src/annotation/models.py`  
**Package Version:** 1.0  
**Status:** Implemented & Verified  

---

## 1. Core Enumerations

### 1.1 `AnnotationClass`
Defines the biological target or histological compartment:
- `renal_tissue`: Overall viable parenchyma.
- `fibrosis_positive`: Interstitial fibrosis lesion (primary target for U-Net segmentation).
- `collagen_positive`: Collagen-associated stain deposition (primary target for optical density quantification).
- `cortex`: Renal cortex zone (denominator for cortical interstitial fibrosis, `ci`).
- `interstitium`: Normal + expanded interstitial space.
- `glomeruli`: Glomerular tuft and Bowman's capsule.
- `tubules`: Proximal, distal, collecting tubules, and lumina.
- `vessels`: Interlobular arteries, arterioles, and veins.
- `excluded_or_artefactual`: Folds, blur, tears, cautery, medullary rays, capsule.

### 1.2 `ReviewStatus`
Defines the clinical quality-assurance and adjudication state:
- `draft`: Initial annotation created by a single annotator/resident.
- `reviewed`: Verified and accepted by a primary board-certified pathologist.
- `adjudicated`: Resolved following discordant multi-observer review.
- `consensus`: Formal multi-expert consensus panel sign-off.

### 1.3 `AnnotationGeometryType`
- `polygon`: Single outer boundary ring, with optional interior exclusion rings (holes).
- `multipolygon`: Multi-part polygon structure.
- `raster_mask`: Dense binary or labelled pixel mask with physical bounding coordinates.

### 1.4 `CoordinateSpace`
- `level_0`: Absolute coordinates in native resolution WSI Level 0 pixel space.
- `tile`: Local coordinates relative to a cropped tile viewport $(0, 0)$.
- `selected_level`: Coordinates relative to a downsampled pyramid level.

---

## 2. Field Specifications: `PathologistAnnotation`

| Field Name | Type | Required | Units / Format | Description |
| :--- | :--- | :---: | :--- | :--- |
| `annotation_id` | `str` | Yes | UUID or string | Unique annotation identifier |
| `study_id` | `str` | Yes | String | Research study or clinical trial identifier |
| `patient_id` | `str` | Yes | De-identified string | Pseudonymous patient code (e.g. `PAT_0918`) |
| `slide_id` | `str` | Yes | String | Glass slide or scan identifier (e.g. `SLIDE_C01`) |
| `image_id` | `str` | Yes | String | Specific image or crop identifier |
| `annotator_id` | `str` | Yes | Pseudonymous string | Institutional pathologist identifier |
| `annotation_timestamp` | `str` | Yes | ISO 8601 (UTC) | Creation/modification timestamp |
| `stain` | `str` | Yes | String | Histological stain (`massons_trichrome`, `sirius_red`, `pas`, `h_and_e`) |
| `native_mpp_x` | `float` | Yes | $\mu\text{m}/\text{pixel}$ | Level 0 native pixel spacing in X ($> 0$) |
| `native_mpp_y` | `float` | Yes | $\mu\text{m}/\text{pixel}$ | Level 0 native pixel spacing in Y ($> 0$) |
| `annotation_class` | `AnnotationClass` | Yes | Enum value | Target anatomical or pathological category |
| `geometry_type` | `AnnotationGeometryType` | Yes | Enum value | Polygon, multipolygon, or raster mask |
| `coordinates` | `list` | Yes | `List[List[Tuple[float, float]]]` | Geometric rings: `coordinates[0]` = outer, `coordinates[1:]` = holes |
| `coordinate_space` | `CoordinateSpace` | No | Default `level_0` | Spatial reference frame for coordinates |
| `selected_level` | `int` | No | Default `0` | Pyramid level on which annotation was drawn |
| `selected_level_mpp_x`| `float` | No | $\mu\text{m}/\text{pixel}$ | Level MPP in X (defaults to native MPP) |
| `selected_level_mpp_y`| `float` | No | $\mu\text{m}/\text{pixel}$ | Level MPP in Y (defaults to native MPP) |
| `tile_origin_xy` | `tuple[int, int]` | No | Level 0 pixels | Origin $(X, Y)$ if `coordinate_space == "tile"` |
| `raster_mask` | `np.ndarray` | No | 2D boolean array | Dense mask array if `geometry_type == "raster_mask"` |
| `raster_origin_xy` | `tuple[int, int]` | No | Level 0 pixels | Origin $(X, Y)$ of raster mask at Level 0 |
| `raster_shape_hw` | `tuple[int, int]` | No | Pixels $(H, W)$ | Height and width of raster mask |
| `annotation_version` | `str` | No | Default `"1.0"` | Schema version |
| `review_status` | `ReviewStatus` | No | Default `draft` | Adjudication state |
| `confidence_score` | `float` | No | $[0.0, 1.0]$ | Pathologist subjective confidence |
| `quality_notes` | `str` | No | String | Free-text clinical and quality commentary |

---

## 3. Field Specifications: `SlideAnnotationPackage`

| Field Name | Type | Description |
| :--- | :--- | :--- |
| `study_id` | `str` | Associated clinical cohort or study identifier |
| `patient_id` | `str` | De-identified patient identifier |
| `slide_id` | `str` | Whole-slide image identifier |
| `image_id` | `str` | Scan or field identifier |
| `stain` | `str` | Canonical stain type |
| `native_mpp_x` | `float` | Native Level 0 horizontal microns-per-pixel |
| `native_mpp_y` | `float` | Native Level 0 vertical microns-per-pixel |
| `slide_width_level0` | `int` | Level 0 width in pixels |
| `slide_height_level0` | `int` | Level 0 height in pixels |
| `annotations` | `List[PathologistAnnotation]` | Ordered list of pathologist annotations |
| `created_at` | `str` | ISO 8601 creation timestamp |
| `package_version` | `str` | Schema version (`"1.0"`) |
| `metadata` | `dict` | Extensible metadata dictionary |

---

## 4. GeoJSON Representation Example

```json
{
  "type": "FeatureCollection",
  "name": "Annotations_SLIDE_C01",
  "crs": {
    "type": "name",
    "properties": {
      "name": "urn:ogc:def:crs:OGC:1.3:CRS84"
    }
  },
  "properties": {
    "study_id": "STUDY_KPMP_01",
    "patient_id": "PAT_9921",
    "slide_id": "SLIDE_C01",
    "image_id": "IMG_C01_TRI",
    "stain": "massons_trichrome",
    "native_mpp_x": 0.25,
    "native_mpp_y": 0.25,
    "slide_width_level0": 20000,
    "slide_height_level0": 15000,
    "package_version": "1.0"
  },
  "features": [
    {
      "type": "Feature",
      "id": "ann_glom_01",
      "geometry": {
        "type": "Polygon",
        "coordinates": [
          [
            [12450.0, 8200.0],
            [13100.0, 8200.0],
            [13100.0, 8850.0],
            [12450.0, 8850.0],
            [12450.0, 8200.0]
          ]
        ]
      },
      "properties": {
        "annotation_id": "ann_glom_01",
        "annotator_id": "PATH_FELLOW_04",
        "annotation_timestamp": "2026-11-19T10:00:00Z",
        "annotation_class": "glomeruli",
        "review_status": "consensus",
        "confidence_score": 0.98,
        "quality_notes": "Normal glomerulus with patent capillary loops."
      }
    }
  ]
}
```
