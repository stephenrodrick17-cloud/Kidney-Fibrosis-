# Phase 3 - Spatial Disagreement Audit

**Scope:** Post-hoc spatial analysis of the verified Phase 2 image and saved masks only. No inference was run; no source mask, threshold, checkpoint, prior report, or database record was changed.
**Interpretation:** Class labels below describe mask agreement patterns, not diagnostic truth. No region is called a false positive or false negative.

## Input integrity and definitions

- Original input SHA-256: `f185f15817e23cff710e4a30a4b8da84c0b86732c22bcd33143f799882f8b6bf` (verified).
- AI mask SHA-256: `439ce7c4280d5e2a3077f54ba72fe1912e57a20b073b2bb8165f739080d1d663` (verified against Phase 2 manifest).
- Collagen mask SHA-256: `988f9bc8f081659a1b9f565c02c0e2ee0a261871429c91e7d5286dc9a250ae85` (verified against Phase 2 manifest).
- Dimensions: 1024 x 695; eligible tissue: 635,108 pixels.
- Shared-positive = both masks positive; U-Net-only = AI positive and collagen negative; collagen-only = collagen positive and AI negative; shared-negative = both negative. All counts below are restricted to eligible tissue.
- Boundary distance is Euclidean distance (pixels) from an eligible pixel to the nearest excluded/background pixel. The image frame is padded as excluded. Proximity bands (5, 10, 20 px) are descriptive audit bins, not model thresholds.
- Connected components use 8-neighbour connectivity on U-Net-only eligible pixels.

## Pixel distribution

| Class | Pixels | % eligible tissue |
|---|---:|---:|
| Shared-positive | 319,619 | 50.3251% |
| U-Net-only positive | 133,406 | 21.0052% |
| Collagen-only positive | 1,557 | 0.2452% |
| Shared-negative | 180,526 | 28.4245% |

## Spatial distribution by fixed 4 x 4 image grid

Each cell reports class density among eligible pixels in that cell. Coordinates are zero-based, with x increasing rightward and y downward. Cell coordinates are half-open ranges.

| Cell (row,col) | x range | y range | Eligible px | Shared+ % | U-Net-only % | Collagen-only % | Shared- % |
|---|---:|---:|---:|---:|---:|---:|---:|
| (1,1) | [0,256) | [0,173) | 23,711 | 48.79 | 17.18 | 0.36 | 33.67 |
| (1,2) | [256,512) | [0,173) | 21,111 | 38.34 | 23.84 | 0.21 | 37.61 |
| (1,3) | [512,768) | [0,173) | 35,619 | 43.79 | 25.52 | 0.18 | 30.52 |
| (1,4) | [768,1024) | [0,173) | 36,534 | 31.70 | 38.79 | 0.14 | 29.37 |
| (2,1) | [0,256) | [173,347) | 43,762 | 37.13 | 24.28 | 0.12 | 38.47 |
| (2,2) | [256,512) | [173,347) | 42,883 | 32.70 | 22.67 | 0.28 | 44.35 |
| (2,3) | [512,768) | [173,347) | 43,355 | 50.79 | 24.33 | 0.17 | 24.71 |
| (2,4) | [768,1024) | [173,347) | 43,840 | 47.14 | 31.73 | 0.09 | 21.05 |
| (3,1) | [0,256) | [347,521) | 44,109 | 83.47 | 9.20 | 0.27 | 7.05 |
| (3,2) | [256,512) | [347,521) | 43,588 | 52.82 | 19.44 | 0.21 | 27.53 |
| (3,3) | [512,768) | [347,521) | 42,123 | 54.30 | 16.57 | 0.23 | 28.91 |
| (3,4) | [768,1024) | [347,521) | 43,835 | 39.08 | 24.24 | 0.06 | 36.62 |
| (4,1) | [0,256) | [521,695) | 43,736 | 85.21 | 6.85 | 0.70 | 7.24 |
| (4,2) | [256,512) | [521,695) | 43,168 | 60.60 | 16.70 | 0.28 | 22.41 |
| (4,3) | [512,768) | [521,695) | 43,148 | 54.21 | 16.43 | 0.40 | 28.97 |
| (4,4) | [768,1024) | [521,695) | 40,586 | 32.42 | 21.70 | 0.22 | 45.66 |

Values in the percentage columns are percentages of eligible pixels in the cell. Exact class pixel counts and densities for every grid cell are in `spatial_grid_distribution.csv`; the component-level table is in `unet_only_region_components.csv`.

