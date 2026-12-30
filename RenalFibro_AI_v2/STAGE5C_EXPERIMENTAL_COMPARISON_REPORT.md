# Stage 5C — Experimental Comparison Status

**No new model experiment or ablation was run.** The Stage 5C execution order stops before experimentation because dataset permissions are unresolved and no rights-cleared reference cohort is currently eligible.

## Existing historical comparisons (not Stage 5C results)

The existing Phase C report records a three-member U-Net ensemble (frozen baseline plus two independently trained U-Nets) on the same historical 50-pair RENFAST test set:

| Model | Family-macro Dice | Family-macro IoU | Family-macro precision | Family-macro recall |
|---|---:|---:|---:|---:|
| Frozen U-Net | 0.9119 | 0.8426 | 0.9460 | 0.8911 |
| Three-member ensemble | 0.9098 | 0.8401 | 0.9418 | 0.8935 |

The reported ensemble-minus-baseline family-macro Dice difference is `-0.0021` (95% CI `-0.0062 to 0.0015`); it does not demonstrate improvement. These are historical comparisons with unresolved dataset rights and unverified patient identity, not independent validation or evidence that ensembling improves measurement reliability.

The historical Phase C robustness report records a Dice decrease under extreme brightness perturbation: paired mean change `-0.0440` (95% CI `-0.0568 to -0.0319`), failing its prespecified robustness rule. It also reports two individual perturbation directions that fail that rule. These results identify a possible sensitivity, not a validated clinical quality threshold.

## Experiments not performed in Stage 5C

- New training, fine-tuning, loss/architecture comparisons, stain-normalization comparisons.
- New frozen-baseline test inference or alternative model comparisons.
- Reliability/measurement ablation (A–E), calibration, or threshold selection.
- New runtime or memory profiling.

## Decision

Do not begin improvements until rights and reference-data gates pass and the frozen baseline is established on the locked eligible cohort. Keep all future runs in separate checkpoint directories and log seed, code/config, data-manifest hash, split hash, checkpoint hash, and validation-only selection procedure. Historical results must remain distinctly labeled and must not be presented as Stage 5C experiments.
