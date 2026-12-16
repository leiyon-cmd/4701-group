"""
figures.py
==========
Rebuilds every figure in the final report from outputs/analysis_outputs.json and
outputs/validation_outputs.json. Run after analysis.py and validate.py:

    python scripts/figures.py

Palette and type are shared across the report and the slide deck.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parents[1]
DECK = os.environ.get("DECK") == "1"
NOTITLE = os.environ.get("NOTITLE") == "1"
FIG = ROOT / "figures" / "deck" if DECK else ROOT / "figures"
FIG.mkdir(parents=True, exist_ok=True)

INK = "#16212B"
NAVY = "#123A5E"
STEEL = "#4E7591"
GOLD = "#B08A2E"
SAND = "#E7E1D4"
CORAL = "#A9503B"
GREY = "#8C95A0"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11 if DECK else 9,
    "axes.edgecolor": INK,
    "axes.labelcolor": INK,
    "axes.titlesize": 12 if DECK else 10,
    "axes.titleweight": "bold",
    "axes.titlecolor": INK,
    "xtick.color": INK,
    "ytick.color": INK,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.02 if DECK else 0.06,
    "savefig.transparent": DECK,
})


def ttl(ax, text, **kw):
    """Headline inside a figure. Suppressed for the slide deck, where the slide
    headline carries the sentence instead."""
    if not DECK and not NOTITLE:
        ax.set_title(text, **kw)

CITY_EN = {"北京": "Beijing", "上海": "Shanghai", "深圳": "Shenzhen",
           "广州": "Guangzhou", "杭州": "Hangzhou"}
FAM_SHORT = {"Data Analyst": "Data analyst",
             "Business / Management Analyst": "Business / mgmt analyst",
             "BI / Reporting Analyst": "BI / reporting analyst",
             "Operations / Supply Chain Analyst": "Operations / supply chain"}


def load(name, folder="outputs"):
    return json.loads((ROOT / folder / name).read_text(encoding="utf-8"))


def footnote(fig, text):
    if DECK:
        return
    fig.text(0.01, -0.10, text, fontsize=6.5, color=GREY, ha="left", va="top")


# ------------------------------------------------------------------ 1 coverage
def fig_coverage(a):
    fig, ax = plt.subplots(figsize=(7.2, 2.4))
    if DECK:
        fig.patch.set_alpha(0)
    prov = a["provenance"]
    boss, lie = prov["by_platform"]["BOSS直聘"], prov["by_platform"]["Liepin"]
    rows = [("Liepin\n4 Nov 2026", lie["with_desc"], lie["n"] - lie["with_desc"]),
            ("BOSS Zhipin\n28 Sep 2026", boss["with_desc"], boss["n"] - boss["with_desc"])]
    for y, (label, keep, none) in enumerate(rows):
        if keep:
            ax.barh(y, keep, color=NAVY, height=0.5)
            ax.text(keep / 2, y, f"{keep} with an excerpt", va="center", ha="center",
                    color="white", fontsize=8.5)
        if none:
            ax.barh(y, none, left=keep, color=SAND, edgecolor=GREY, linewidth=0.5, height=0.5)
            ax.text(keep + none / 2, y, f"{none} listing cards only", va="center", ha="center",
                    color=INK, fontsize=8.5)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels(["Liepin\n4 Nov 2026", "BOSS Zhipin\n28 Sep 2026"], fontsize=8.5)
    ax.set_xlabel("postings")
    ax.set_xlim(0, 118)
    ax.set_ylim(-0.7, 1.7)
    ttl(ax, "What survives to the coding stage: half the fallback sample has no job description")
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    footnote(fig, "Source: data/cleaned_job_postings_a3.csv. Pay is available for 148/150; the two missing are 'negotiable' listings.")
    fig.savefig(FIG / "fig01_coverage.png")
    plt.close(fig)


# -------------------------------------------------------------- 2 distribution
def fig_distribution(a):
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 2.9), gridspec_kw={"width_ratios": [1.05, 1]})
    import csv
    rows = list(csv.DictReader((ROOT / "data" / "cleaned_job_postings_a3.csv").open(encoding="utf-8-sig")))
    pay = np.array([float(r["Salary_Midpoint_Monthly_K"]) for r in rows if r["Salary_Midpoint_Monthly_K"]])
    ax = axes[0]
    ax.hist(pay, bins=np.arange(0, 80, 4), color=STEEL, edgecolor="white", linewidth=0.7)
    med = a["descriptives"]["overall"]["median"]
    ax.axvline(med, color=CORAL, linewidth=1.4)
    ax.set_ylim(0, ax.get_ylim()[1] * 1.22)
    ax.annotate(f"median {med:.1f}K", xy=(med, ax.get_ylim()[1] * 0.97),
                xytext=(med + 8, ax.get_ylim()[1] * 0.97), color=CORAL, fontsize=7.8,
                va="top", arrowprops=dict(arrowstyle="-", color=CORAL, linewidth=0.7))
    ax.set_xlabel("advertised monthly midpoint (RMB thousands)")
    ax.set_ylabel("postings")
    ttl(ax, "Pay is wide, not clustered")

    ax = axes[1]
    fam = a["descriptives"]["family"]
    order = sorted(fam, key=lambda k: fam[k]["median"])
    for i, k in enumerate(order):
        d = fam[k]
        ax.plot([d["q1"], d["q3"]], [i, i], color=SAND, linewidth=7, solid_capstyle="butt")
        ax.plot([d["q1"], d["q3"]], [i, i], color=STEEL, linewidth=1.6)
        ax.plot([d["median"], d["median"]], [i - 0.16, i + 0.16], color=NAVY, linewidth=2.6)
        ax.text(d["q3"] + 1.2, i, f'{d["median"]:.1f}K  (n={d["n"]})', va="center", fontsize=8.8, color=INK)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([FAM_SHORT[k] for k in order], fontsize=8.8)
    ax.set_xlim(0, 46)
    ax.set_xlabel("monthly midpoint (RMB thousands)")
    ttl(ax, "Four role families, one 2x spread")
    ax.tick_params(axis="y", length=0)
    footnote(fig, "Bars: median, thick line: interquartile range. Reference line at the overall median (24.0K).")
    fig.tight_layout()
    fig.savefig(FIG / "fig02_distribution.png")
    plt.close(fig)


# ------------------------------------------------------------- 3 experience
def fig_experience(a):
    lad = a["experience_ladder"]
    order = ["1-3 years", "2-5 years", "5+ years", "Open (no limit)"]
    fig, ax = plt.subplots(figsize=(7.2, 2.6))
    for i, k in enumerate(order):
        d = lad[k]
        ax.plot([d["q1"], d["q3"]], [i, i], color=SAND, linewidth=9, solid_capstyle="butt")
        ax.plot([d["q1"], d["q3"]], [i, i], color=STEEL, linewidth=1.4)
        ax.plot(d["median"], i, "o", color=NAVY, markersize=6)
        label = f'{d["median"]:.1f}K'
        if k != "1-3 years":
            label += f'   {d["vs_ref_pct"]:+.0f}% vs entry'
        else:
            label += "   (reference)"
        ax.text(d["q3"] + 1.2, i, label, va="center", fontsize=8.8)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([f"{k}  (n={lad[k]['n']})" for k in order], fontsize=8.8)
    ax.set_xlim(5, 62)
    ax.set_xlabel("monthly midpoint (RMB thousands)")
    ttl(ax, "An unattached requirement is not a junior requirement: what 'no limit' actually pays")
    ax.tick_params(axis="y", length=0)
    footnote(fig, "Experience bands re-derived in clean_v2.py; 'Open (no limit)' = postings that state no experience requirement. Four bands, all n >= 9.")
    fig.savefig(FIG / "fig03_experience.png")
    plt.close(fig)


# ------------------------------------------------------------ 4 coefficients
def fig_coefficients(a):
    m = a["models"][0]
    terms = [t for t in m["terms"] if t["term"] != "const"]
    blocks = [("exp: 2-5 years", "Experience"), ("exp: 5+ years", "Experience"),
              ("exp: Open (no limit)", "Experience"),
              ("fam: Business / Management Analyst", "Role family"),
              ("fam: BI / Reporting Analyst", "Role family"),
              ("fam: Operations / Supply Chain Analyst", "Role family"),
              ("city: 上海", "City"), ("city: 深圳", "City"),
              ("city: 广州", "City"), ("city: 杭州", "City"),
              ("platform: Liepin (vs BOSS)", "Source")]
    order = [b[0] for b in blocks]
    label_of = {
        "exp: 2-5 years": "2-5 yrs (vs 1-3)",
        "exp: 5+ years": "5+ yrs (vs 1-3)",
        "exp: Open (no limit)": "no limit stated",
        "fam: Business / Management Analyst": "Business / mgmt",
        "fam: BI / Reporting Analyst": "BI / reporting",
        "fam: Operations / Supply Chain Analyst": "Operations / supply",
        "city: 上海": "Shanghai", "city: 深圳": "Shenzhen",
        "city: 广州": "Guangzhou", "city: 杭州": "Hangzhou",
        "platform: Liepin (vs BOSS)": "Liepin (vs BOSS)",
    }
    tmap = {t["term"]: t for t in terms}
    fig, ax = plt.subplots(figsize=(7.2, 3.5))
    hatches = {"Experience": NAVY, "Role family": STEEL, "City": GOLD, "Source": GREY}
    ylabels = []
    for i, key in enumerate(order):
        t = tmap[key]
        y = len(order) - i
        col = hatches[dict(blocks)[key]]
        ax.plot([t["pct_lo"], t["pct_hi"]], [y, y], color=col, linewidth=1.6)
        ax.plot(t["pct"], y, "o", color=col, markersize=6)
        sig = "  *" if t["p"] < 0.05 else ""
        ax.text(t["pct_hi"] + 3, y, f'{t["pct"]:+.0f}%{sig}', va="center", fontsize=8.8, color=INK)
        ylabels.append((y, label_of[key]))
    ax.axvline(0, color=INK, linewidth=0.8)
    ax.set_yticks([y for y, _ in ylabels])
    ax.set_yticklabels([l for _, l in ylabels], fontsize=9.0)
    ax.set_xlabel("effect on advertised pay (%) with 95% CI")
    ax.set_xlim(-55, 150)
    ttl(ax, f"Pay structure, n={m['n']}: experience sets the price, not the role label")
    ax.tick_params(axis="y", length=0)
    handles = [Rectangle((0, 0), 1, 1, color=c) for c in hatches.values()]
    ax.legend(handles, list(hatches.keys()), frameon=False, fontsize=8.4,
              loc="lower right", ncol=2)
    footnote(fig, "M1 OLS on ln(midpoint), HC1 SEs, platform controlled, R2 = %.3f. * p < 0.05. Reference: 1-3 years, data analyst, Beijing, BOSS." % m["r2"])
    fig.savefig(FIG / "fig04_coefficients.png")
    plt.close(fig)


# ------------------------------------------------------------ 5 decomposition
def fig_decomposition(a):
    d = a["oaxaca"][0]
    fig, ax = plt.subplots(figsize=(7.2, 2.7))
    steps = [("Observed gap\nBusiness vs BI", d["gap_pct"], "total")]
    contrib = d["contributions_pct"]
    running = 0.0
    bars = []
    for k, lab in (("exp", "experience mix"), ("city", "city mix")):
        bars.append((lab, contrib.get(k, 0.0)))
        running += contrib.get(k, 0.0)
    bars.append(("unexplained:\nsame profile,\ndifferent price", d["unexplained_pct"]))
    x = 0
    ax.bar(x, d["gap_pct"], color=NAVY, width=0.55)
    ax.text(x, d["gap_pct"] + 1.5, f'{d["gap_pct"]:.1f}%', ha="center", fontsize=8.5, fontweight="bold")
    x += 1
    base = 0.0
    for lab, v in bars:
        color = SAND if v >= 0 else CORAL
        ax.bar(x, v, bottom=base, color=color, edgecolor=GREY, linewidth=0.4, width=0.55)
        ax.text(x, base + v + 1.2, f'{v:+.1f}%', ha="center", fontsize=8)
        base += v
        x += 1
    ax.bar(x, d["gap_pct"], color=STEEL, width=0.55)
    ax.text(x, d["gap_pct"] + 1.5, f'{d["gap_pct"]:.1f}%', ha="center", fontsize=8.5)
    ax.set_xticks(range(x + 1))
    ax.set_xticklabels(["observed gap\nBusiness vs BI", "experience\nmix", "city\nmix",
                        "unexplained\n(different price)", "rebuilt\ngap"], fontsize=7.2)
    ax.set_ylabel("gap in advertised pay (%)")
    ttl(ax, "Only %d%% of the family gap is composition; the rest is a different price for the same profile"
                 % round(100 * (d["composition_share"] or 0)))
    ax.set_ylim(0, d["gap_pct"] * 1.25)
    fig.subplots_adjust(bottom=0.26)
    footnote(fig, f'{d["a"]} (n={d["n_a"]}) vs {d["b"]} (n={d["n_b"]}), BOSS subsample only. Two-fold Oaxaca-Blinder, pooled reference structure.')
    fig.savefig(FIG / "fig05_decomposition.png")
    plt.close(fig)


# ---------------------------------------------------------------- 6 evidence
def fig_evidence(a):
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 2.9), gridspec_kw={"width_ratios": [1.25, 1]})
    sk = sorted(a["skills"], key=lambda s: s["k"])
    ax = axes[0]
    for i, s in enumerate(sk):
        lo, hi = s["ci"]
        ax.plot([lo, hi], [i, i], color=SAND, linewidth=6, solid_capstyle="butt")
        ax.plot([lo, hi], [i, i], color=STEEL, linewidth=1.2)
        ax.plot(s["pct"], i, "o", color=NAVY, markersize=5)
        ax.text(hi + 0.5, i, f'{s["k"]}/100', va="center", fontsize=8.2)
    ax.set_yticks(range(len(sk)))
    ax.set_yticklabels([s["skill"] for s in sk], fontsize=8.8)
    ax.set_xlabel("share of codable postings mentioning the skill (%, 95% CI)")
    ax.set_xlim(0, 22)
    ttl(ax, "No skill clears 6% of the evidence base")
    ax.tick_params(axis="y", length=0)

    ax = axes[1]
    typ = a["ai"]["typology"]
    labels = ["AI as a tool\nthe analyst uses", "AI product is\nthe subject", "AI model or\npipeline work"]
    keys = list(typ.keys())
    vals = [typ[k]["n"] for k in keys]
    cols = [GOLD, STEEL, NAVY]
    ax.bar(range(3), vals, color=cols, width=0.6)
    for i, v in enumerate(vals):
        ax.text(i, v + 0.12, str(v), ha="center", fontsize=9, fontweight="bold")
    ax.set_xticks(range(3))
    ax.set_xticklabels(labels, fontsize=7.2)
    ax.set_ylim(0, 6.5)
    ax.set_ylabel("postings")
    ttl(ax, "The 10 AI mentions, by role")
    footnote(fig, "Left: automated coding on the 100 postings with an excerpt. Right: hand classification of the ten AI-positive excerpts; Job_IDs in AI_TYPOLOGY (analysis.py).")
    fig.tight_layout()
    fig.savefig(FIG / "fig06_evidence_ceiling.png")
    plt.close(fig)


# --------------------------------------------------------------- 7 validation
def fig_validation(v):
    rows = v["audit"]["per_variable"]
    fig, ax = plt.subplots(figsize=(7.2, 3.0))
    y = np.arange(len(rows))
    for i, r in enumerate(rows):
        ax.plot([r["pabak"], r["pabak"]], [i - 0.26, i - 0.04], color=SAND, linewidth=8, solid_capstyle="butt")
        ax.plot(r["pabak"], i - 0.15, "|", color=GOLD, markersize=10, markeredgewidth=2)
        if r["kappa"] is not None:
            ax.plot(r["kappa"], i + 0.17, "o", color=NAVY, markersize=5.2)
            kt = f'{r["kappa"]:.2f}'
            kc = INK
        else:
            kt, kc = "n/a", CORAL
        ax.text(1.10, i, f'{r["agreement"]:.2f}', fontsize=8.6, color=GREY, va="center")
        ax.text(1.27, i, kt, fontsize=8.6, color=kc, va="center", fontweight="bold")
    ax.set_yticks(y)
    ax.set_yticklabels([f'{r["variable"]}  ({r["auto_1"]}/{r["n"]})' for r in rows], fontsize=9.0)
    ax.set_xlim(-0.06, 1.38)
    ttl(ax, "98.8% agreement overall - and a kappa that collapses where positives are rare", pad=12)
    ax.set_xticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.axvline(0, color=INK, linewidth=0.7)
    ax.set_xlabel("agreement statistic")
    ttl(ax, "98.8% agreement overall - and a kappa that collapses to 0 where positives are rare")
    ax.tick_params(axis="y", length=0)
    footnote(fig, "Circles: Cohen's kappa; gold bars: PABAK. Right columns: raw agreement (grey) and kappa (bold). "
                  "Label in brackets: positives in the 40-record audit sample. Pooled kappa %.2f on 400 cells, 5 disagreements."
             % v["audit"]["pooled"]["kappa"])
    fig.savefig(FIG / "fig07_validation.png")
    plt.close(fig)


# ----------------------------------------------------------------- 8 decision
def fig_decision(a):
    dec = a["decision"]
    fams = ["Business / Management Analyst", "Operations / Supply Chain Analyst",
            "Data Analyst", "BI / Reporting Analyst"]
    cities = ["北京", "上海", "深圳", "广州", "杭州"]
    grid = np.full((len(fams), len(cities)), np.nan)
    marks = {}
    for c in dec["cells"]:
        i, j = fams.index(c["family"]), cities.index(c["city"])
        grid[i, j] = c["predicted_k"]
        marks[(i, j)] = c["supported"]
    fig, ax = plt.subplots(figsize=(7.2, 2.8))
    vmin, vmax = np.nanmin(grid), np.nanmax(grid)
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list(
        "sand2navy", ["#F3EFE6", "#CBBFA5", "#7E9AAE", NAVY])
    im = ax.imshow(grid, cmap=cmap, vmin=vmin, vmax=vmax, aspect="auto")
    for (i, j), ok in marks.items():
        val = grid[i, j]
        ax.text(j, i, f"{val:.1f}", ha="center", va="center", fontsize=9,
                color="white" if val > (vmin + vmax) / 2 else INK,
                fontweight="bold" if ok else "normal")
        if not ok:
            ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False,
                                   edgecolor=CORAL, hatch="///", linewidth=0))
    ax.set_xticks(range(len(cities)))
    ax.set_xticklabels([CITY_EN[c] for c in cities], fontsize=8)
    ax.set_yticks(range(len(fams)))
    ax.set_yticklabels([FAM_SHORT[f] for f in fams], fontsize=7.8)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ttl(ax, "Fitted entry-level pay (RMB thousands) for a bachelor's holder with 1-3 years")
    cb = fig.colorbar(im, ax=ax, fraction=0.028, pad=0.02)
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=6.5)
    footnote(fig, "Cells hatched in red have fewer than five observed postings and are shown for completeness only. Fitted from M1; city effects inside a family are within noise of each other.")
    fig.savefig(FIG / "fig08_decision.png")
    plt.close(fig)


# -------------------------------------------------------------------- 9 power
def fig_power(a):
    ai = a["ai"]
    mde10 = ai["mdes_pct"]
    sd = a["models"][1]["sd_resid"]
    ns = np.arange(5, 121)
    curve = [(math.exp((1.96 + 0.8416) * sd * math.sqrt(1 / n + 1 / (9 * n))) - 1) * 100 for n in ns]
    fig, ax = plt.subplots(figsize=(7.2, 2.6))
    ax.plot(ns, curve, color=NAVY, linewidth=1.6)
    ax.axhline(20, color=GOLD, linewidth=1.2, linestyle="--")
    ax.text(60, 22.5, "a 20% AI premium: the size a reader would expect", fontsize=7, color=GOLD)
    ax.plot(10, mde10, "o", color=CORAL, markersize=7)
    ax.annotate(f"our sample: 10 AI-positive\npostings -> {mde10:.0f}% detectable",
                xy=(10, mde10), xytext=(24, mde10 + 6), fontsize=7.2, color=CORAL,
                arrowprops=dict(arrowstyle="-", color=CORAL, linewidth=0.8))
    ax.set_xlabel("AI-positive postings (with a 90:10 sample split)")
    ax.set_ylabel("minimum detectable premium (%)")
    ax.set_xlim(0, 121)
    ax.set_ylim(0, 100)
    ttl(ax, "Why the AI finding is a direction, not a number")
    footnote(fig, f"80% power, two-sided 5%, residual SD {sd:.3f} from M2.")
    fig.savefig(FIG / "fig09_power.png")
    plt.close(fig)


def main():
    a = load("analysis_outputs.json")
    v = load("validation_outputs.json")
    fig_coverage(a)
    fig_distribution(a)
    fig_experience(a)
    fig_coefficients(a)
    fig_decomposition(a)
    fig_evidence(a)
    fig_validation(v)
    fig_decision(a)
    fig_power(a)
    for p in sorted(FIG.glob("*.png")):
        print(p.name, p.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
