"""RenalFibro-AI V4 — Stage 2.2A: Generate Authoritative Audit CSV Deliverables.

Generates:
1. DATASET_INVENTORY.csv
2. DATASET_QUALIFICATION_MATRIX.csv
3. IMPLEMENTATION_READINESS_MATRIX.csv
"""

from __future__ import annotations

import csv
import hashlib
from pathlib import Path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def main():
    root = Path("D:/patent/RenalFibro_AI_v2/V4_Independent_Research")
    out_dir = root / "releases" / "V4_STAGE2_2A_DATA_READINESS"
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. DATASET_INVENTORY.csv
    # Comprehensive audit of every dataset in D:\patent
    inventory_data = [
        {
            "dataset_id": "DS01",
            "dataset_name": "RENFAST Fibrosis Benchmark (Active Split: 105/18/50)",
            "source_and_origin": "Mendeley Data DOI 10.17632/m2t49zf6xr.1, Version 1",
            "local_availability": "Local ZIP (D:/patent/m2t49zf6xr-1.zip) and extracted working copy",
            "file_types_and_counts": "300 unique pairs (250 train, 50 test; 550 raw before deduplication of ' 1' copies), 512x512 PNG images, TIF masks",
            "patient_and_slide_ids": "17 filename-family prefixes (e.g., 1004762 to 1004798); NOT verified patient/slide identifiers",
            "staining_method": "Trichrome reported (Mendeley: TRIC); exact Masson protocol unverified",
            "resolution_and_calibration": "Missing metric MPP (EXIF None; 4.1 um/px assumed by original authors)",
            "annotation_types_and_labels": "MANUAL_FIBROSIS (binary {0, 255}) and MANUAL_TISSUE masks",
            "annotation_provenance": "Dataset-provided manual annotations; annotator credentials & adjudication unrecorded",
            "mask_expert_status": "Documented as manual; independent expert verification missing",
            "train_val_test_suitability": "Suitable for baseline training/testing (internal historical benchmark only)",
            "duplication_and_leakage_risks": "250 exact duplicate pairs in raw ZIP; family-level overlap between train and test addressed by 105/18/50 split",
            "licence_and_permitted_use": "UNRESOLVED: Blank licence field on Mendeley record; 0 licence/README file inside ZIP",
            "commercial_patent_status": "BLOCKED for commercial, patent, or external redistribution",
            "missing_information": "Licence text, physical scale (MPP), clinical cohort metadata, disease staging, annotator identity",
        },
        {
            "dataset_id": "DS02",
            "dataset_name": "RENFAST Vessel Split",
            "source_and_origin": "Mendeley Data DOI 10.17632/m2t49zf6xr.1, Version 1",
            "local_availability": "Local ZIP (D:/patent/m2t49zf6xr-1.zip) and extracted working copy",
            "file_types_and_counts": "350 unique pairs (300 train, 50 test), 512x512 PNG images, TIF masks",
            "patient_and_slide_ids": "Filename prefixes; patient-level independence unverified",
            "staining_method": "PAS stain reported",
            "resolution_and_calibration": "Missing metric MPP",
            "annotation_types_and_labels": "MANUAL vessel binary masks (vessel lumen + wall)",
            "annotation_provenance": "Dataset-provided manual vessel tracings",
            "mask_expert_status": "Documented as manual; unverified adjudicator",
            "train_val_test_suitability": "Suitable for vessel segmentation exploratory research only (on PAS stain)",
            "duplication_and_leakage_risks": "Potential family leakage if not partitioned by prefix",
            "licence_and_permitted_use": "UNRESOLVED: Blank Mendeley licence",
            "commercial_patent_status": "BLOCKED for commercial/patent use",
            "missing_information": "Licence text, MPP, separation of vascular wall from lumen, Masson trichrome counterpart",
        },
        {
            "dataset_id": "DS03",
            "dataset_name": "KPMP Local Whole Slide Images (_TRI_ Trichrome)",
            "source_and_origin": "KPMP Kidney Tissue Atlas (Human kidney biopsies, protocol-driven)",
            "local_availability": "Local SVS files: 34 files across 29 unique participants (data/*/wsi/ and root)",
            "file_types_and_counts": "34 Aperio SVS whole-slide images (40x brightfield pyramids, ScanScope SS7032/SS12093/SS12092)",
            "patient_and_slide_ids": "Verified KPMP Participant IDs (e.g., 27-10157, 30-11141) and Slide IDs (e.g., S-2105-008148)",
            "staining_method": "Catalog 'TRI' stain; Masson's Trichrome protocol NOT explicitly confirmed",
            "resolution_and_calibration": "Verified native MPP: 0.2527 um/px (29 slides), 0.262761 um/px (4 slides), 0.262968 um/px (1 slide)",
            "annotation_types_and_labels": "NONE (0 aligned expert fibrosis or compartment masks)",
            "annotation_provenance": "No annotations provided with raw SVS files",
            "mask_expert_status": "UNAVAILABLE",
            "train_val_test_suitability": "Suitable for WSI pipeline testing, tiling, and inference testing; BLOCKED for supervised training",
            "duplication_and_leakage_risks": "Multiple slides exist for participant 27-10207, 29-10400, 30-11141, 30-11192, 30-11197",
            "licence_and_permitted_use": "UNRESOLVED: Open access catalog download; commercial/patent reuse terms unverified",
            "commercial_patent_status": "Requires explicit KPMP Data Use Agreement review for commercial/patent claims",
            "missing_information": "Staining protocol documentation, expert compartment annotations, clinical outcome/eGFR metadata",
        },
        {
            "dataset_id": "DS04",
            "dataset_name": "KPMP Local Whole Slide Images (_PAS_ Periodic Acid-Schiff) & Seg_Masks_Features",
            "source_and_origin": "KPMP Kidney Tissue Atlas",
            "local_availability": "16 SVS files (15 unique slides, 14 participants) + 11 OME-TIFF/XML automated segmentation packages",
            "file_types_and_counts": "16 SVS whole-slide images, 11 OME-TIFF multi-channel segmentation pyramids and OME-XML metadata",
            "patient_and_slide_ids": "Verified KPMP Participant IDs and Slide IDs",
            "staining_method": "PAS (Periodic Acid-Schiff)",
            "resolution_and_calibration": "Verified native MPP: 0.2527 to 0.2629 um/px at 40x",
            "annotation_types_and_labels": "Automated DL compartment predictions with pathologist QC: tubules, glomeruli, blood vessels, cortex",
            "annotation_provenance": "Generated by deep-learning network with subsequent pathologist QC review (segmentation_readme_quotes.csv)",
            "mask_expert_status": "Machine-generated with QC review; known v1/v2 conflict (e.g., IFTA on S-2006-005094); NOT human ground truth",
            "train_val_test_suitability": "Suitable for PAS compartment model exploratory architecture study; UNSUITABLE for Trichrome fibrosis training",
            "duplication_and_leakage_risks": "Non-overlapping slide IDs with _TRI_ cohort; cannot be directly overlaid on _TRI_ without non-rigid registration",
            "licence_and_permitted_use": "UNRESOLVED: KPMP Open access catalog download",
            "commercial_patent_status": "Requires explicit KPMP commercial clearance",
            "missing_information": "Inter-observer agreement scores for automated masks, cross-stain registration to Trichrome",
        },
        {
            "dataset_id": "DS05",
            "dataset_name": "KPMP Local Whole Slide Images (_HE_ & _TOL_)",
            "source_and_origin": "KPMP Kidney Tissue Atlas",
            "local_availability": "6 _HE_ SVS files (5 participants) and 2 _TOL_ SVS files (1 participant: 27-10207)",
            "file_types_and_counts": "8 Aperio SVS files (40x brightfield)",
            "patient_and_slide_ids": "Verified KPMP Participant and Slide IDs",
            "staining_method": "H&E (Hematoxylin & Eosin) and Toluidine Blue",
            "resolution_and_calibration": "Verified native MPP: 0.2527 um/px",
            "annotation_types_and_labels": "NONE",
            "annotation_provenance": "No annotations",
            "mask_expert_status": "UNAVAILABLE",
            "train_val_test_suitability": "UNSUITABLE for Trichrome fibrosis or compartment training (wrong stain, zero masks)",
            "duplication_and_leakage_risks": "Paired with participant 27-10207",
            "licence_and_permitted_use": "UNRESOLVED: KPMP Open catalog access",
            "commercial_patent_status": "UNRESOLVED",
            "missing_information": "Annotations, stain protocol documentation",
        },
        {
            "dataset_id": "DS06",
            "dataset_name": "KPMP Local Visium Spatial Hires Images & Expression Matrices",
            "source_and_origin": "KPMP 10x Genomics Visium Spatial Transcriptomics",
            "local_availability": "41 spatial libraries across 40 participants (data/*/visium/ and data_confirm/)",
            "file_types_and_counts": "41 tissue_hires_image.png files (~2000x2000 px), spot coordinates, filtered feature-barcode count matrices",
            "patient_and_slide_ids": "Verified KPMP Participant IDs and library IDs",
            "staining_method": "Unspecified spatial imaging stain (median tissue hue 14-177; 36/41 unusual on RGB screen; NOT Masson)",
            "resolution_and_calibration": "Derived 3.310 to 3.627 um/px from spot diameter scalefactors; uncalibrated optical PSF",
            "annotation_types_and_labels": "Computational FA_MASK_*.npz masks only (0 expert annotations; 9/41 sparse <1%)",
            "annotation_provenance": "Generated by frozen U-Net and color thresholding; no pathologist review",
            "mask_expert_status": "COMPUTATIONAL ESTIMATE ONLY",
            "train_val_test_suitability": "Suitable for spatial gene-spot alignment exploratory study; UNSUITABLE for histological segmentation ground truth",
            "duplication_and_leakage_risks": "All 40 participants previously used in Stage 1/1d/FA",
            "licence_and_permitted_use": "UNRESOLVED: 16 Stage 1d packages link to CC BY 4.0 DOIs; 8 packages lack DOIs",
            "commercial_patent_status": "UNRESOLVED",
            "missing_information": "High-resolution brightfield WSI pairing, expert fibrosis annotation, histological protocol",
        },
        {
            "dataset_id": "DS07",
            "dataset_name": "KPMP Phase B2 Blinded Annotation Tiles",
            "source_and_origin": "Derived from KPMP _TRI_ WSIs (stage2A_audit/PHASEB2_ANNOTATOR_PACKAGE/)",
            "local_availability": "20 opaque 512x512 PNG tiles across 14 participants",
            "file_types_and_counts": "20 PNG image tiles (512x512 px, derived from OpenSlide level 2)",
            "patient_and_slide_ids": "Blind-coded (tile_01 to tile_20); mappings preserved internally",
            "staining_method": "Derived from KPMP TRI WSIs (4.1 um/px target)",
            "resolution_and_calibration": "Derived 4.1 um/px",
            "annotation_types_and_labels": "0 returned annotations (package prepared for external review; 0 completed)",
            "annotation_provenance": "Awaiting external pathologist outlining",
            "mask_expert_status": "PENDING (0 masks returned)",
            "train_val_test_suitability": "BLOCKED pending expert annotations",
            "duplication_and_leakage_risks": "Tiles derived from KPMP WSIs present in DS03",
            "licence_and_permitted_use": "UNRESOLVED: External sharing terms unverified",
            "commercial_patent_status": "BLOCKED",
            "missing_information": "Returned expert annotations, inter-rater adjudication",
        },
        {
            "dataset_id": "DS08",
            "dataset_name": "KPMP Multimodal Microscopy & QC Files (AF_SHG / IF / Keyence / 16410 / 16420)",
            "source_and_origin": "KPMP Specialized Technologies & Single-Cell Archives",
            "local_availability": "Root TIFFs, working/Analyses_and_QC/, 16410/, 16420/",
            "file_types_and_counts": "3 large TIFFs (AF/SHG, 3D IF, Keyence), 26 QC/VTEA files, 12 archive/crdownload files",
            "patient_and_slide_ids": "27-10217, 29-10016, 29-10408, Sample95, 25-0277",
            "staining_method": "Autofluorescence/Second Harmonic Generation (AF/SHG), Multiplex Immunofluorescence (IF), Keyence",
            "resolution_and_calibration": "Unitless TIFF tags (unit=1 or None); missing metric calibration",
            "annotation_types_and_labels": "VTEA/SHG QC measurement spreadsheets; no brightfield compartment masks",
            "annotation_provenance": "Automated instrument QC tables",
            "mask_expert_status": "UNAVAILABLE",
            "train_val_test_suitability": "UNSUITABLE for brightfield anatomical segmentation",
            "duplication_and_leakage_risks": "Incomplete .crdownload files in 16420/",
            "licence_and_permitted_use": "UNKNOWN / UNRESOLVED",
            "commercial_patent_status": "BLOCKED",
            "missing_information": "Complete files, pixel calibration, brightfield registration",
        },
        {
            "dataset_id": "DS09",
            "dataset_name": "GEO GSE333529 Lupus Nephritis Visium Demo",
            "source_and_origin": "NCBI Gene Expression Omnibus (GEO GSE333529)",
            "local_availability": "D:/patent/stage2A_audit/external_datasets/GSE333529/",
            "file_types_and_counts": "4 Visium spatial samples, 1 full-resolution P1 TIFF image (3454 spots total)",
            "patient_and_slide_ids": "Lupus nephritis clinical trial specimens",
            "staining_method": "Visium brightfield histology (H&E-like)",
            "resolution_and_calibration": "Unit=3 (cm); local scalefactors",
            "annotation_types_and_labels": "0 fibrosis or compartment annotations",
            "annotation_provenance": "Raw GEO deposit",
            "mask_expert_status": "UNAVAILABLE",
            "train_val_test_suitability": "Technical transcriptomic pipeline demo only; UNSUITABLE for segmentation",
            "duplication_and_leakage_risks": "None (external cohort)",
            "licence_and_permitted_use": "Public domain GEO repository (commercial terms not audited)",
            "commercial_patent_status": "UNAUDITED",
            "missing_information": "Trichrome staining, compartment masks",
        },
        {
            "dataset_id": "DS10",
            "dataset_name": "User-Uploaded Scratch Biopsy Field (Reference Test Image)",
            "source_and_origin": "User uploaded interactive session image",
            "local_availability": "C:/Users/asus/.gemini/antigravity/brain/.../.user_uploaded/media_1795233174672_824b6430.jpg",
            "file_types_and_counts": "1 JPEG file (1024x682 px, 698,368 pixels, 684 KB)",
            "patient_and_slide_ids": "Unknown / Synthetic test sample",
            "staining_method": "Synthetic Masson's Trichrome-style staining",
            "resolution_and_calibration": "Missing metric MPP (uncalibrated camera coordinates)",
            "annotation_types_and_labels": "Stage 2.1.1 forensic baseline masks (tissue, void, artefact, boundary, AI, collagen, consensus)",
            "annotation_provenance": "Algorithmic forensic baseline outputs",
            "mask_expert_status": "ALGORITHMIC BASELINE (0 expert annotations)",
            "train_val_test_suitability": "Suitable for algorithm testing, reconciliation audit, and verification; UNSUITABLE for training",
            "duplication_and_leakage_risks": "Single test tile",
            "licence_and_permitted_use": "User-provided research asset; commercial reuse unverified",
            "commercial_patent_status": "RESEARCH USE ONLY",
            "missing_information": "Hardware pixel spacing, clinical provenance, pathologist reference annotations",
        },
    ]

    with open(out_dir / "DATASET_INVENTORY.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(inventory_data[0].keys()))
        writer.writeheader()
        writer.writerows(inventory_data)

    # 2. DATASET_QUALIFICATION_MATRIX.csv
    # Evaluates each dataset against the 5 anatomical tasks
    # Classifications:
    # A. Suitable for exploratory development
    # B. Suitable for training, pending specific conditions
    # C. Suitable only for testing/inference
    # D. Not suitable
    # E. Unresolved - insufficient evidence
    tasks = ["Glomerulus", "Tubules", "Vessels", "Candidate Interstitium", "Tissue Foreground / Artefacts"]
    
    qual_rows = [
        # DS01: RENFAST Fibrosis
        {"dataset_id": "DS01", "dataset_name": "RENFAST Fibrosis Benchmark", "task": "Glomerulus", "qualification_class": "D. Not suitable", "evidence": "Dataset contains ONLY fibrosis and whole-tissue masks; zero glomerular labels exist."},
        {"dataset_id": "DS01", "dataset_name": "RENFAST Fibrosis Benchmark", "task": "Tubules", "qualification_class": "D. Not suitable", "evidence": "Zero tubular structure or tubular basement membrane labels exist."},
        {"dataset_id": "DS01", "dataset_name": "RENFAST Fibrosis Benchmark", "task": "Vessels", "qualification_class": "D. Not suitable", "evidence": "Vessels are omitted from the fibrosis split (housed in separate vessel split DS02)."},
        {"dataset_id": "DS01", "dataset_name": "RENFAST Fibrosis Benchmark", "task": "Candidate Interstitium", "qualification_class": "C. Suitable only for testing/inference", "evidence": "Fibrosis masks represent interstitial collagen deposition, but cannot train candidate interstitium without compartment exclusions."},
        {"dataset_id": "DS01", "dataset_name": "RENFAST Fibrosis Benchmark", "task": "Tissue Foreground / Artefacts", "qualification_class": "A. Suitable for exploratory development", "evidence": "MANUAL_TISSUE masks provide binary tissue foreground labels across 300 unique tiles."},

        # DS02: RENFAST Vessel
        {"dataset_id": "DS02", "dataset_name": "RENFAST Vessel Split", "task": "Glomerulus", "qualification_class": "D. Not suitable", "evidence": "Zero glomerular labels."},
        {"dataset_id": "DS02", "dataset_name": "RENFAST Vessel Split", "task": "Tubules", "qualification_class": "D. Not suitable", "evidence": "Zero tubular labels."},
        {"dataset_id": "DS02", "dataset_name": "RENFAST Vessel Split", "task": "Vessels", "qualification_class": "B. Suitable for training, pending specific conditions", "evidence": "Contains 350 manual vessel masks (300 train/50 test) on PAS stain. Condition: Requires license clearance and domain adaptation to Trichrome."},
        {"dataset_id": "DS02", "dataset_name": "RENFAST Vessel Split", "task": "Candidate Interstitium", "qualification_class": "D. Not suitable", "evidence": "Vessel masks only; no interstitium labels."},
        {"dataset_id": "DS02", "dataset_name": "RENFAST Vessel Split", "task": "Tissue Foreground / Artefacts", "qualification_class": "C. Suitable only for testing/inference", "evidence": "PAS tissue background without explicit exclusion annotations."},

        # DS03: KPMP _TRI_ WSIs
        {"dataset_id": "DS03", "dataset_name": "KPMP Local _TRI_ WSIs", "task": "Glomerulus", "qualification_class": "C. Suitable only for testing/inference", "evidence": "34 high-resolution (0.25 um/px) 40x WSIs contain hundreds of visible glomeruli, but have ZERO ground-truth masks. Cannot train; can only test model inference."},
        {"dataset_id": "DS03", "dataset_name": "KPMP Local _TRI_ WSIs", "task": "Tubules", "qualification_class": "C. Suitable only for testing/inference", "evidence": "Massive tubular parenchyma present across 34 slides, but zero segmentations exist. Inference only."},
        {"dataset_id": "DS03", "dataset_name": "KPMP Local _TRI_ WSIs", "task": "Vessels", "qualification_class": "C. Suitable only for testing/inference", "evidence": "Interlobular and arcuate arteries present; zero masks. Inference only."},
        {"dataset_id": "DS03", "dataset_name": "KPMP Local _TRI_ WSIs", "task": "Candidate Interstitium", "qualification_class": "C. Suitable only for testing/inference", "evidence": "Can execute computational candidate interstitium formula (tissue minus exclusions); zero reference ground truth."},
        {"dataset_id": "DS03", "dataset_name": "KPMP Local _TRI_ WSIs", "task": "Tissue Foreground / Artefacts", "qualification_class": "A. Suitable for exploratory development", "evidence": "Excellent for validating automated tissue detection, glass background exclusion, and fold/soot detection across whole slides."},

        # DS04: KPMP _PAS_ WSIs & Seg_Masks_Features
        {"dataset_id": "DS04", "dataset_name": "KPMP _PAS_ WSIs & Seg Masks", "task": "Glomerulus", "qualification_class": "B. Suitable for training, pending specific conditions", "evidence": "11 OME-TIFF packages contain automated DL glomerular masks with pathologist QC on PAS stain. Condition: Requires stain-transfer/color-normalization to Trichrome, and resolving IFTA/QC discrepancies."},
        {"dataset_id": "DS04", "dataset_name": "KPMP _PAS_ WSIs & Seg Masks", "task": "Tubules", "qualification_class": "B. Suitable for training, pending specific conditions", "evidence": "11 OME-TIFF packages contain automated tubular segmentations with pathologist QC on PAS stain. Condition: Must address non-rigid registration and cross-stain domain shift."},
        {"dataset_id": "DS04", "dataset_name": "KPMP _PAS_ WSIs & Seg Masks", "task": "Vessels", "qualification_class": "B. Suitable for training, pending specific conditions", "evidence": "Blood vessel compartment annotations present in 11 OME-TIFFs on PAS stain. Condition: Cross-stain adaptation required."},
        {"dataset_id": "DS04", "dataset_name": "KPMP _PAS_ WSIs & Seg Masks", "task": "Candidate Interstitium", "qualification_class": "A. Suitable for exploratory development", "evidence": "Useful for architectural proof-of-concept of subtracting tubules+glomeruli+vessels from cortical parenchyma on PAS stain."},
        {"dataset_id": "DS04", "dataset_name": "KPMP _PAS_ WSIs & Seg Masks", "task": "Tissue Foreground / Artefacts", "qualification_class": "A. Suitable for exploratory development", "evidence": "PAS whole slides provide tissue boundaries and slide-level artefact masks."},

        # DS06: KPMP Visium Spatial
        {"dataset_id": "DS06", "dataset_name": "KPMP Visium Spatial Libraries", "task": "Glomerulus", "qualification_class": "D. Not suitable", "evidence": "Low optical resolution (3.5 um/px) blurs glomerular capillary loops; zero masks."},
        {"dataset_id": "DS06", "dataset_name": "KPMP Visium Spatial Libraries", "task": "Tubules", "qualification_class": "D. Not suitable", "evidence": "Spot size (55 um diameter) spans multiple tubule cross-sections; optical resolution too low for segmentation."},
        {"dataset_id": "DS06", "dataset_name": "KPMP Visium Spatial Libraries", "task": "Vessels", "qualification_class": "D. Not suitable", "evidence": "Small arterioles cannot be resolved at 3.5 um/px."},
        {"dataset_id": "DS06", "dataset_name": "KPMP Visium Spatial Libraries", "task": "Candidate Interstitium", "qualification_class": "D. Not suitable", "evidence": "Cannot segment anatomical compartments at 3.5 um/px."},
        {"dataset_id": "DS06", "dataset_name": "KPMP Visium Spatial Libraries", "task": "Tissue Foreground / Artefacts", "qualification_class": "C. Suitable only for testing/inference", "evidence": "Fiducial frame and tissue capture area detection only."},

        # DS10: Scratch Biopsy Sample
        {"dataset_id": "DS10", "dataset_name": "Scratch Biopsy Sample (media_1795233174672)", "task": "Glomerulus", "qualification_class": "C. Suitable only for testing/inference", "evidence": "High-resolution trichrome-style image with 2 visible glomeruli. Zero expert masks; inference testing only."},
        {"dataset_id": "DS10", "dataset_name": "Scratch Biopsy Sample (media_1795233174672)", "task": "Tubules", "qualification_class": "C. Suitable only for testing/inference", "evidence": "Abundant proximal and distal tubules present. Zero masks; inference testing only."},
        {"dataset_id": "DS10", "dataset_name": "Scratch Biopsy Sample (media_1795233174672)", "task": "Vessels", "qualification_class": "C. Suitable only for testing/inference", "evidence": "Peritubular capillaries and arteriolar profiles visible; zero masks. Inference only."},
        {"dataset_id": "DS10", "dataset_name": "Scratch Biopsy Sample (media_1795233174672)", "task": "Candidate Interstitium", "qualification_class": "A. Suitable for exploratory development", "evidence": "Primary benchmark tile for testing Stage 2.1 / 2.1.1 / 2.1.2 tissue and whole-field partition reconciliation."},
        {"dataset_id": "DS10", "dataset_name": "Scratch Biopsy Sample (media_1795233174672)", "task": "Tissue Foreground / Artefacts", "qualification_class": "A. Suitable for exploratory development", "evidence": "Authoritative test tile for 4-way whole-field partition closure (623,432 tissue, 71,774 void, 28 artefact, 3,134 boundary)."},
    ]

    with open(out_dir / "DATASET_QUALIFICATION_MATRIX.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["dataset_id", "dataset_name", "task", "qualification_class", "evidence"])
        writer.writeheader()
        writer.writerows(qual_rows)

    # 3. IMPLEMENTATION_READINESS_MATRIX.csv
    readiness_data = [
        {
            "module_name": "Glomerulus Segmentation",
            "dataset_available": "PARTIALLY (Visible in 34 KPMP TRI WSIs & 16 PAS WSIs; 11 PAS OME-TIFFs exist)",
            "labels_available": "NO TRICHROME LABELS (11 PAS OME-TIFF automated DL masks exist; 0 Trichrome masks)",
            "permission_status": "BLOCKED for commercial/patent (KPMP Data Use Agreement review required)",
            "architecture_ready": "YES (Base module interface in src/anatomy/glomerulus.py; CompartmentUNet in compartments.py)",
            "implementability_status": "BLOCKED BY DATA & LABELS",
            "required_prerequisites": "Expert annotation of glomeruli on Trichrome WSIs or cross-stain domain adaptation from PAS OME-TIFFs + KPMP license resolution",
        },
        {
            "module_name": "Tubular Structure Segmentation",
            "dataset_available": "PARTIALLY (Abundant in KPMP TRI & PAS WSIs; 11 PAS OME-TIFFs exist)",
            "labels_available": "NO TRICHROME LABELS (11 PAS OME-TIFF automated masks exist; 0 Trichrome masks)",
            "permission_status": "BLOCKED for commercial/patent",
            "architecture_ready": "YES (Base module interface in src/anatomy/tubule.py; CompartmentUNet architecture available)",
            "implementability_status": "BLOCKED BY DATA & LABELS",
            "required_prerequisites": "Expert annotation of proximal/distal tubules on Trichrome or cross-stain adaptation from PAS",
        },
        {
            "module_name": "Blood Vessel Segmentation",
            "dataset_available": "YES (RENFAST DS02 has 350 vessel tiles on PAS; 11 KPMP PAS OME-TIFFs)",
            "labels_available": "YES FOR PAS (350 manual vessel masks in RENFAST; 0 Trichrome vessel masks)",
            "permission_status": "BLOCKED for commercial/patent (RENFAST blank Mendeley license)",
            "architecture_ready": "YES (Base module interface in src/anatomy/vessel.py; CompartmentUNet architecture ready)",
            "implementability_status": "RESEARCH PROTOTYPE ONLY (PAS)",
            "required_prerequisites": "Can build research prototype on RENFAST PAS vessel split; blocked for production/Trichrome until license cleared and Trichrome labels acquired",
        },
        {
            "module_name": "Candidate Interstitium Estimation",
            "dataset_available": "YES (Operational on any calibrated or uncalibrated biopsy field with tissue mask)",
            "labels_available": "NOT APPLICABLE (Mathematical deduction formula: Tissue minus all segmented compartments and boundaries)",
            "permission_status": "READY (Pure algorithmic/mathematical code; internal architecture)",
            "architecture_ready": "YES (Fully specified in src/anatomy/interstitium.py and contracts.py)",
            "implementability_status": "READY FOR IMPLEMENTATION (ALGORITHMIC)",
            "required_prerequisites": "Downstream utility depends on upstream availability of Glomerulus, Tubule, and Vessel segmentation outputs",
        },
        {
            "module_name": "Multi-Scale WSI Integration",
            "dataset_available": "YES (34 KPMP TRI WSIs + 16 PAS WSIs with verified OpenSlide headers)",
            "labels_available": "NOT APPLICABLE (Framework for tiling, pyramid downsampling, coordinate mapping, and stitching)",
            "permission_status": "READY FOR RESEARCH (Internal OpenSlide pipeline; LGPL copyleft caution if distributing)",
            "architecture_ready": "YES (Tiling utilities in src/preprocessing/tiling.py; coordinate contracts in src/annotation/coordinates.py)",
            "implementability_status": "READY FOR DATA PREPARATION / ARCHITECTURE",
            "required_prerequisites": "Implement sliding-window tile extraction with Gaussian edge blending and pyramid level tracking; no model training needed",
        },
    ]

    with open(out_dir / "IMPLEMENTATION_READINESS_MATRIX.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(readiness_data[0].keys()))
        writer.writeheader()
        writer.writerows(readiness_data)

    print("Stage 2.2A CSV deliverables generated successfully.")


if __name__ == "__main__":
    main()
