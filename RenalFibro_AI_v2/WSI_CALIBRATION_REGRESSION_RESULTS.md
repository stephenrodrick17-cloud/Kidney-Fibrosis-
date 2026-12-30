# Stage 3A — WSI Calibration Regression Results

**Project:** `D:\patent\RenalFibro_AI_v2\`  
**Date:** 2026-11-19  
**Test Data Policy:** Synthetic lossless OpenSlide-compatible multi-level pyramidal TIFFs only (`0` real KPMP/RENFAST images used where permissions remain unresolved).  
**Frozen Weights Used:** Real frozen RENFAST `checkpoint_best.pt` (SHA-256 `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb`, `threshold = 0.5`, unmodified).

---

## 1. Automated Test Execution Summary

| Test Suite | Command | Result | Scope & Runtime |
|---|---|---|---|
| **Stage 3A WSI Calibration Suite** | `C:\Users\asus\python.exe D:\patent\RenalFibro_AI_v2\WSI_CALIBRATION_TESTS.py` | **`6 passed, 0 failed`** | `20.08 s` — synthetic isotropic (`2048/512/256`, `0.55/2.20/4.40 µm/px`) & anisotropic (`0.55 × 1.10 µm/px`) 3-level WSI pyramids, preview vs tiled, coordinate mapping, double-rescale guard, cross-level consistency. |
| **Complete `RenalFibro_AI_v2` Pytest Suite** | `C:\Users\asus\python.exe -m pytest D:\patent\RenalFibro_AI_v2\tests -c D:\patent\RenalFibro_AI_v2\pyproject.toml -v` | **`31 passed, 0 failed`** | `48.04 s` — all `25` prior unit/integration/regression tests + `6` Stage 3A WSI calibration regression tests (`0` skipped). |
| **Legacy Strict Prototype Regression Suite** | `C:\Users\asus\python.exe D:\patent\prototype\PROTO_TESTS.py` | **`14/14 OK` (`0` errors)** | `7.77 s` — verified bit-exact baseline U-Net/FA parity and `checkpoint_best.pt` hash immutability post Stage 3A edits. |

---

## 2. Quantitative Cross-Pyramid & Preview vs. Tiled Verification Results

Synthetic ground-truth biopsy phantom:
- **Isotropic 3-level pyramid (`0.55 µm/px` native):**
  - Level 0: `2048 × 2048` (`ds = 1.0`, `0.55 µm/px`), known physical FOV area = **`1.268777 mm²`**.
  - Level 1: `512 × 512` (`ds = 4.0`, `2.20 µm/px`), known central tissue core (`1536 × 1536` at L0) = **`0.713687 mm²`**.
  - Level 2: `256 × 256` (`ds = 8.0`, `4.40 µm/px`).
- **Anisotropic 3-level pyramid (`0.55 × 1.10 µm/px` native):**
  - Rectangular FOV = `1.1264 mm × 2.2528 mm` = **`2.537550 mm²`**; tissue core = **`1.427372 mm²`**; Level 1 (`ds = 4.0`) = `(2.20, 4.40) µm/px`.

Observed outputs produced directly by `run_analysis_pipeline(...)`:

| Test Case | Mode / Cal Status | Native L0 MPP (`µm/px`) | Analysed Array MPP (`µm/px`) | DS Factor | Tiles (`wsi_tile_size`) | Whole Area (`mm²`) | Eligible Tissue Area (`mm²`) | AI Fibrosis (`%` of tissue) | AI Fibrosis Area (`mm²`) | Collagen OD (`%` of tissue) | Collagen Area (`mm²`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`L0_tiled`** (Level 0, `2048×2048`) | `EXPLORATORY` / `VERIFIED` | `(0.55, 0.55)` | `(0.55, 0.55)` | `1.0` | `1` (auto) | `1.268775` | `0.713686` | `22.6180%` | `0.161421` | `22.5694%` | `0.161075` |
| **`L1_prev`** (Level 1, `512×512`) | `EXPLORATORY` / `VERIFIED` | `(0.55, 0.55)` | `(2.20, 2.20)` | `4.0` | preview | `1.268775` | `0.713686` | `22.7058%` | `0.162048` | `22.3429%` | `0.159458` |
| **`L1_tiled_256`** (Level 1, `256`-tiled) | `EXPLORATORY` / `VERIFIED` | `(0.55, 0.55)` | `(2.20, 2.20)` | `4.0` | `4` (`256px`) | `1.268775` | `0.713686` | `23.3676%` | `0.166772` | `22.4548%` | `0.160257` |
| **`L2_prev`** (Level 2, `256×256`) | `EXPLORATORY` / `VERIFIED` | `(0.55, 0.55)` | `(4.40, 4.40)` | `8.0` | preview | `1.268775` | `0.713686` | `22.5939%` | `0.161249` | `22.1164%` | `0.157842` |
| **`Aniso_L1_prev`** (Aniso L1, `512×512`) | `EXPLORATORY` / `ANISOTROPIC_VERIFIED` | `(0.55, 1.10)` | `(2.20, 4.40)` | `4.0` | preview | `2.537550` | `1.427372` | `23.1344%` | `0.330213` | `22.3429%` | `0.318917` |
| **`Aniso_L2_rescaled`** (Aniso L2, `256×256`) | `EXPLORATORY` / `ANISOTROPIC_VERIFIED` | `(0.55, 1.10)` | `(4.40, 8.80)` | `8.0` | preview | `2.537550` | `1.427372` | `23.0279%` | `0.328694` | `22.1164%` | `0.315684` |

*(Note: `mode = EXPLORATORY` is triggered strictly by the 6-feature RGB OOD gate on the synthetic RGB phantom, confirming intact safety gating; cortical and interstitial denominators remained `available=False`, `value=None`, `provenance=UNAVAILABLE` across all runs.)*

---

## 3. Acceptance Criteria Checklist

- [x] **Correct MPP at every processing stage:** Separated `native_mpp`, `selected_level`, `level_downsample_x/y`, `preview_mpp`, and `tile_mpp` in ingestion, QC, tiling, inference, and reporting.
- [x] **No double downsampling:** `IngestedImage.mpp_x/y` reflects analysed array MPP (`verify_no_double_rescaling` raises `ValueError` on mismatch; `did_rescale=False` when array matches `4.1 µm/px`; `0.55 µm/px` L0 vs `2.20` L1 vs `4.40` L2 behave consistently).
- [x] **Correct physical-area calculation:** Whole FOV (`1.268775 mm²` / `2.537550 mm²`) and eligible tissue (`0.713686 mm²` / `1.427372 mm²`) match theoretical physical geometry across `1×`, `4×`, and `8×` pyramid levels (`< 0.01%` discrepancy from rational TIFF resolution encoding).
- [x] **Correct coordinate mapping:** Verified both `4×4 = 16` L0 tiles (`512px`, stepping `(0, 512, 1024, 1536)` at L0) and `2×2 = 4` L1 tiles (`256px`, mapping `(0, 1024)` to L0).
- [x] **Preview vs. tiled tested separately & cross-level consistency verified:** L0 tiled, L1 preview, L1 tiled (`256px`), and L2 preview agree within **`0.11 pp`** (`22.59%–22.71%` unmatched-chunking / `0.77 pp` with forced `256px` chunking) for real frozen U-Net predictions and within **`0.45 pp`** (`22.12%–22.57%`) for Ruifrok OD collagen.
- [x] **Anisotropic & strict out-of-range gating verified:** `L0` isotropic (`0.55 µm/px`, `0.134×`) and `L2` anisotropic (`8.80 µm/px` Y, `2.146×`) are cleanly refused (`OUT_OF_SCALE_RANGE`) unless `allow_wsi_level_rescaling=True` is explicitly granted.
- [x] **Existing regression tests still pass (`31/31` pytest + `14/14` legacy `PROTO_TESTS.py`).**
