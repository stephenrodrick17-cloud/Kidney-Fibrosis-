# RenalFibro-AI v3 — Physical Measurement Specification (Feature A)

**Core Modules:** [`src/ingestion/calibration.py`](file:///D:/patent/RenalFibro_AI_v2/src/ingestion/calibration.py), [`src/ingestion/loader.py`](file:///D:/patent/RenalFibro_AI_v2/src/ingestion/loader.py), [`src/measurement/engine.py`](file:///D:/patent/RenalFibro_AI_v2/src/measurement/engine.py), [`src/application/pipeline.py`](file:///D:/patent/RenalFibro_AI_v2/src/application/pipeline.py)

---

## 1. Supported Calibration Sources & Priority Order

1. **`header_openslide`:** `openslide.mpp-x` / `openslide.mpp-y` for `.svs`, `.ndpi`, `.mrxs`, `.scn`, `.bif`, and OpenSlide-readable pyramidal TIFFs. *(Commercial scanner formats `.ndpi`, `.mrxs`, `.scn`, `.bif`, and real `.svs` are wired in code but unverified on real scanner slides.)*
2. **`header_ome_xml`:** OME-XML `PhysicalSizeX` / `PhysicalSizeY` with automatic unit conversion (`µm`/`um`, `mm`, `cm`, `m`, `nm`).
3. **`header_tiff`:** Classic TIFF `XResolution`, `YResolution`, `ResolutionUnit` (`2`=inch, `3`=cm).
4. **`stage_micrometer`:** External `StageMicrometerCalibration` with repeated pixel measurements, ruling tolerance, reading tolerance, and quadrature area uncertainty propagation.
5. **`user_supplied`:** Explicit `SampleMetadata(user_mpp_x=..., user_mpp_y=..., calibration_id=..., calibration_scope=...)`.
6. **`UNAVAILABLE`:** Strictly emitted whenever MPP is missing, zero, negative, NaN, Inf, or outside `[1e-4, 1000.0] µm/px`. **No default MPP is ever substituted.**

## 2. Exact Measurement Equations

$$\text{Area}_{\mu\text{m}^2} = N_{\text{positive}} \times \text{MPP}_x \times \text{MPP}_y, \qquad \text{Area}_{\text{mm}^2} = \frac{\text{Area}_{\mu\text{m}^2}}{1{,}000{,}000}$$

$$\text{Fibrosis \% (Denominator } D\text{)} = \frac{N_{\text{fibrosis} \cap D}}{N_D} \times 100$$

## 3. Strict Denominator & Measurement Separation

- Core denominators (always reported independently, never interchanged): `whole_image`, `eligible_tissue`, `eligible_cortex`, `eligible_interstitium`.
- Extended v3 compartment denominator (`additional_compartments`): `eligible_medulla` (strictly `UNAVAILABLE` unless valid medulla mask supplied).
- Extended v3 structural summaries (`structural_measurements`): `glomeruli`, `tubules`, `blood_vessels` (pixel count, 8-connected component count, $\mu\text{m}^2$, $\text{mm}^2$; strictly `UNAVAILABLE` when masks are absent).
- **Fibrosis vs. Collagen Separation:** AI U-Net fibrosis area (`AI_ESTIMATE`) and Ruifrok-Johnston collagen-associated staining area (`CLASSICAL_ESTIMATE`) are calculated and exported separately. Staining area is never described as total collagen mass or concentration.
- **Bounded-Memory WSI Streaming:** Two-pass $O(1)$-tile generator streaming verified flat at `2.26 MB` tile-iterator RAM (`95.4%` reduction at `4096×4096`, `64` tiles) with exact streaming entropy and no false `REFUSED` verdict when `full_canvas_built=False`.
