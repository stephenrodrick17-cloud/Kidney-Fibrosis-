# Exact Inference Reconstruction — Recovery Status

## Status: STOPPED BEFORE INFERENCE

The exact source image for inference `inf_4c9a3c08b22d4501` was not recoverable. Per the task constraints, no inference was rerun and no substitute image or unrelated mask was used.

## Required input identity

- Expected input SHA-256: `f185f15817e23cff710e4a30a4b8da84c0b86732c22bcd33143f799882f8b6bf`
- Recorded dimensions: 1024 × 695, 711,680 pixels
- Image format recorded by the inference: JPEG
- Inference ID: `inf_4c9a3c08b22d4501`
- Image ID: `img_4c9a3c08b22d4501`
- Report ID: `v3rep_c031fd3a160e41`

## Recovery searches performed

1. SHA-256 checked 28,014 image files under `D:\patent`, Copilot session-state, and VS Code workspace storage: **no matching input**.
2. SHA-256 checked another 20,604 image-like files in `.gemini`, local temporary files, Downloads, Desktop, Pictures, Documents, VS Code global storage/history, and Windows Internet cache: **no matching input**.
3. Checked 81 ZIP archives in project and user cache/backup locations for embedded image files: **no matching input**.
4. Searched the local project tree for the inference, image, and report identifiers as filenames: **no corresponding files found**.
5. Checked the current shared Streamlit page: it reports no active analysis in the session.

The prior conversation image at `C:\Users\asus\AppData\Roaming\Code\User\workspaceStorage\vscode-chat-images\image-1796363311508.png` has the same 1024 × 695 dimensions but SHA-256 `6875b6776d58f2730394e32fd82a8e0a8f53a25d5f60ea07eae8c739ca629f11`. This is not the recorded input hash; it was rejected as a reconstruction source.

## Checkpoint verification

Checkpoint path:

`D:\patent\stage2A_audit\renfast_baseline_run\checkpoint_best.pt`

- Persisted inference SHA-256: `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb`
- Read-only observed SHA-256: `674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb`
- Result: **MATCH**

The checkpoint was not modified.

## Recoverable configuration

The read-only database record and report provenance recover these settings:

- Checkpoint hash and path above.
- Segmentation threshold: `0.5`.
- Validation mode: `SCRATCH_VISUALIZATION`.
- Non-streaming/standard image path (`streaming_mode = 0`; image is not WSI).
- Recorded stain label: Masson's Trichrome.
- Physical calibration/MPP: unavailable.
- Execution provenance: histology-only, WSI processing mode `preview`.
- Software provenance record: version `3.0.1-v3f0`, commit `ff13822`.

The database does **not** preserve every invocation detail (for example, explicit TTA/ensemble flags or inference device). The linked report row has null JSON/PDF/CSV paths. The original source image is the decisive missing requirement even if these remaining settings could be resolved.

## Mask/output search findings

The persisted `physical_measurements` rows contain whole-image and eligible-tissue pixel counts and percentages, not the probability map, binary masks, or their pixelwise intersection. No probability map or masks keyed to this inference were found in available temporary or project outputs.

Other generic mask files do exist under `V4_Independent_Research`, but their `original_image.png` and masks are 1024 × 682, not 1024 × 695, and they are not linked to this inference ID or input hash. The candidate tissue mask contains 623,432 pixels, its `ai_in_tissue_mask.npy` contains 154,866 positives, and its `collagen_in_tissue_mask.npy` contains 136,687 positives; these do not match the target run's 635,108 eligible pixels, 453,025 eligible AI positives, and 321,176 eligible collagen positives. They were not used.

The linked integrated-report record has no saved JSON, CSV, or PDF path. Existing records and reports were not modified.

## Outputs not produced

Because exact input and mask pixels are unavailable, none of the following were created:

- `original_image.png`
- `eligible_tissue_mask.png`
- `unet_probability_map.png`
- `unet_fibrosis_mask.png`
- `classical_collagen_mask.png`
- `combined_colour_overlay.png`
- Exact TP/TN/FP/FN, Dice, IoU, sensitivity, specificity, or pixel agreement outputs

The persisted marginal counts from the previous audit are not sufficient to reconstruct per-pixel masks or their overlap.

## Resume requirement

Provide the original JPEG whose SHA-256 is exactly:

`f185f15817e23cff710e4a30a4b8da84c0b86732c22bcd33143f799882f8b6bf`

Once that exact file is available, the masks can be regenerated with the verified checkpoint and threshold, then checked against the persisted positive-pixel counts before exporting any visual comparison. No source code, checkpoint, thresholds, or prior inference/report/database records were changed for this recovery attempt.
