# Reference Annotation Specification
## Collagen Measurement Validation — RenalFibro-AI

*Version 1.0. Companion to `COLLAGEN_VALIDATION_PROTOCOL.md`.*

---

## 1. Purpose

This document specifies exactly which reference annotations exist, how they may legitimately be used,
and which reference standards a *complete* collagen validation would require but that are **not present**
in the workspace. It exists to prevent the two failure modes the study must avoid:

1. treating a **fibrosis** reference as a **collagen** reference;
2. inventing **biochemical collagen** values from a **histochemical stain**.

---

## 2. Available reference (in this workspace)

### 2.1 Expert binary fibrosis mask

| Field | Value |
|---|---|
| Path | `D:\patent\working\m2t49zf6xr-1\FIBROSIS_TEST\MANUAL_FIBROSIS\<stem>.tif` |
| Count | 50 (one per image stem) |
| Format | single-channel TIFF, values ∈ {0, 255}, 512 × 512 |
| Strain/stain | Masson's trichrome |
| Semantic class | `fibrosis_positive` (`annotation.models.AnnotationClass.FIBROSIS_POSITIVE`) |
| Provenance | `REFERENCE_STANDARD` (expert) |
| Coordinate space | native tile, origin (0,0), matches image grid |

**Permitted uses**

- **P1 accuracy**: Dice / IoU / precision / recall / specificity of the frozen U-Net **fibrosis** mask.
- **Cross-quantity proxy (labelled)**: the deviation of the **classical collagen fraction** from the
  **fibrosis** fraction. This is reported only as `collagen_vs_fibrosis_deviation_pp` and is explicitly
  **not** collagen accuracy.

**Forbidden uses**

- It is **not** a collagen-positive mask and must never be renamed or reported as one.
- It cannot establish that the classical collagen pathway is *correct* or *incorrect*; a non-zero
  fibrosis-vs-collagen difference is expected because the two quantities are biologically distinct.

---

## 3. Reference standard a complete validation would require (NOT available)

| Reference | Required for | Status |
|---|---|---|
| Expert **collagen-positive** binary mask(s) | collagen Dice/IoU, collagen bias vs reference | **UNAVAILABLE** |
| Multi-annotator collagen masks | inter-rater reliability (κ, ICC) | **UNAVAILABLE** |
| Digital **hydroxyproline / Sirius-Red biochemical** collagen (µg/mg) | biochemical collagen correlation | **OUT OF SCOPE** |
| Scanner / stain-batch identifiers | multi-site robustness | **NOT AVAILABLE** in metadata |
| Embedded pixel size (MPP) | absolute collagen area (mm²) | **UNAVAILABLE** in RENFAST patches |

Because these are absent, the following endpoints are reported as `UNAVAILABLE`, never simulated:

- **collagen accuracy** (bias / MAE / CCC against a collagen reference);
- **collagen inter-rater agreement**;
- **absolute collagen area in mm²** (reported only under a clearly-flagged nominal-MMP assumption);
- **biochemical collagen correlation**.

---

## 4. Annotation specification for a future collagen reference (prespecified)

If a pathologist collagen reference is produced later, it must meet the following specification so the
existing validation code can consume it unchanged:

1. **Class**: `collagen_positive` (aniline-blue chromophore regions on Masson's trichrome).
2. **Format**: single-channel binary raster (`00`/`ff` TIFF or PNG), one mask per image, size-matched to
   the analysed array; a `.npy` boolean array is also accepted (`annotation.io.export_to_raster_mask`).
3. **Scope**: full eligible tissue; glass background and ink/fold artefacts excluded; glomerular and
   vascular basement-membrane collagen **recorded as a separate sub-class if a distinction is intended**
   (the shipped quantifier does not separate them).
4. **Geometry**: rasterised at the native tile grid, origin (0,0), no resampling.
5. **Metadata**: annotator id (pseudonymous), timestamp (ISO 8601), stain, native MPP if known, review
   status ∈ {draft, reviewed, adjudicated, consensus}.
6. **Independence**: ≥ 2 annotators and an adjudicated consensus mask for reliability; annotators blinded
   to the system outputs.
7. **Denominator**: an accompanying eligible-tissue mask so collagen fraction is denominator-matched.

The existing `annotation.io.rasterize_hierarchical_masks` already emits a `collagen_positive` layer, so
such a reference drops into the current pipeline without code change.

---

## 5. Quantity-definition contract (naming rules enforced in all outputs)

| Quantity | Definition | Unit | Never call it |
|---|---|---|---|
| `col_frac` | stain-positive pixels ÷ eligible-tissue pixels | % | "collagen concentration" |
| `col_od_mean_positive` | mean aniline-blue OD inside positive pixels | OD (unitless) | "collagen mass" |
| `col_od_p90_tissue` | 90th-percentile aniline-blue OD in tissue | OD (unitless) | "collagen content" |
| `ai_frac` | U-Net fibrosis-positive pixels ÷ eligible-tissue pixels | % | "collagen" |
| `disagreement_pp` | \|ai_frac − col_frac\| | percentage points | "error" |

All of these are **stain- and model-derived indices**. None is a biochemical quantity.
