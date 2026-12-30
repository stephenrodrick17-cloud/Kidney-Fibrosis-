"""
RenalFibro-AI V4 - Comprehensive Test Suite Audit Runner
Executes all test suites across V4 and V3, recording granular pass/skip/fail metrics
into releases/V4_STAGE2_2B_1_INDEPENDENT_AUDIT/TEST_MATRIX.csv.
"""

import os
import sys
import subprocess
import csv
import re

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ROOT_DIR = os.path.abspath(os.path.join(BASE_DIR, ".."))
AUDIT_DIR = os.path.join(BASE_DIR, "releases", "V4_STAGE2_2B_1_INDEPENDENT_AUDIT")

TEST_TARGETS = [
    # Stage 2.2B Focused
    {"suite": "Stage 2.2B WSI Engine Focused", "path": r"V4_Independent_Research\tests\test_stage2_2b_wsi_engine.py"},

    # V4 Architecture & Anatomy
    {"suite": "V4 Anatomy Contracts & Modules", "path": r"V4_Independent_Research\tests\test_anatomy_contracts_and_modules.py"},
    {"suite": "V4 Anatomy Geometry & Calibration", "path": r"V4_Independent_Research\tests\test_anatomy_geometry_and_calibration.py"},
    {"suite": "V4 Anatomy Consistency & Interstitium", "path": r"V4_Independent_Research\tests\test_anatomy_consistency_and_interstitium.py"},
    {"suite": "V4 Anatomy Model Registry", "path": r"V4_Independent_Research\tests\test_anatomy_model_registry.py"},
    {"suite": "V4 Stage 2.1 Forensic Reconciliation", "path": r"V4_Independent_Research\tests\test_stage2_1_forensic_reconciliation.py"},
    {"suite": "V4 Stage 2.1.2 Independent Audit", "path": r"V4_Independent_Research\tests\test_stage2_1_2_independent_audit.py"},
    {"suite": "V4 Regression Preserves V3", "path": r"V4_Independent_Research\tests\test_v4_regression_preserves_v3.py"},

    # V3 Regression & WSI
    {"suite": "V3 Regression WSI Calibration", "path": r"tests\regression\test_wsi_calibration.py"},
    {"suite": "V3 Legacy Parity & Baseline Immutability", "path": r"tests\regression\test_legacy_parity_and_baseline_immutability.py"},

    # V3 Unit Tests
    {"suite": "V3 Ingestion QC & Tiling", "path": r"tests\unit\test_ingestion_qc_and_tiling.py"},
    {"suite": "V3 Pathologist Annotation IO", "path": r"tests\unit\test_pathologist_annotation_io.py"},
    {"suite": "V3 Collagen OD Consistency", "path": r"tests\unit\test_collagen_od_consistency.py"},
    {"suite": "V3 Compartments Collagen Measurements", "path": r"tests\unit\test_compartments_collagen_measurements.py"},
    {"suite": "V3 Output Consistency", "path": r"tests\unit\test_stage4a_output_consistency.py"},
    {"suite": "V3 Integrated Platform", "path": r"tests\unit\test_v3_integrated_platform.py"},
]


def run_suite(target: dict) -> dict:
    rel_path = target["path"]
    full_path = os.path.join(ROOT_DIR, rel_path)
    if not os.path.exists(full_path):
        return {
            "test_suite": target["suite"],
            "target_path": rel_path,
            "passed": 0,
            "failed": 0,
            "skipped": 0,
            "total": 0,
            "exit_code": -1,
            "verdict": "FILE_NOT_FOUND",
            "notes": "Target test file does not exist"
        }

    env = os.environ.copy()
    env["PYTHONPATH"] = f"{os.path.join(BASE_DIR, 'src')};{os.path.join(ROOT_DIR, 'src')}"

    cmd = [r"C:\Users\asus\python.exe", "-m", "pytest", full_path, "-v", "--tb=short"]
    try:
        proc = subprocess.run(cmd, env=env, cwd=ROOT_DIR, capture_output=True, text=True, timeout=120)
        output = proc.stdout + "\n" + proc.stderr

        # Parse pytest output
        passed = len(re.findall(r"\bPASSED\b", output))
        failed = len(re.findall(r"\bFAILED\b", output))
        skipped = len(re.findall(r"\bSKIPPED\b", output))
        total = passed + failed + skipped

        if proc.returncode == 0:
            verdict = "PASS"
        elif failed > 0:
            verdict = "FAIL"
        elif skipped == total and total > 0:
            verdict = "ALL_SKIPPED"
        else:
            verdict = f"EXIT_{proc.returncode}"

        return {
            "test_suite": target["suite"],
            "target_path": rel_path,
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "total": total,
            "exit_code": proc.returncode,
            "verdict": verdict,
            "notes": "Completed cleanly" if proc.returncode == 0 else f"Failures: {failed}, Skips: {skipped}"
        }
    except subprocess.TimeoutExpired:
        return {
            "test_suite": target["suite"],
            "target_path": rel_path,
            "passed": 0,
            "failed": 0,
            "skipped": 0,
            "total": 0,
            "exit_code": -999,
            "verdict": "TIMEOUT",
            "notes": "Execution exceeded 120s timeout"
        }
    except Exception as e:
        return {
            "test_suite": target["suite"],
            "target_path": rel_path,
            "passed": 0,
            "failed": 0,
            "skipped": 0,
            "total": 0,
            "exit_code": -999,
            "verdict": "ERROR",
            "notes": str(e)
        }


def main():
    print("=" * 80)
    print("EXECUTING COMPREHENSIVE INDEPENDENT TEST AUDIT")
    print("=" * 80)

    results = []
    total_passed = 0
    total_failed = 0
    total_skipped = 0

    for target in TEST_TARGETS:
        print(f"Running: {target['suite']} ({target['path']})...")
        res = run_suite(target)
        results.append(res)
        total_passed += res["passed"]
        total_failed += res["failed"]
        total_skipped += res["skipped"]
        print(f"  -> {res['verdict']} (Passed: {res['passed']}, Failed: {res['failed']}, Skipped: {res['skipped']})")

    out_csv = os.path.join(AUDIT_DIR, "TEST_MATRIX.csv")
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)

    print("=" * 80)
    print(f"AUDIT SUMMARY: Total Passed: {total_passed}, Failed: {total_failed}, Skipped: {total_skipped}")
    print(f"Results written to: {out_csv}")
    print("=" * 80)


if __name__ == "__main__":
    main()
