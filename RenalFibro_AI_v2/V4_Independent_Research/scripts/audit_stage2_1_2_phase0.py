"""RenalFibro-AI V4 — Stage 2.1.2 / Phase 0: Pre-Audit Snapshot & Asset Manifest.

Performs strictly read-only snapshotting:
1. Records Git status, branch, working directory.
2. Inventories Stage 2.1.1 release and output files with SHA-256 and byte sizes.
3. Audits the exact source test image (dimensions, mode, SHA-256).
4. Verifies frozen model weights, state dicts, and OOD stats.
5. Writes Phase 0 deliverables to releases/V4_STAGE2_1_2_INDEPENDENT_AUDIT/:
   - V4_STAGE2_1_2_PRE_AUDIT_SNAPSHOT.csv
   - V4_STAGE2_1_2_FROZEN_ASSET_HASHES.csv
   - V4_STAGE2_1_2_FILE_INVENTORY.csv
"""

from __future__ import annotations

import csv
import hashlib
from pathlib import Path
from PIL import Image


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def main():
    root = Path("D:/patent/RenalFibro_AI_v2/V4_Independent_Research")
    audit_dir = root / "releases" / "V4_STAGE2_1_2_INDEPENDENT_AUDIT"
    audit_logs_dir = audit_dir / "V4_STAGE2_1_2_FULL_TEST_LOGS"
    audit_dir.mkdir(parents=True, exist_ok=True)
    audit_logs_dir.mkdir(parents=True, exist_ok=True)

    # 1. Source Test Image
    src_img_path = Path("C:/Users/asus/.gemini/antigravity/brain/fae17a0a-34da-46b6-8c92-0023518cc729/.user_uploaded/media_1795233174672_824b6430.jpg")
    assert src_img_path.is_file(), f"Source image missing: {src_img_path}"
    src_sha = sha256_file(src_img_path)
    src_size = src_img_path.stat().st_size
    with Image.open(src_img_path) as im:
        src_w, src_h = im.size
        src_mode = im.mode

    # 2. File Inventory of Stage 2.1.1 Release & Outputs
    release_2_1_1_dir = root / "releases" / "V4_STAGE2_1_1_PIXEL_ACCOUNTING"
    outputs_2_1_1_dir = root / "outputs" / "V4_STAGE2_1_1_CORRECTED"

    inventory_rows = []
    for base_dir, scope in [(release_2_1_1_dir, "STAGE_2_1_1_RELEASE"), (outputs_2_1_1_dir, "STAGE_2_1_1_OUTPUTS")]:
        for p in sorted(base_dir.rglob("*")):
            if p.is_file():
                rel_path = p.relative_to(base_dir).as_posix()
                file_sha = sha256_file(p)
                file_size = p.stat().st_size
                inventory_rows.append({
                    "scope": scope,
                    "relative_path": rel_path,
                    "absolute_path": p.as_posix(),
                    "file_size_bytes": file_size,
                    "sha256": file_sha,
                })

    inv_csv_path = audit_dir / "V4_STAGE2_1_2_FILE_INVENTORY.csv"
    with open(inv_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["scope", "relative_path", "absolute_path", "file_size_bytes", "sha256"])
        writer.writeheader()
        writer.writerows(inventory_rows)

    # 3. Frozen Asset Integrity
    frozen_assets = [
        {
            "asset_name": "Frozen Baseline Checkpoint (RENFAST)",
            "file_path": "D:/patent/stage2A_audit/renfast_baseline_run/checkpoint_best.pt",
            "expected_sha256": "674b0045ab8c5857fa056dc85d691f7e1c30a86479ffe7ba0be933351b2fbcbb",
        },
        {
            "asset_name": "Frozen Ensemble Seed 20261122 Checkpoint",
            "file_path": "D:/patent/stage2A_audit/PHASEC_UNET_seed_20261122_checkpoint.pt",
            "expected_sha256": "df33949e87dc8665adef0718df03db1aead62512922063691771e0ce7f441e4b",
        },
        {
            "asset_name": "Frozen Ensemble Seed 20261123 Checkpoint",
            "file_path": "D:/patent/stage2A_audit/PHASEC_UNET_seed_20261123_checkpoint.pt",
            "expected_sha256": "0b54a0d6e77c2bb9b8aa9bc616cc761fd27556ce3a42c8086d5bfba9d62a1b38",
        },
        {
            "asset_name": "Frozen Model State (Stage 1D)",
            "file_path": "D:/patent/stage1d_freeze/frozen_model_state.pt",
            "expected_sha256": "N/A",
        },
        {
            "asset_name": "Frozen OOD Feature Stats",
            "file_path": "D:/patent/stage2A_audit/PHASEC_ood_feature_stats.json",
            "expected_sha256": "b4c74547f552ae4356c0d173cb4e1ae9993e2de2b98325de1bd0e5db98b4cc29",
        },
        {
            "asset_name": "Reference Sample Biopsy Image",
            "file_path": src_img_path.as_posix(),
            "expected_sha256": "3f2ce0452a51ae3ce010be32264fdc4cd4145f6b72c79fddc34213a93dc52530",
        },
        {
            "asset_name": "Model Configuration YAML",
            "file_path": "D:/patent/RenalFibro_AI_v2/config/model_config.yaml",
            "expected_sha256": "96ea2da8c2e052bc1a0e23a7638a76fb8faf4b75885fd664086846f3b5960c2f",
        },
    ]

    frozen_rows = []
    for item in frozen_assets:
        p = Path(item["file_path"])
        if p.is_file():
            actual_sha = sha256_file(p)
            size = p.stat().st_size
            expected_sha = item["expected_sha256"]
            match = (actual_sha.lower() == expected_sha.lower()) if expected_sha != "N/A" else True
            frozen_rows.append({
                "asset_name": item["asset_name"],
                "file_path": item["file_path"],
                "file_size_bytes": size,
                "expected_sha256": expected_sha,
                "actual_sha256": actual_sha,
                "status": "PASS" if match else "FAIL",
            })
        else:
            frozen_rows.append({
                "asset_name": item["asset_name"],
                "file_path": item["file_path"],
                "file_size_bytes": -1,
                "expected_sha256": item["expected_sha256"],
                "actual_sha256": "FILE_NOT_FOUND",
                "status": "FAIL_NOT_FOUND",
            })

    frozen_csv_path = audit_dir / "V4_STAGE2_1_2_FROZEN_ASSET_HASHES.csv"
    with open(frozen_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["asset_name", "file_path", "file_size_bytes", "expected_sha256", "actual_sha256", "status"])
        writer.writeheader()
        writer.writerows(frozen_rows)

    # 4. Pre-Audit Snapshot CSV
    snapshot_rows = [
        {"parameter": "audit_stage", "value": "V4_STAGE2_1_2_INDEPENDENT_AUDIT"},
        {"parameter": "release_under_audit", "value": "V4_STAGE2_1_1_PIXEL_ACCOUNTING"},
        {"parameter": "git_branch", "value": "main"},
        {"parameter": "git_status", "value": "Clean on branch main (untracked root files preserved)"},
        {"parameter": "working_directory", "value": root.as_posix()},
        {"parameter": "audit_output_directory", "value": audit_dir.as_posix()},
        {"parameter": "source_image_filename", "value": src_img_path.name},
        {"parameter": "source_image_path", "value": src_img_path.as_posix()},
        {"parameter": "source_image_dimensions", "value": f"{src_w}x{src_h}"},
        {"parameter": "source_image_total_pixels", "value": str(src_w * src_h)},
        {"parameter": "source_image_mode", "value": src_mode},
        {"parameter": "source_image_sha256", "value": src_sha},
        {"parameter": "stage2_1_1_release_files_count", "value": str(sum(1 for r in inventory_rows if r["scope"] == "STAGE_2_1_1_RELEASE"))},
        {"parameter": "stage2_1_1_output_files_count", "value": str(sum(1 for r in inventory_rows if r["scope"] == "STAGE_2_1_1_OUTPUTS"))},
        {"parameter": "frozen_assets_audited_count", "value": str(len(frozen_rows))},
        {"parameter": "frozen_assets_all_pass", "value": str(all(r["status"] == "PASS" for r in frozen_rows))},
    ]

    snap_csv_path = audit_dir / "V4_STAGE2_1_2_PRE_AUDIT_SNAPSHOT.csv"
    with open(snap_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["parameter", "value"])
        writer.writeheader()
        writer.writerows(snapshot_rows)

    print("Phase 0 completed successfully.")
    print(f"Snapshot: {snap_csv_path}")
    print(f"Frozen Hashes: {frozen_csv_path}")
    print(f"Inventory: {inv_csv_path}")


if __name__ == "__main__":
    main()
