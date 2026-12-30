# Stage 5A — Physical Optical Calibration & Area Measurement Specification

**Project:** `D:\patent\RenalFibro_AI_v2\`  
**Primary Module:** [`src/ingestion/calibration.py`](file:///D:/patent/RenalFibro_AI_v2/src/ingestion/calibration.py)  
**Integrated Modules:** [`src/ingestion/loader.py`](file:///D:/patent/RenalFibro_AI_v2/src/ingestion/loader.py), [`src/measurement/engine.py`](file:///D:/patent/RenalFibro_AI_v2/src/measurement/engine.py), [`src/quality_control/qc_engine.py`](file:///D:/patent/RenalFibro_AI_v2/src/quality_control/qc_engine.py), [`src/reporting/exporter.py`](file:///D:/patent/RenalFibro_AI_v2/src/reporting/exporter.py)

---

## 1. Calibration Priority Hierarchy & Non-Substitution Guarantee

Every ingested image or WSI resolves its native Level-0 physical pixel spacing `(mpp_x, mpp_y)` in micrometres per pixel ($\mu\text{m/px}$) through `resolve_physical_calibration()` in strict priority order:

| Priority | Source Enum (`CalibrationSource`) | Mechanism & Format Support | Verification Status |
| :---: | :--- | :--- | :--- |
| **1a** | `header_openslide` | OpenSlide properties `openslide.mpp-x`, `openslide.mpp-y` for `.svs`, `.ndpi`, `.mrxs`, `.scn`, `.bif`, and OpenSlide-readable pyramidal `.tif`/`.tiff` | Tested on synthetic OpenSlide-readable pyramidal TIFFs; **unverified on real `.ndpi`/`.mrxs`/`.scn`/`.bif` scanner files** |
| **1b** | `header_ome_xml` | OME-XML `<Pixels PhysicalSizeX="..." PhysicalSizeY="..." PhysicalSizeXUnit="..." PhysicalSizeYUnit="..."/>` with exact unit conversion (`µm`/`um` $\times 1$, `mm` $\times 1000$, `cm` $\times 10000$, `m` $\times 10^6$, `nm` $\times 10^{-3}$) | Implemented & tested on synthetic OME-TIFF and unit strings |
| **1c** | `header_tiff` | Classic TIFF tags `XResolution`, `YResolution`, `ResolutionUnit` (`2` = inch $\rightarrow 25400\,\mu\text{m}$; `3` = cm $\rightarrow 10000\,\mu\text{m}$) | Implemented & tested on synthetic TIFFs |
| **2** | `stage_micrometer` | External `StageMicrometerCalibration` record (`calibration_id`, known ruling distance $\mu\text{m}$, repeated pixel measurements along X and optional Y, reading tolerance, ruling tolerance, objective label, timestamp, micrometer image SHA-256) | Implemented & tested (isotropic, anisotropic, uncertainty propagation) |
| **3** | `user_supplied` | Explicit `SampleMetadata(user_mpp_x=..., user_mpp_y=..., calibration_id=..., calibration_scope=...)` validated strictly against physical bounds | Implemented & tested |
| **4** | `UNAVAILABLE` | Emitted whenever no valid source exists or supplied values fail validation. **NEVER silently substitutes default MPP (e.g., `0.25`, `0.5`, or `4.1`).** | Enforced across ingestion, QC, measurement engine, JSON, CSV, PDF |

---

## 2. Strict Validation Bounds (`is_valid_mpp`)

A candidate MPP value $m$ is accepted **if and only if**:
1. $m$ is numeric (not `None`, not `bool`, parseable as `float`),
2. `math.isfinite(m)` is `True` (rejects `NaN`, `+\infty`, `-\infty`),
3. $10^{-4}\ \mu\text{m/px} \le m \le 1000.0\ \mu\text{m/px}$ (rejects `0`, negative values, and physically implausible optical spacings).

Any invalid header, micrometer, or user-supplied MPP forces `mpp_x = None`, `mpp_y = None`, `calibration_source = "UNAVAILABLE"`, and populates an explicit `calibration_invalid_reason` string propagated into `IngestedImage`, `QualityControlReport`, `QuantitativeMeasurementReport`, JSON, CSV, and PDF outputs.

---

## 3. Exact Physical Area & Uncertainty Formulae

For any positive pixel count $N$ evaluated at analysed pyramid level spacing $(m_x, m_y)$ in $\mu\text{m/px}$ (where $m_x = m_{x,\text{native}} \cdot d_x$ and $m_y = m_{y,\text{native}} \cdot d_y$):

$$\text{pixel\_area}_{\mu\text{m}^2} = m_x \cdot m_y$$

$$\text{area}_{\mu\text{m}^2} = N \cdot m_x \cdot m_y$$

$$\text{area}_{\text{mm}^2} = \frac{\text{area}_{\mu\text{m}^2}}{1{,}000{,}000}$$

### Stage-Micrometer Uncertainty Propagation

When calibrated via `StageMicrometerCalibration` with $n_x$ repeated pixel readings $p_{x,1},\dots,p_{x,n_x}$ across known distance $D_x$, pixel reading tolerance $\delta p$, and stage ruling relative tolerance $u_{\text{ruling}}$:

$$u_{\text{rel},x} = \sqrt{\left(\frac{s(m_x)/\sqrt{n_x}}{\bar{m}_x}\right)^2 + \left(\frac{\delta p}{\bar{p}_x}\right)^2 + u_{\text{ruling}}^2}$$

with analogous $u_{\text{rel},y}$ along Y (or $u_{\text{rel},y} = u_{\text{rel},x}$ for isotropic calibration). The combined relative physical area uncertainty is propagated in quadrature:

$$u_{\text{rel},A} = \sqrt{u_{\text{rel},x}^2 + u_{\text{rel},y}^2}, \qquad \delta A_{\text{mm}^2} = A_{\text{mm}^2} \cdot u_{\text{rel},A}$$

---

## 4. Separation of Pixel Fractions vs. Physical Areas

- **When calibrated (`calibration_verified=True`):** Both dimensionless pixel fractions (`fibrosis_area_percent`, `collagen_area_percent`) and calibrated physical areas (`denominator_area_um2`, `denominator_area_mm2`, `fibrosis_area_um2`, `fibrosis_area_mm2`, `collagen_area_um2`, `collagen_area_mm2`, and optional `*_uncertainty_mm2`) are reported with full calibration provenance.
- **When uncalibrated (`calibration_verified=False`, e.g., `SCRATCH_VISUALIZATION`):** Every physical area field (`*_um2`, `*_mm2`, `*_uncertainty_mm2`) is strictly `None` / `UNAVAILABLE`. Dimensionless pixel fractions remain explicitly labelled with `SCRATCH_UNCALIBRATED` provenance and never masquerade as validated clinical percentages.
- **Compartment Denominators (`eligible_cortex`, `eligible_interstitium`):** Remain strictly `available=False` / `UNAVAILABLE` unless verified reference annotations or validated compartment weights are supplied.

---

## 5. Provenance & Auditability Caveat

Every analysis run records:
- Input sample name, path, and SHA-256 hash (`ingestion.input_sha256`),
- Frozen model checkpoint path, SHA-256 hash, and binarization threshold (`fibrosis.checkpoint_sha256`, `fibrosis.threshold`),
- Software version (`2.1.0-stage5a`) and Git short commit (`d8300e9`) (`software_version`, `git_commit`),
- Preprocessing configuration (`preprocessing_config`: mode, tile size, target MPP, rescaling flag, canvas budget),
- Native vs. analysed MPP-x/y, level downsample factors, calibration source, calibration ID, calibration UTC timestamp, relative uncertainty, and invalid reason,
- Denominator definition, `ValueProvenance`, `ReliabilityTier`, `rejection_recommended`, and rejection reasons.

> **Audit Integrity Note:** The local SQLite provenance ledger and hash-chained execution record (`src/validation/execution_record.py`) provide local tamper detection only. They are **not** cryptographically immutable unless independently signed, externally anchored, or backed up to write-once external storage.
