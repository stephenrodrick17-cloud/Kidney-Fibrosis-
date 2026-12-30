# Phase 4 - Targeted Visual Review

**Purpose:** Prepare review images for the largest connected mask-disagreement regions. The review images are not diagnostic conclusions.

## Inputs and integrity

- Original input SHA-256: `f185f15817e23cff710e4a30a4b8da84c0b86732c22bcd33143f799882f8b6bf` (matches expected verified hash).
- Phase 2 U-Net mask SHA-256: `439ce7c4280d5e2a3077f54ba72fe1912e57a20b073b2bb8165f739080d1d663`.
- Phase 2 classical collagen mask SHA-256: `988f9bc8f081659a1b9f565c02c0e2ee0a261871429c91e7d5286dc9a250ae85`.
- Phase 2 image dimensions: 1024 x 695; original decode matches the saved Phase 2 RGB image pixel-for-pixel.
- Phase 3 component list SHA-256: `3dfd8bc9b7c45fe79230e06cd14155b4d66512ec78d06bbe054e68cbea84f945`.
- No inference, retraining, thresholds, segmentation, database writes, or Phase 2/3 file edits were performed.

## Review groups

- U-Net-only: top 10 of 3332 Phase 3 components, ranked by area.
- Collagen-only: top 10 of 734 8-connected components in the saved eligible-tissue collagen-only mask.
- Each crop includes original, U-Net mask, collagen mask, and agreement overlay. Crop ROI uses a 24 px contextual margin, clipped to image bounds. Every panel uses the same ROI and 2x nearest-neighbour display scaling.
- The overlay uses the saved Phase 2 agreement map, with a display-only cyan tint for <=5 px, amber tint for >5 through 20 px from the eligible-tissue boundary, and magenta boundary pixels. The selected connected component edge is white. These colors do not alter any mask.
- Component labels are IDs and geometric statistics only. Anatomical labels are intentionally unassigned; no regions are described as false positives or false negatives.

## U-Net-only regions to review

| Rank | Region ID | Area px | Centroid (x,y) | Bounding box inclusive | Median boundary distance px | Crop |
|---:|---:|---:|---:|---|---:|---|
| 1 | 7 | 42,824 | (844.1,264.5) | (625,0)-(1023,684) | 16.55 | `unet_only_rank_01_region_7.png` |
| 2 | 97 | 13,718 | (354.1,247.3) | (154,78)-(544,478) | 15.00 | `unet_only_rank_02_region_97.png` |
| 3 | 523 | 3,036 | (78.3,253.5) | (0,195)-(156,323) | 16.28 | `unet_only_rank_03_region_523.png` |
| 4 | 771 | 3,035 | (569.8,354.2) | (481,266)-(654,447) | 11.66 | `unet_only_rank_04_region_771.png` |
| 5 | 681 | 1,618 | (712.7,302.9) | (684,240)-(738,371) | 16.49 | `unet_only_rank_05_region_681.png` |
| 6 | 706 | 1,557 | (825.8,298.1) | (795,249)-(859,361) | 18.38 | `unet_only_rank_06_region_706.png` |
| 7 | 1195 | 1,057 | (820.0,380.2) | (786,346)-(870,405) | 12.04 | `unet_only_rank_07_region_1195.png` |
| 8 | 165 | 989 | (236.2,117.8) | (189,95)-(296,152) | 10.20 | `unet_only_rank_08_region_165.png` |
| 9 | 527 | 963 | (751.6,228.7) | (720,195)-(780,249) | 13.60 | `unet_only_rank_09_region_527.png` |
| 10 | 141 | 834 | (583.5,145.6) | (567,90)-(604,199) | 19.24 | `unet_only_rank_10_region_141.png` |

## Collagen-only regions to review

| Rank | Region ID | Area px | Centroid (x,y) | Bounding box inclusive | Median boundary distance px | Crop |
|---:|---:|---:|---:|---|---:|---|
| 1 | 148 | 20 | (355.4,260.8) | (351,258)-(359,263) | 2.24 | `collagen_only_rank_01_region_148.png` |
| 2 | 659 | 16 | (103.4,684.6) | (101,680)-(106,689) | 2.24 | `collagen_only_rank_02_region_659.png` |
| 3 | 234 | 15 | (488.1,345.5) | (486,344)-(491,347) | 2.00 | `collagen_only_rank_03_region_234.png` |
| 4 | 325 | 14 | (204.8,466.0) | (202,463)-(207,469) | 2.00 | `collagen_only_rank_04_region_325.png` |
| 5 | 126 | 13 | (498.7,209.4) | (497,207)-(500,213) | 2.24 | `collagen_only_rank_05_region_126.png` |
| 6 | 167 | 13 | (474.8,291.8) | (473,290)-(476,294) | 2.00 | `collagen_only_rank_06_region_167.png` |
| 7 | 402 | 12 | (55.5,522.7) | (52,522)-(59,523) | 3.00 | `collagen_only_rank_07_region_402.png` |
| 8 | 273 | 11 | (281.2,406.7) | (280,405)-(282,409) | 1.41 | `collagen_only_rank_08_region_273.png` |
| 9 | 545 | 11 | (154.5,636.4) | (151,636)-(157,637) | 2.00 | `collagen_only_rank_09_region_545.png` |
| 10 | 19 | 10 | (905.1,38.1) | (902,37)-(908,39) | 2.91 | `collagen_only_rank_10_region_19.png` |

## Image dimensions and review recommendation

- Full-image montage: `review_montage.png` (2048 x 1458 px), made of four unscaled, aligned 1024 x 695 panels plus fixed title bars.
- All top-ranked crops have matching coordinates across original and mask panels; a 24 px margin was applied where image bounds allow.
- These listed regions are candidates for expert pathology review because they are the largest connected areas of inter-method disagreement. The images alone do not establish which method is correct or whether any region represents fibrosis.
- `review_image_index.csv` maps each review image to its group and component ID(s), rank, crop coordinates, area, centroid, bounding box, and boundary-distance statistics.

Source files and their SHA-256 hashes were rechecked after image generation and remained unchanged.
