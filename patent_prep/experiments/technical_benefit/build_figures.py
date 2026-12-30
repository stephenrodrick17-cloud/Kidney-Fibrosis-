"""Publication-quality figures for the RenalFibro-AI technical-benefit study.

Reads the machine-readable CSVs produced by ``run_technical_benefit_study.py`` and
writes PNG + PDF figures into ``<out>/figures``.  No numbers are invented here: every
plotted value is read verbatim from the CSVs.

Usage:
    C:\\Users\\asus\\python.exe build_figures.py --out .
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

plt.rcParams.update({
    "figure.dpi": 160,
    "savefig.dpi": 300,
    "font.size": 9,
    "axes.titlesize": 10,
    "axes.labelsize": 9,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "grid.linewidth": 0.6,
    "legend.frameon": False,
    "mathtext.default": "regular",
})

C_A = "#4C72B0"   # A frozen U-Net
C_B = "#8C8C8C"   # B classical
C_C = "#DD8452"   # C ungated
C_D = "#55A868"   # D full
C_E = "#C44E52"   # E ablation
C_RND = "#999999"


def read_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def fnum(v):
    try:
        if v is None or v == "":
            return np.nan
        return float(v)
    except (TypeError, ValueError):
        return np.nan


def save(fig, outdir: Path, name: str):
    outdir.mkdir(parents=True, exist_ok=True)
    fig.savefig(outdir / f"{name}.png", bbox_inches="tight")
    fig.savefig(outdir / f"{name}.pdf", bbox_inches="tight")
    plt.close(fig)
    print(f"[fig] {name}.png/.pdf")


# --------------------------------------------------------------------------- #
# Fig 1 — configuration comparison (Dice, MAE, coverage)
# --------------------------------------------------------------------------- #
def fig_config(outdir, cfg):
    by = {r["config"]: r for r in cfg}
    groups = [
        ("A\nfrozen U-Net", "A_frozen_unet__clean", C_A),
        ("C\nU-Net+classical\n(ungated)", "C_ungated__clean", C_C),
        ("D\nfull system\n(reliability-gated)", "D_full__clean", C_D),
    ]
    labels = [g[0] for g in groups]
    dice = [fnum(by.get(g[1], {}).get("dice_mean")) for g in groups]
    dice_lo = [fnum(by.get(g[1], {}).get("dice_ci_lo")) for g in groups]
    dice_hi = [fnum(by.get(g[1], {}).get("dice_ci_hi")) for g in groups]
    mae = [fnum(by.get(g[1], {}).get("fib_pct_mae_pp")) for g in groups]
    mae_lo = [fnum(by.get(g[1], {}).get("fib_pct_mae_ci_lo")) for g in groups]
    mae_hi = [fnum(by.get(g[1], {}).get("fib_pct_mae_ci_hi")) for g in groups]
    cov = [fnum(by.get(g[1], {}).get("coverage_pct")) for g in groups]
    colors = [g[2] for g in groups]

    fig, axes = plt.subplots(1, 3, figsize=(11.5, 3.6))
    x = np.arange(len(labels))

    ax = axes[0]
    ax.bar(x, dice, color=colors, width=0.6)
    ax.errorbar(x, dice, yerr=[np.array(dice) - np.array(dice_lo), np.array(dice_hi) - np.array(dice)],
                fmt="none", ecolor="k", capsize=4, lw=1)
    ax.set_ylabel("Dice vs manual fibrosis mask")
    ax.set_title("(a) Segmentation accuracy (clean cohort)")
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=7.5)
    ax.set_ylim(0, 1.0)

    ax = axes[1]
    ax.bar(x, mae, color=colors, width=0.6)
    ax.errorbar(x, mae, yerr=[np.maximum(0, np.array(mae) - np.array(mae_lo)), np.array(mae_hi) - np.array(mae)],
                fmt="none", ecolor="k", capsize=4, lw=1)
    ax.set_ylabel("Fibrosis % absolute error (pp)")
    ax.set_title("(b) Measurement error vs GT")
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=7.5)

    ax = axes[2]
    ax.bar(x, cov, color=colors, width=0.6)
    ax.set_ylabel("Released measurements (%)")
    ax.set_title("(c) Coverage / acceptance rate")
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=7.5)
    ax.set_ylim(0, 105)
    fig.suptitle("Configuration comparison (A / C / D), family-clustered 95% CI", y=1.04, fontsize=11)
    save(fig, outdir, "fig01_config_comparison")


# --------------------------------------------------------------------------- #
# Fig 2 — error vs coverage
# --------------------------------------------------------------------------- #
def fig_error_coverage(outdir, evc):
    if not evc:
        return
    signals = sorted({r["signal"] for r in evc})
    real = [s for s in signals if s != "random"]
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.2))

    ax = axes[0]
    rnd = [r for r in evc if r["signal"] == "random"]
    xr = np.array([fnum(r["coverage"]) for r in rnd])
    yr = np.array([fnum(r["released_mae_pp"]) for r in rnd])
    lo = np.array([fnum(r["band_lo_pp"]) for r in rnd])
    hi = np.array([fnum(r["band_hi_pp"]) for r in rnd])
    order = np.argsort(xr)
    ax.fill_between(xr[order], lo[order], hi[order], color=C_RND, alpha=0.25,
                    label="random selection (2.5-97.5% band)")
    cmap = plt.get_cmap("tab10")
    for i, s in enumerate(real):
        rs = sorted([r for r in evc if r["signal"] == s], key=lambda r: fnum(r["coverage"]))
        xs = np.array([fnum(r["coverage"]) for r in rs])
        ys = np.array([fnum(r["released_mae_pp"]) for r in rs])
        ax.plot(xs, ys, marker="o", ms=3, lw=1.4, color=cmap(i % 10), label=s)
    ax.set_yscale("log")
    ax.set_xlabel("Coverage (fraction of measurements released)")
    ax.set_ylabel("Released-subset MAE (pp, log scale)")
    ax.set_title("(a) Error vs coverage by reliability signal")
    ax.legend(fontsize=6.5, ncol=2, loc="upper right")

    ax = axes[1]
    # improvement over random at matched coverage
    rnd_map = {round(fnum(r["coverage"]), 3): fnum(r["released_mae_pp"]) for r in rnd}
    for i, s in enumerate(real):
        rs = sorted([r for r in evc if r["signal"] == s], key=lambda r: fnum(r["coverage"]))
        xs, ys = [], []
        for r in rs:
            c = round(fnum(r["coverage"]), 3)
            if c in rnd_map and rnd_map[c] > 0:
                xs.append(c)
                ys.append(100.0 * (1.0 - fnum(r["released_mae_pp"]) / rnd_map[c]))
        ax.plot(xs, ys, marker="o", ms=3, lw=1.4, color=cmap(i % 10), label=s)
    ax.axhline(0, color="k", lw=0.8, ls="--")
    ax.set_xlabel("Coverage")
    ax.set_ylabel("Error reduction vs random (%)")
    ax.set_title("(b) Improvement over random gating")
    fig.suptitle("Error-versus-coverage: reliability gating concentrates error out of released measurements",
                 y=1.03, fontsize=11)
    save(fig, outdir, "fig02_error_vs_coverage")


# --------------------------------------------------------------------------- #
# Fig 3 — ablation study
# --------------------------------------------------------------------------- #
def fig_ablation(outdir, abl):
    if not abl:
        return
    rows = [r for r in abl if r["cohort"] == "photometric"]
    order = [r["ablation"] for r in rows]
    full = next((r for r in rows if r["ablation"] == "FULL_GATING_reference"), None)
    labels = [("FULL" if a == "FULL_GATING_reference" else f"-{a}") for a in order]
    cov = [fnum(r["coverage_pct"]) for r in rows]
    far = [fnum(r["far_pct"]) for r in rows]
    frr = [fnum(r["frr_pct"]) for r in rows]
    mae = [fnum(r["released_mae_pp"]) for r in rows]
    colors = [C_D if a == "FULL_GATING_reference" else C_E for a in order]

    fig, axes = plt.subplots(1, 4, figsize=(13.5, 3.6))
    for ax, vals, title, ylab in (
        (axes[0], cov, "(a) Coverage", "Released (%)"),
        (axes[1], far, "(b) False acceptance rate", "FAR on unreliable (%)"),
        (axes[2], frr, "(c) False rejection rate", "FRR on reliable (%)"),
        (axes[3], mae, "(d) Released-subset MAE", "MAE (pp)"),
    ):
        ax.bar(range(len(labels)), vals, color=colors, width=0.65)
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=7.5)
        ax.set_title(title, fontsize=9.5)
        ax.set_ylabel(ylab, fontsize=8.5)
    fig.suptitle("E — QC-component ablation (photometric cohort; -x = gate x neutralised)", y=1.05, fontsize=11)
    save(fig, outdir, "fig03_ablation_study")


# --------------------------------------------------------------------------- #
# Fig 4 — robustness across perturbation families
# --------------------------------------------------------------------------- #
def fig_perturbation(outdir, perp, cfg):
    if not perp:
        return
    by = {r["config"]: r for r in cfg}
    pfs = [r["perturbation_family"] for r in perp]
    dice_d = [fnum(r["dice_mean"]) for r in perp]
    mae_d = [fnum(r["fib_pct_mae_pp"]) for r in perp]
    cov_d = [fnum(r["coverage_pct"]) for r in perp]
    far_d = [fnum(r["far_pct"]) for r in perp]

    fig, axes = plt.subplots(2, 2, figsize=(11.5, 6.6))
    x = np.arange(len(pfs))
    for ax, vals, title, ylab, col in (
        (axes[0, 0], dice_d, "(a) Segmentation Dice (full system)", "Dice", C_D),
        (axes[0, 1], mae_d, "(b) Released-subset MAE (full system)", "MAE (pp)", C_D),
        (axes[1, 0], cov_d, "(c) Coverage (full system)", "Released (%)", C_D),
        (axes[1, 1], far_d, "(d) False acceptance rate", "FAR (%)", C_E),
    ):
        ax.bar(x, vals, color=col, width=0.6)
        ax.set_xticks(x); ax.set_xticklabels(pfs, rotation=45, ha="right", fontsize=8)
        ax.set_title(title, fontsize=9.5); ax.set_ylabel(ylab, fontsize=8.5)
    fig.suptitle("Robustness across controlled photometric perturbations (per family)", y=1.0, fontsize=11)
    fig.tight_layout()
    save(fig, outdir, "fig04_perturbation_robustness")


# --------------------------------------------------------------------------- #
# Fig 5 — reliability & acceptance analysis
# --------------------------------------------------------------------------- #
def fig_acceptance(outdir, acc):
    if not acc:
        return
    cohorts = [
        ("clean", "D_full__all_records"),
        ("mislabel\nH&E", "D_full__mislabel_stain_he"),
        ("no\ncalibration", "D_full__no_calibration"),
        ("photometric\n(all)", "D_full__photometric"),
    ]
    by = {r["group"]: r for r in acc}
    labs, tp, fp, tn, fn, cov = [], [], [], [], [], []
    for lab, key in cohorts:
        r = by.get(key)
        if not r:
            continue
        labs.append(lab)
        tp.append(fnum(r["tp_release"])); fp.append(fnum(r["fp_release"]))
        tn.append(fnum(r["tn_suppress"])); fn.append(fnum(r["fn_suppress"]))
        cov.append(fnum(r["coverage"]) * 100)

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.2))
    ax = axes[0]
    x = np.arange(len(labs))
    tp = np.array(tp); fp = np.array(fp); tn = np.array(tn); fn = np.array(fn)
    ax.bar(x, tp, color=C_D, label="release / reliable (TP)")
    ax.bar(x, fp, bottom=tp, color=C_E, label="release / unreliable (FP = false accept)")
    ax.bar(x, tn, color="#8172B3", label="suppress / unreliable (TN)")
    ax.bar(x, fn, bottom=tn, color="#CCB974", label="suppress / reliable (FN = false reject)")
    ax.set_xticks(x); ax.set_xticklabels(labs, fontsize=8)
    ax.set_ylabel("Measurement count")
    ax.set_title("(a) Acceptance confusion by cohort")
    ax.legend(fontsize=7, loc="upper right")

    ax = axes[1]
    ax.bar(x, cov, color=C_D, width=0.6)
    ax.set_xticks(x); ax.set_xticklabels(labs, fontsize=8)
    ax.set_ylim(0, 105)
    ax.set_ylabel("Coverage (%)")
    ax.set_title("(b) Released-measurement coverage")
    for xi, v in zip(x, cov):
        ax.text(xi, v + 1.5, f"{v:.0f}%", ha="center", fontsize=8)
    fig.suptitle("Reliability-controlled acceptance: release vs suppression by input condition", y=1.03, fontsize=11)
    save(fig, outdir, "fig05_reliability_acceptance")


# --------------------------------------------------------------------------- #
# Fig 6 — AI vs classical + released/suppressed error distribution
# --------------------------------------------------------------------------- #
def fig_ai_classical(outdir, per_sample):
    if not per_sample:
        return
    clean = [r for r in per_sample if r["manipulation"] == "photometric" and r["variant"] == "clean"]
    photo = [r for r in per_sample if r["manipulation"] == "photometric"]
    ai = np.array([fnum(r["ai_fibrosis_pct_tissue"]) for r in clean])
    gt = np.array([fnum(r["gt_fibrosis_pct_tissue"]) for r in clean])
    col = np.array([fnum(r["collagen_pct_tissue"]) for r in clean])
    adice = np.array([fnum(r["agreement_dice"]) for r in clean])
    m = np.isfinite(ai) & np.isfinite(gt)
    mc = np.isfinite(col) & np.isfinite(gt)

    fig, axes = plt.subplots(1, 3, figsize=(13.0, 4.0))
    ax = axes[0]
    lim = [0, max(60, np.nanmax(gt[m]) * 1.1)] if m.any() else [0, 60]
    ax.plot(lim, lim, "k--", lw=0.8)
    ax.scatter(gt[m], ai[m], s=22, color=C_D, label="U-Net fibrosis%")
    ax.scatter(gt[mc], col[mc], s=22, color=C_B, marker="^", label="classical collagen%")
    ax.set_xlabel("Reference fibrosis area (%)")
    ax.set_ylabel("Method measurement (%)")
    ax.set_title("(a) AI vs classical vs GT")
    ax.legend(fontsize=7.5)

    ax = axes[1]
    ax.hist(adice[np.isfinite(adice)], bins=12, color=C_A, alpha=0.85)
    ax.axvline(0.5, color=C_E, ls="--", lw=1, label="cross-method flag")
    ax.set_xlabel("Dice(U-Net mask, classical collagen mask)")
    ax.set_ylabel("Count")
    ax.set_title("(b) AI-vs-classical mask agreement")
    ax.legend(fontsize=7.5)

    ax = axes[2]
    rel = np.array([int(fnum(r["released_fib"])) for r in photo], dtype=bool)
    err = np.array([fnum(r["fib_abs_err_pp"]) for r in photo])
    e_rel = err[rel & np.isfinite(err)]
    e_sup = err[~rel & np.isfinite(err)]
    data = [x for x in (e_rel, e_sup) if x.size]
    labs2 = [l for l, x in zip(["released", "suppressed"], (e_rel, e_sup)) if x.size]
    if data:
        bp = ax.boxplot(data, tick_labels=labs2, showfliers=True, patch_artist=True, widths=0.5)
        for patch, c in zip(bp["boxes"], [C_D, C_E]):
            patch.set_facecolor(c); patch.set_alpha(0.7)
    ax.set_ylabel("Absolute fibrosis % error (pp)")
    ax.set_title("(c) Error: released vs suppressed")
    fig.suptitle("Cross-method behaviour and selective-release error (photometric cohort)", y=1.03, fontsize=11)
    save(fig, outdir, "fig06_ai_vs_classical")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=".")
    args = ap.parse_args()
    out = Path(args.out)
    figdir = out / "figures"

    cfg = read_csv(out / "config_comparison.csv")
    abl = read_csv(out / "ablation_study.csv")
    evc = read_csv(out / "error_vs_coverage.csv")
    perp = read_csv(out / "per_perturbation.csv")
    acc = read_csv(out / "reliability_acceptance.csv")
    per_sample = read_csv(out / "per_sample.csv")

    if not cfg:
        print("[warn] config_comparison.csv not found; run the study first.")
        return
    fig_config(figdir, cfg)
    fig_error_coverage(figdir, evc)
    fig_ablation(figdir, abl)
    fig_perturbation(figdir, perp, cfg)
    fig_acceptance(figdir, acc)
    fig_ai_classical(figdir, per_sample)
    print(f"[done] figures written to {figdir}")


if __name__ == "__main__":
    main()
