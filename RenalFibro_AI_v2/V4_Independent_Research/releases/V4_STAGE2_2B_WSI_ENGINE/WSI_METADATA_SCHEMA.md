# Whole Slide Image (WSI) Metadata Schema Specification
**Document ID:** `SPEC-WSI-META-V4`  
**Stage:** Stage 2.2B — Multi-Scale WSI Processing Engine  
**Release:** `V4_STAGE2_2B_WSI_ENGINE`  
**Classification:** Technical Architecture Specification (RUO)

---

## 1. Scope & Objective
This specification establishes the authoritative schema, extraction protocol, and integrity requirements for Whole Slide Image (WSI) metadata within the RenalFibro-AI V4 platform. WSIs in renal pathology originate from multiple scanner vendors (e.g., Aperio Leica, Hamamatsu NanoZoomer, 3DHISTECH) and exhibit multi-gigabyte pyramidal structures requiring strict provenance, non-destructive parsing, and MPP (microns per pixel) integrity.

---

## 2. Core Metadata Data Structures

```python
@dataclass(frozen=True)
class WSILevelInfo:
    level: int                           # 0-indexed pyramid level
    dimensions: tuple[int, int]          # (width_px, height_px)
    downsample: float                    # Magnification factor relative to Level 0 (>= 1.0)
    mpp_x: float | None                  # Effective horizontal physical spacing (um/px)
    mpp_y: float | None                  # Effective vertical physical spacing (um/px)

@dataclass(frozen=True)
class WSIMetadata:
    slide_id: str                        # Deterministic slide identifier (filename stem or UUID)
    source_path: str                     # Absolute filesystem path or URI
    file_format: str                     # SVS, NDPI, TIFF, MRXS, BIF, or SYNTHETIC
    file_size_bytes: int                 # Physical size on disk in bytes
    sha256_checksum: str                 # Cryptographic hash of image file (or lazy marker)
    level0_dimensions: tuple[int, int]   # Native baseline dimensions (width, height)
    level_count: int                     # Total available pyramid levels
    level_dimensions: tuple[tuple[int, int], ...]
    level_downsamples: tuple[float, ...]
    levels: tuple[WSILevelInfo, ...]     # Per-level structural metadata
    native_mpp_x: float | None           # Native horizontal microns per pixel at Level 0
    native_mpp_y: float | None           # Native vertical microns per pixel at Level 0
    is_anisotropic: bool                 # Flag: True if |mpp_x - mpp_y| > 1e-4 um
    objective_magnification: float | None # Scanner objective power (e.g., 20.0, 40.0)
    vendor: str | None                   # Scanner vendor identifier
    color_mode: str                      # RGB, RGBA, or Grayscale
    tile_width: int | None               # Internal TIFF tile width if chunked
    tile_height: int | None              # Internal TIFF tile height if chunked
    is_valid: bool                       # Header and dimension integrity status
    calibration_status: str              # VERIFIED, UNCALIBRATED, or ANISOTROPIC_VERIFIED
    notes: str                           # Extraction provenance and parser notes
    vendor_properties: dict[str, str]    # Complete raw vendor property key-value map
```

---

## 3. Strict MPP Integrity Guard
1. **No Heuristic Guessing:** Under no circumstances does the engine guess or infer `mpp_x` or `mpp_y` from `objective_magnification` alone. A 40x scan can range from 0.23 to 0.28 um/px depending on numerical aperture and camera sensor pixel pitch.
2. **Explicit Tag Requirements:**
   - **Aperio SVS:** Extracted strictly from `openslide.mpp-x` and `openslide.mpp-y` or parsed from the `ImageDescription` TIFF tag header string `MPP = X.XXXX`.
   - **Hamamatsu NDPI:** Extracted from physical sensor pitch tags `Hamamatsu.SourceLens` and physical dimension headers.
   - **Missing MPP:** If tags are absent, `native_mpp_x` and `native_mpp_y` remain `None`, and `calibration_status` is marked `UNCALIBRATED`.
3. **Anisotropy Threshold:** If $|mpp_x - mpp_y| > 10^{-4} \ \mu\text{m}$, `is_anisotropic` is set to `True`, alerting downstream spatial quantification modules that separate horizontal and vertical calibration factors must be maintained.

---

## 4. Multi-Resolution Pyramid Invariants
- **Level 0 (Native Scan):** Downsample factor is strictly $1.0000$.
- **Downsample Monotonicity:** $1.0 = d_0 < d_1 < d_2 < \dots < d_{L-1}$.
- **Dimension Consistency:** At each level $k$, $W_k \approx \mathrm{round}(W_0 / d_k)$ and $H_k \approx \mathrm{round}(H_0 / d_k)$.
- **Effective MPP Scaling:** $\mathrm{mpp}_{x, k} = \mathrm{native\_mpp}_x \times d_k$.
