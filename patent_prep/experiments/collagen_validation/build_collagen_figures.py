"""Publication-quality figures for the RenalFibro-AI collagen-measurement validation.

Reads the machine-readable CSVs produced by ``run_collagen_validation.py`` and writes
PNG + PDF figures into ``<out>/figures``.  Every plotted number is read verbatim from the
CSVs; nothing is invented.  The two estimation pathways (AI fibrosis vs classical
collagen-associated staining) are never overlaid as if they were the same quantity.

Usage:
    C:\\Users\\asus\\python.exe build_collagen_figures.py --out .
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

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

C_AI = "#4C72B0"     # AI fibrosis (P1)
C_COL = "#55A868"    # classical collagen (P2)
C_GT = "#8C8C8C"     # reference (fibrosis)
C_BAD = "#C44E52"    # ablation / degraded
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


def _clean(per_sample):
    return [r for r in per_sample if r["manipulation"] == "photometric" and r["variant"] == "clean"]


# --------------------------------------------------------------------------- #
# Fig 1 — two strictly separated pathways vs the fibrosis reference
# --------------------------------------------------------------------------- #
def fig_pathways(outdir, pc, per_sample):
    by = {r["cohort"]: r for r in pc}
    rows = [("clean", "CLEAN_all_50"), ("stain\nvariation", "STAIN_VARIATION"),
            ("image\nquality", "IMAGE_QUALITY"), ("all\nphotometric", "ALL_PHOTOMETRIC")]
    labs, ai, col, gt = [], [], [], []
    ai_lo, ai_hi, col_lo, col_hi = [], [], [], []
    for lab, key in rows:
        r = by.get(key)
        if not r:
            continue
        labs.append(lab)
        ai.append(fnum(r["ai_fibrosis_pct_mean"])); gt.append(fnum(r["gt_fibrosis_pct_mean"]))
        col.append(fnum(r["col_collagen_pct_mean"]))
        ai_lo.append(fnum(r["ai_pct_ci_lo"])); ai_hi.append(fnum(r["ai_pct_ci_hi"]))
        col_lo.append(fnum(r["col_pct_ci_lo"])); col_hi.append(fnum(r["col_pct_ci_hi"]))

    clean = _clean(per_sample)
    gg = np.array([fnum(r["gt_fibrosis_pct_tissue"]) for r in clean])
    aa = np.array([fnum(r["ai_fibrosis_pct_tissue"]) for r in clean])
    cc = np.array([fnum(r["col_collagen_pct_tissue"]) for r in clean])

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.2))
    ax = axes[0]
    x = np.arange(len(labs))
    w = 0.27
    ax.bar(x - w, gt, w, color=C_GT, label="fibrosis reference (P0)")
    ax.bar(x, ai, w, color=C_AI, label="AI fibrosis (P1, U-Net)")
    ax.bar(x + w, col, w, color=C_COL, label="classical collagen-assoc. (P2)")
    ax.errorbar(x - w, gt, yerr=np.zeros_like(gt), fmt="none")
    ax.errorbar(x, ai, yerr=[np.maximum(0, np.array(ai) - np.array(ai_lo)),
                             np.maximum(0, np.array(ai_hi) - np.array(ai))],
                fmt="none", ecolor="k", capsize=3, lw=1)
    ax.errorbar(x + w, col, yerr=[np.maximum(0, np.array(col) - np.array(col_lo)),
                                  np.maximum(0, np.array(col_hi) - np.array(col))],
                fmt="none", ecolor="k", capsize=3, lw=1)
    ax.set_xticks(x); ax.set_xticklabels(labs, fontsize=8)
    ax.set_ylabel("Area fraction of eligible tissue (%)")
    ax.set_title("(a) Mean area fraction by cohort (cluster 95% CI)")
    ax.legend(fontsize=7.5)

    ax = axes[1]
    lim = [0, max(60.0, float(np.nanmax(gg)) * 1.15, float(np.nanmax(aa)) * 1.15,
                  float(np.nanmax(cc)) * 1.15)] if gg.size else [0, 60]
    ax.plot(lim, lim, "k--", lw=0.8)
    ax.scatter(gg, aa, s=24, color=C_AI, label="AI fibrosis % (P1)")
    ax.scatter(gg, cc, s=24, color=C_COL, marker="^", label="classical collagen % (P2)")
    ax.set_xlim(lim); ax.set_ylim(lim)
    ax.set_xlabel("Fibrosis reference area (%)")
    ax.set_ylabel("Method area (%)")
    ax.set_title("(b) Both pathways vs fibrosis reference (clean)")
    ax.legend(fontsize=7.5)
    fig.suptitle("Two separated estimation pathways vs the fibrosis reference (NOT collagen accuracy)",
                 y=1.03, fontsize=11)
    save(fig, outdir, "fig01_pathways_vs_reference")


# --------------------------------------------------------------------------- #
# Fig 2 — spatial overlap & disagreement between the two different quantities
# --------------------------------------------------------------------------- #
def fig_agreement(outdir, per_sample):
    clean = _clean(per_sample)
    if not clean:
        return
    col = np.array([fnum(r["col_collagen_pct_tissue"]) for r in clean])
    fib = np.array([fnum(r["ai_fibrosis_pct_tissue"]) for r in clean])
    dis = np.array([fnum(r["disagreement_pp"]) for r in clean])
    dice = np.array([fnum(r["agreement_dice"]) for r in clean])
    iou = np.array([fnum(r["agreement_iou"]) for r in clean])
    m = np.isfinite(col) & np.isfinite(fib)

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.0))
    ax = axes[0]
    mean = 0.5 * (col[m] + fib[m]); diff = col[m] - fib[m]
    ax.axhline(np.nanmean(diff), color=C_BAD, lw=1, ls="--", label=f"mean bias {np.nanmean(diff):.1f} pp")
    ax.scatter(mean, diff, s=22, color=C_COL, alpha=0.8)
    loa = 1.96 * np.nanstd(diff, ddof=1)
    ax.axhline(np.nanmean(diff) + loa, color=C_RND, lw=0.9, ls=":")
    ax.axhline(np.nanmean(diff) - loa, color=C_RND, lw=0.9, ls=":",
               label="95% limits of agreement")
    ax.axhline(0, color="k", lw=0.7)
    ax.set_xlabel("Mean of P1 and P2 area (%)")
    ax.set_ylabel("P2 collagen − P1 fibrosis (pp)")
    ax.set_title("(a) Bland-Altman: two different quantities")
    ax.legend(fontsize=7)

    ax = axes[1]
    ax.hist(dis[np.isfinite(dis)], bins=14, color=C_AI, alpha=0.85)
    ax.axvline(15.0, color=C_BAD, ls="--", lw=1, label="rejection flag (15 pp)")
    ax.set_xlabel("Inter-pathway disagreement (pp)")
    ax.set_ylabel("Images")
    ax.set_title("(b) Disagreement distribution (clean)")
    ax.legend(fontsize=7.5)

    ax = axes[2]
    ax.scatter(dice, iou, s=22, color=C_AI, label="clean")
    ax.set_xlabel("Dice(P1, P2 masks)")
    ax.set_ylabel("IoU(P1, P2 masks)")
    ax.set_title("(c) Mask overlap between pathways")
    ax.legend(fontsize=7.5)
    fig.suptitle("Spatial overlap & disagreement between AI fibrosis and classical collagen estimates (clean)",
                 y=1.03, fontsize=11)
    save(fig, outdir, "fig02_agreement_disagreement")


# --------------------------------------------------------------------------- #
# Fig 3 — collagen-pathway component ablations
# --------------------------------------------------------------------------- #
def fig_ablation(outdir, ablst):
    if not ablst:
        return
    order = [r["ablation"] for r in ablst]
    d = np.array([fnum(r["delta_col_frac_mean_pp"]) for r in ablst])
    dlo = np.array([fnum(r["d_col_ci_lo_pp"]) for r in ablst])
    dhi = np.array([fnum(r["d_col_ci_hi_pp"]) for r in ablst])
    dice = np.array([fnum(r["dice_vs_full_mean"]) for r in ablst])
    holm = [r.get("p_holm", "") for r in ablst]
    labels = ["FULL" if a == "full" else "-" + a for a in order]
    colors = [C_COL if a == "full" else C_BAD for a in order]

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.2))
    ax = axes[0]
    x = np.arange(len(order))
    ax.bar(x, d, color=colors, width=0.6)
    err = np.vstack([np.nan_to_num(d - dlo, nan=0.0), np.nan_to_num(dhi - d, nan=0.0)])
    ax.errorbar(x, d, yerr=err, fmt="none", ecolor="k", capsize=3, lw=1)
    ax.axhline(0, color="k", lw=0.8)
    ax.set_xticks(x); ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=8)
    ax.set_ylabel("Δ collagen-associated area vs full (pp)")
    ax.set_title("(a) Effect of removing one component")

    ax = axes[1]
    ax.bar(x, dice, color=colors, width=0.6)
    ax.set_xticks(x); ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=8)
    ax.set_ylabel("Dice(mask, full mask)")
    ax.set_ylim(0, 1.15)
    ax.set_title("(b) Agreement with the shipped full method")
    for xi, a, h in zip(x, order, holm):
        if a == "full":
            continue
        hv = fnum(h)
        tag = "n.s." if hv != hv else ("p_H<0.05" if hv < 0.05 else "n.s.")
        ax.text(xi, min(1.12, dice[list(order).index(a)] + 0.03), tag, ha="center", fontsize=6.5)
    fig.suptitle("Collagen pipeline ablation (Holm–Bonferroni, cluster sign-flip; wrong_matrix = negative control)",
                 y=1.04, fontsize=11)
    save(fig, outdir, "fig03_collagen_ablation")


# --------------------------------------------------------------------------- #
# Fig 4 — robustness to stain variation and image quality
# --------------------------------------------------------------------------- #
def fig_robustness(outdir, rob):
    if not rob:
        return
    v = [r["variant"] for r in rob]
    fam = [r["perturbation_family"] for r in rob]
    delta = [fnum(r["abs_delta_col_pct_mean_pp"]) for r in rob]
    lo = [fnum(r["delta_col_ci_lo_pp"]) for r in rob]
    hi = [fnum(r["delta_col_ci_hi_pp"]) for r in rob]
    colormap = {"stain_variation": C_BAD, "blur": "#DD8452", "noise": "#8172B3",
                "compression": "#CCB974", "illumination": "#64B5CD",
                "contrast": "#937860", "resampling": "#DA8BC3", "baseline": C_COL}
    colors = [colormap.get(f, C_RND) for f in fam]

    fig, ax = plt.subplots(figsize=(11.5, 4.4))
    x = np.arange(len(v))
    ax.bar(x, delta, color=colors, width=0.65)
    ax.set_xticks(x); ax.set_xticklabels(v, rotation=45, ha="right", fontsize=8)
    ax.set_ylabel("|Δ collagen area vs clean| (pp)")
    ax.set_title("Robustness of the classical collagen estimate to controlled perturbations")
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in
               [C_BAD, colormap["blur"], colormap["noise"], colormap["compression"],
                colormap["illumination"], colormap["contrast"], colormap["resampling"]]]
    ax.legend(handles, ["stain variation", "blur", "noise", "compression",
                        "illumination", "contrast", "resampling"], fontsize=7.5, ncol=4)
    fig.suptitle("Sensitivity of collagen-associated area to stain variation and image quality", y=1.02, fontsize=11)
    save(fig, outdir, "fig04_robustness")


# --------------------------------------------------------------------------- #
# Fig 5 — repeatability (test-retest) and within-image region consistency
# --------------------------------------------------------------------------- #
def fig_repeatability(outdir, rep, region):
    imgs = [r for r in rep if r.get("stem")]
    if not imgs:
        return
    cv = np.array([fnum(r["col_frac_cv_pct"]) for r in imgs])
    cr = np.array([fnum(r["coefficient_of_repeatability_pp"]) for r in imgs])
    qrows = [r for r in region if r["region"] == "WITHIN_IMAGE"]
    qcv = np.array([fnum(r.get("quadrant_cv_pct", "")) for r in qrows])

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.0))
    ax = axes[0]
    ax.hist(cv[np.isfinite(cv)], bins=12, color=C_COL, alpha=0.85)
    ax.set_xlabel("Test-retest CV of collagen area (%)")
    ax.set_ylabel("Images")
    ax.set_title("(a) Test-retest repeatability")

    ax = axes[1]
    ax.hist(cr[np.isfinite(cr)], bins=12, color=C_AI, alpha=0.85)
    ax.set_xlabel("Coefficient of repeatability (pp)")
    ax.set_ylabel("Images")
    ax.set_title("(b) Coefficient of repeatability")

    ax = axes[2]
    ax.hist(qcv[np.isfinite(qcv)], bins=12, color="#8172B3", alpha=0.85)
    ax.set_xlabel("Within-image quadrant CV (%)")
    ax.set_ylabel("Images")
    ax.set_title("(c) Within-image region consistency")
    fig.suptitle("Repeatability of the classical collagen estimate (content-preserving repeats & regions)",
                 y=1.03, fontsize=11)
    save(fig, outdir, "fig05_repeatability")


# --------------------------------------------------------------------------- #
# Fig 6 — disagreement-based reliability screening (error vs coverage)
# --------------------------------------------------------------------------- #
def fig_screening(outdir, da):
    rows = [r for r in da if str(r["cohort"]).startswith("error_vs_coverage")]
    if not rows:
        return
    cov, rel, rnd, p = [], [], [], []
    for r in rows:
        cov.append(float(str(r["cohort"]).split("@cov")[1]) / 100.0)
        rel.append(fnum(r["released_mae_pp"])); rnd.append(fnum(r["random_mae_pp"]))
        p.append(fnum(r["permutation_p"]))
    order = np.argsort(cov)
    cov = np.array(cov)[order]; rel = np.array(rel)[order]
    rnd = np.array(rnd)[order]; p = np.array(p)[order]

    fig, ax = plt.subplots(figsize=(8.2, 4.4))
    x = np.arange(len(cov))
    w = 0.38
    ax.bar(x - w / 2, rnd, w, color=C_RND, label="random selection")
    ax.bar(x + w / 2, rel, w, color=C_COL, label="disagreement-gated release")
    ax.set_xticks(x)
    ax.set_xticklabels([f"{int(c*100)}%" for c in cov])
    ax.set_xlabel("Coverage (fraction released)")
    ax.set_ylabel("Released-subset MAE vs fibrosis ref (pp)")
    ax.set_title("Disagreement-gated release vs random at matched coverage\n"
                 "(cross-quantity deviation; NOT collagen accuracy)")
    for xi, (rr, pp) in enumerate(zip(rel, p)):
        ax.text(xi + w / 2, rr + 0.05, f"p={pp:.3g}" if pp == pp else "", ha="center", fontsize=7)
    ax.legend(fontsize=8)
    save(fig, outdir, "fig06_disagreement_screening")


def fig_summary(outdir, summ):
    if not summ:
        return
    rows = [r for r in summ if r["cohort"] in
            ("CLEAN", "STAIN_VARIATION", "IMAGE_QUALITY", "ALL_PHOTOMETRIC", "MISLABEL_STAIN_HE")]
    pretty = {"CLEAN": "clean", "STAIN_VARIATION": "stain\nvariation", "IMAGE_QUALITY": "image\nquality",
              "ALL_PHOTOMETRIC": "all\nphotometric", "MISLABEL_STAIN_HE": "H&E\nmislabel"}
    labs = [pretty.get(r["cohort"], r["cohort"]) for r in rows]
    col = [fnum(r["col_collagen_pct_mean"]) for r in rows]
    lo = [fnum(r["col_pct_ci_lo"]) for r in rows]
    hi = [fnum(r["col_pct_ci_hi"]) for r in rows]
    dis = [fnum(r["disagreement_pp_mean"]) for r in rows]
    comp = [fnum(r["col_status_completed_frac"]) for r in rows]

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.0))
    x = np.arange(len(labs))
    axes[0].bar(x, col, color=C_COL, width=0.6)
    axes[0].errorbar(x, col, yerr=[np.maximum(0, np.array(col) - np.array(lo)),
                                   np.maximum(0, np.array(hi) - np.array(col))],
                     fmt="none", ecolor="k", capsize=3, lw=1)
    axes[0].set_xticks(x); axes[0].set_xticklabels(labs, fontsize=7.5)
    axes[0].set_ylabel("Collagen-associated area (%)")
    axes[0].set_title("(a) Collagen area by cohort")

    axes[1].bar(x, dis, color=C_BAD, width=0.6)
    axes[1].set_xticks(x); axes[1].set_xticklabels(labs, fontsize=7.5)
    axes[1].set_ylabel("Disagreement (pp)")
    axes[1].set_title("(b) Inter-pathway disagreement")

    axes[2].bar(x, comp, color=C_AI, width=0.6)
    axes[2].set_ylim(0, 105)
    axes[2].set_xticks(x); axes[2].set_xticklabels(labs, fontsize=7.5)
    axes[2].set_ylabel("Calibrated-OD completion (%)")
    axes[2].set_title("(c) Calibrated collagen measurement completed")
    for xi, v in zip(x, comp):
        axes[2].text(xi, v + 1.5, f"{v:.0f}%", ha="center", fontsize=7.5)
    fig.suptitle("Cohort summary: collagen-associated measurement and reliability screening", y=1.03, fontsize=11)
    save(fig, outdir, "fig07_cohort_summary")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=".")
    args = ap.parse_args()
    out = Path(args.out)
    figdir = out / "figures"

    pc = read_csv(out / "pathway_comparison.csv")
    lst = read_csv(out / "collagen_ablation_statistics.csv")
    rob = read_csv(out / "robustness.csv")
    rep = read_csv(out / "repeatability.csv")
    region = read_csv(out / "region_repeatability.csv")
    da = read_csv(out / "disagreement_analysis.csv")
    per_sample = read_csv(out / "per_sample.csv")
    summ = read_csv(out / "summary_stats.csv")

    if not pc:
        print("[warn] pathway_comparison.csv not found; run the study first.")
        return
    fig_pathways(figdir, pc, per_sample)
    fig_agreement(figdir, per_sample)
    fig_ablation(figdir, lst)
    fig_robustness(figdir, rob)
    fig_repeatability(figdir, rep, region)
    fig_screening(figdir, da)
    fig_summary(figdir, summ)
    print(f"[done] figures written to {figdir}")


if __name__ == "__main__":
    main()