The U-Net-only mask is spatially heterogeneous in this coarse grid: its highest cell density is cell (1,4), with 14,172 of 36,534 eligible pixels (38.79%); its lowest is cell (4,1), with 2,994 of 43,736 pixels (6.85%). This describes image-coordinate distribution only, not a named anatomical compartment.

## Boundary proximity by agreement class

| Class | Median distance (px) | <=5 px (% class) | >5-10 px (% class) | >10-20 px (% class) | >20 px (% class) |
|---|---:|---:|---:|---:|---:|
| Shared-positive | 13.00 | 14.54 | 22.96 | 36.16 | 26.34 |
| U-Net-only positive | 13.04 | 14.39 | 21.99 | 38.30 | 25.32 |
| Collagen-only positive | 2.00 | 92.49 | 2.57 | 3.53 | 1.41 |
| Shared-negative | 9.85 | 29.52 | 21.99 | 29.73 | 18.77 |

Eligible-tissue baseline distribution across the same bands: 18.96%, 22.43%, 34.70%, 23.91%. U-Net-only pixels are not enriched in the <=5 px band relative to this baseline (14.39% vs 18.96%); collagen-only pixels are markedly boundary-proximal (92.49% within 5 px). These are spatial associations with the eligibility-mask boundary only; they do not establish a cause, mask error, or anatomical interpretation.

## U-Net-only connected components

- Component count: 3,332 (8-connectivity).
- Area distribution (pixels): min 1; p25 1.0; median 3.0; p75 11.0; p90 43.9; max 42,824.
- Components by size: 1-10 px 2,485; 11-50 px 553; 51-200 px 220; >200 px 74.
- Largest 10 components account for 52.19% of U-Net-only pixels.

### Largest components

| Rank | Region ID | Area px | Centroid (x,y) | Bounding box (x0,y0)-(x1,y1) inclusive | Median boundary distance px | <=5 px of boundary | <=20 px of boundary |
|---:|---:|---:|---:|---|---:|---:|---:|
| 1 | 7 | 42,824 | (844.1,264.5) | (625,0)-(1023,684) | 16.55 | 6.97% | 62.80% |
| 2 | 97 | 13,718 | (354.1,247.3) | (154,78)-(544,478) | 15.00 | 8.33% | 71.95% |
| 3 | 523 | 3,036 | (78.3,253.5) | (0,195)-(156,323) | 16.28 | 8.89% | 69.37% |
| 4 | 771 | 3,035 | (569.8,354.2) | (481,266)-(654,447) | 11.66 | 8.20% | 96.84% |
| 5 | 681 | 1,618 | (712.7,302.9) | (684,240)-(738,371) | 16.49 | 3.21% | 68.60% |
| 6 | 706 | 1,557 | (825.8,298.1) | (795,249)-(859,361) | 18.38 | 0.71% | 54.66% |
| 7 | 1195 | 1,057 | (820.0,380.2) | (786,346)-(870,405) | 12.04 | 16.46% | 83.16% |
| 8 | 165 | 989 | (236.2,117.8) | (189,95)-(296,152) | 10.20 | 12.23% | 96.76% |
| 9 | 527 | 963 | (751.6,228.7) | (720,195)-(780,249) | 13.60 | 10.70% | 76.01% |
| 10 | 141 | 834 | (583.5,145.6) | (567,90)-(604,199) | 19.24 | 0.00% | 55.04% |

Boundary proximity is also reported for every component in the CSV, including min/median/mean/p90 distance and shares within 5, 10, and 20 pixels. The CSV contains one row per component, sorted by descending area; `anatomical_label` is `unclassified` throughout.

## Anatomy and measured observations

The saved eligible-tissue mask is not an anatomical compartment annotation. No registered glomerulus, tubule, vessel, or interstitium labels were provided with the reconstruction artifacts. The original image contains recognizable renal tissue architecture on visual review, but assigning disagreement components to named structures without aligned expert annotations would not be reliable. Accordingly, anatomical assignment is unclassified for every component.

Measured observations are the pixel counts, fixed-grid densities, connected components, and distance-to-eligibility-boundary statistics above. These do not establish that either method is correct, identify biological fibrosis, or explain why the masks disagree. Anatomical localization requires image-aligned independent compartment annotations or expert review.

## Output and reproducibility

- New output directory: `phase3_spatial_disagreement_audit/`.
- Region-level CSV: `unet_only_region_components.csv`.
- Spatial-grid class count/density CSV: `spatial_grid_distribution.csv`.
- This report: `phase3_spatial_disagreement_report.md`.
- Analysis used only saved Phase 2 mask arrays and eligible mask. No inference, segmentation, thresholding, or model operation was performed.
