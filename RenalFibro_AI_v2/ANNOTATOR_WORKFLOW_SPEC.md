# ANNOTATOR WORKFLOW SPECIFICATION
## RenalFibro-AI (v2) Blinded Multi-Observer Operations

**Document Version:** 1.0  
**Status:** Specified & Implemented  
**Date:** 2026-11-19  
**System Location:** `src/annotation/workflow.py`, `src/annotation/models.py`  

---

## 1. Overview and State Machine

The multi-rater annotation workflow coordinates blinded annotations from two independent pathologists through review, adjudication, and consensus:

```
                      [ Case Ingested & QC Verified ]
                                     │
                                     ▼
                       (State: AWAITING_RATERS)
                                     │
                  ┌──────────────────┴──────────────────┐
                  │                                     │
                  ▼                                     ▼
     [ Rater 1 Blinded Review ]            [ Rater 2 Blinded Review ]
     (PATH_PILOT_A: Version 1.0)           (PATH_PILOT_B: Version 1.0)
                  │                                     │
                  └──────────────────┬──────────────────┘
                                     │
                                     ▼
                       (State: RATERS_COMPLETE)
                                     │
                       [ Inter-Rater Reliability ]
                       (Dice, IoU, Area Diff, Kappa)
                                     │
                 ┌───────────────────┴───────────────────┐
                 │ Concordant                            │ Discordant
                 │ (Dice >= 0.70, |Diff| <= 5.0 pp)      │ (Dice < 0.70 or |Diff| > 5.0 pp)
                 ▼                                       ▼
        [ Consensus Direct ]                 (State: DISCORDANT_NEEDS_ADJUDICATION)
     (State: CONSENSUS_REACHED)                          │
                 │                                       ▼
                 │                          [ Expert Adjudication Panel ]
                 │                           (Senior Referee Review)
                 │                                       │
                 │                          (State: CONSENSUS_REACHED)
                 │                          [ AdjudicationRecord Logged ]
                 │                                       │
                 └───────────────────┬───────────────────┘
                                     │
                                     ▼
               [ Eligible for AI-vs-Expert Validation Run ]
```

---

## 2. Observer Lifecycle States

| State Identifier | Preconditions | Permitted Actions | Visible Artifacts |
| :--- | :--- | :--- | :--- |
| `AWAITING_RATERS` | Case metadata ingested and approved by QC | Raters may claim slide and begin annotation | Native scan only; no peer annotations; no AI masks |
| `AWAITING_RATER_2` | One rater has submitted package | Second rater may submit | Native scan only; no peer annotations; no AI masks |
| `RATERS_COMPLETE` | Both independent packages submitted | Pipeline runs inter-rater agreement analysis | Coordinator view only; raters remain blinded |
| `DISCORDANT_NEEDS_ADJUDICATION` | Inter-rater $\text{Dice} < 0.70$ or $|\Delta \text{Area}| > 5.0\ \text{pp}$ | Case assigned to senior referee | Referee sees both R1 and R2 annotations side-by-side |
| `CONSENSUS_REACHED` | Direct consensus or signed adjudication record | Case released for AI benchmarking | Final consensus mask locked with provenance tag |
| `REJECTED_QUALITY` | Expert determines biopsy is ungradable | Case archived with exclusion reason | Archived in manifest with reason code |

---

## 3. Data Structures & Schema Reference

### 3.1 `CaseAnnotationSession`
```python
session = CaseAnnotationSession(
    case_id="CASE_PILOT_001",
    slide_id="SLIDE_P001",
    study_id="RF-AI-PILOT-2026-01",
    blinding_mode=BlindingMode.DOUBLE_BLINDED,
)
session.submit_rater_package(rater_1_package, rater_id="PATH_PILOT_A", is_rater_1=True)
session.submit_rater_package(rater_2_package, rater_id="PATH_PILOT_B", is_rater_1=False)
```

### 3.2 `AdjudicationRecord`
```python
record = AdjudicationRecord(
    adjudication_id="ADJ_2026_001",
    case_id="CASE_PILOT_001",
    slide_id="SLIDE_P001",
    adjudicator_id="ADJ_PILOT_SENIOR",
    adjudicated_timestamp="2026-11-19T10:30:00Z",
    discrepant_classes=["fibrosis_positive"],
    rater_1_id="PATH_PILOT_A",
    rater_2_id="PATH_PILOT_B",
    resolution_method="accepted_rater_1",
    clinical_rationale="Rater 1 correctly excluded peritubular capillary baseline collagen.",
)
```

---

## 4. Verification Evidence

- `test_controlled_annotation_workflow_lifecycle_and_blinding` in `tests/unit/test_stage3e_pilot_workflow_and_reliability.py`.
- Verified strict peer blinding and AI masking under `BlindingMode.DOUBLE_BLINDED`.
- Verified sequential state progression from `AWAITING_RATERS` to `CONSENSUS_REACHED`.
