# COLLAGEN OPTICAL DENSITY POLICY VERSIONING AUDIT
## RenalFibro-AI (v2) Chromophore Quantification Engine

**Document Version:** 1.0  
**Status:** Audited, Specified & Verified  
**Date:** 2026-11-19  
**System Location:** `src/collagen_quantification/quantifier.py`  
**Reference Standards:** Ruifrok & Johnston (Anal. Quant. Cytol. Histol. 2001)  

---

## 1. Executive Summary

Optical density (OD) spectrophotometric quantification of histological stains (Masson's Trichrome aniline blue and Picrosirius Red Sirius Red) measures chromophore absorption according to the Beer-Lambert law:
$$\text{OD} = -\log_{10}\left(\frac{I}{I_0}\right)$$

In earlier prototype versions, an internal distributional truncation existed:
- The mean optical density in collagen-positive regions (`mean_collagen_od_in_positive`) was computed unclipped (often reaching values between $2.5$ and $3.2$ in intensely stained fibrous tracts).
- However, the accompanying optical density histogram was constrained to $[0.0, 2.0]$ across 8 bins (`bins=8, range=(0.0, 2.0)`).
- Consequently, all pixels with $\text{OD} > 2.0$ were artificially clipped into the highest bin ($[1.75, 2.0]$), obscuring the true upper tail and causing an apparent contradiction between the reported mean ($> 2.0$) and the histogram upper bound ($2.0$).

To fix this while strictly preserving reproducibility for historical audits, RenalFibro-AI implements **explicit optical density policy versioning**.

---

## 2. Specification of Optical Density Policies

| Specification Attribute | Policy: `standard_4_0` (Default) | Policy: `legacy_2_0` (Backward Compatibility) |
| :--- | :--- | :--- |
| **Primary Purpose** | Research standard for high-density collagen | Replicating legacy prototype runs |
| **Dynamic Range** | $[0.0, 4.0]$ OD units | $[0.0, 2.0]$ OD units |
| **Histogram Bins** | 16 bins | 8 bins |
| **Bin Width** | $0.25$ OD units | $0.25$ OD units |
| **Bin Edges** | `(0.0, 0.25, 0.50, ..., 3.75, 4.0)` | `(0.0, 0.25, 0.50, ..., 1.75, 2.0)` |
| **Saturation Cap** | $4.0$ OD units (`od_saturation_cap=4.0`) | $2.0$ OD units (`od_saturation_cap=2.0`) |
| **High OD Capture** | Accurately places intense stains ($> 2.0$) in upper bins | Clamps all values $> 2.0$ into $[1.75, 2.0]$ |
| **Reported Provenance**| `ValueProvenance.CLASSICAL_ESTIMATE` | `ValueProvenance.CLASSICAL_ESTIMATE` |
| **Metadata Tag** | `od_measurement_policy: "standard_4_0"` | `od_measurement_policy: "legacy_2_0"` |

---

## 3. Immutability and Historical Output Protection

1. **Every Payload Records Policy:**
   `CollagenQuantificationResult.to_summary_dict()` explicitly outputs:
   - `od_measurement_policy`: `"standard_4_0"` or `"legacy_2_0"`.
   - `max_collagen_od_in_tissue`: True observed maximum unclipped optical density in tissue.
   - `od_saturation_cap`: The upper bound used for histogram computation ($4.0$ or $2.0$).
2. **No Historical Reinterpretation:**
   Historical records from Stage 2A and Stage 2B that were run under the legacy $[0.0, 2.0]$ regime retain their recorded histograms. The pipeline never retroactively recalculates or reinterprets stored ledger entries.
3. **No Impact on Frozen Fibrosis Model:**
   The deep-learning U-Net model (`checkpoint_best.pt`) operates on normalized RGB pixel inputs and uses a frozen threshold of `0.5`. It does not rely on the optical density histogram policy; therefore, this policy update leaves model weights and binary segmentation masks completely untouched.

---

## 4. Test Evidence

- `test_collagen_od_standard_dynamic_range` (`tests/unit/test_collagen_od_consistency.py`):
  Confirms that under `standard_4_0`, 16 bins spanning $[0.0, 4.0]$ are emitted and high OD values are correctly captured.
- `test_collagen_od_policy_isolation` (`tests/unit/test_stage3d_edge_cases_and_coordinates.py`):
  Confirms that both `standard_4_0` and `legacy_2_0` policies run independently without cross-talk and faithfully serialize their policy metadata.
