"""
analysis.py
===========
Every quantitative result quoted in the final report. Run from the repository
root:

    python scripts/analysis.py

Reads data/cleaned_job_postings_a3.csv (produced by clean_v2.py) and writes
outputs/analysis_outputs.json. Figures are built separately by figures.py.

Model notation: y = ln(advertised monthly midpoint in RMB thousands).
Reference cells - 1-3 years, Data Analyst, Beijing, BOSS直聘 - so the intercept
is the fitted pay of a general data analyst with 1-3 years in Beijing.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np

from stats_tools import ols, t_crit, welch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"

EXP_ORDER = ["1-3 years", "2-5 years", "5+ years", "Open (no limit)"]
EXP_REF = "1-3 years"
# bands with fewer than five postings are merged before estimation: <1 year has
# 2 postings and 10+ years has 3, so both are folded into their neighbour.
EXP_MERGE = {"<1 year": "1-3 years", "5-10 years": "5+ years", "10+ years": "5+ years"}
FAM_ORDER = ["Data Analyst", "Business / Management Analyst",
             "BI / Reporting Analyst", "Operations / Supply Chain Analyst"]
CITY_ORDER = ["北京", "上海", "深圳", "广州", "杭州"]
SKILLS = [("Python", "Auto_Python"), ("SQL", "Auto_SQL"), ("Excel", "Auto_Excel"),
          ("Power BI", "Auto_PowerBI"), ("Tableau", "Auto_Tableau"),
          ("Statistics", "Auto_Statistics"), ("Machine learning", "Auto_MachineLearning"),
          ("Communication", "Auto_Communication"),
          ("Generative AI / LLM", "Auto_GenerativeAI_LLM")]

# The ten AI-positive excerpts, classified by the role AI plays in the posting.
# Hand-assigned from the excerpt text; Job_IDs make each call checkable.
AI_TYPOLOGY = {
    "Use (tool the analyst wields)": ["JOB004", "JOB099"],
    "Analyse (AI product is the subject)": ["JOB006", "JOB060", "JOB062", "JOB003", "JOB030"],
    "Build (model or pipeline work)": ["JOB001", "JOB014", "JOB051"],
}


def load():
    rows = list(csv.DictReader((ROOT / "data" / "cleaned_job_postings_a3.csv").open(encoding="utf-8-sig")))
    for r in rows:
        r["salary"] = float(r["Salary_Midpoint_Monthly_K"]) if r["Salary_Midpoint_Monthly_K"] else None
        r["log_salary"] = math.log(r["salary"]) if r["salary"] else None
        raw = r["Experience_Group_A3"]
        r["exp_raw"] = raw
        r["exp"] = EXP_MERGE.get(raw, raw)
    return rows


def wilson(k: int, n: int, z: float = 1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (round(max(0.0, c - half) * 100, 1), round(min(1.0, c + half) * 100, 1))


def describe(rows):
    out = {}
    for key, order, target in (("Auto_Job_Family", FAM_ORDER, "family"),
                               ("City", CITY_ORDER, "city"),
                               ("exp", EXP_ORDER, "experience"),
                               ("Platform", ["BOSS直聘", "Liepin"], "platform")):
        block = {}
        for lvl in order:
            vals = [r["salary"] for r in rows if r[key] == lvl and r["salary"]]
            n_all = sum(1 for r in rows if r[key] == lvl)
            if n_all == 0:
                continue
            block[lvl] = {"n": n_all, "n_salary": len(vals),
                          "median": round(float(np.median(vals)), 1) if vals else None,
                          "q1": round(float(np.quantile(vals, .25)), 1) if vals else None,
                          "q3": round(float(np.quantile(vals, .75)), 1) if vals else None}
        out[target] = block
    vals = [r["salary"] for r in rows if r["salary"]]
    out["overall"] = {"n": len(vals), "median": round(float(np.median(vals)), 1),
                      "q1": round(float(np.quantile(vals, .25)), 1),
                      "q3": round(float(np.quantile(vals, .75)), 1),
                      "mean": round(float(np.mean(vals)), 2),
                      "sd": round(float(np.std(vals, ddof=1)), 2),
                      "min": min(vals), "max": max(vals)}
    return out


def design(rows, include_platform=False, include_ai=False):
    exp = [e for e in EXP_ORDER if e != EXP_REF]
    fam = [f for f in FAM_ORDER if f != "Data Analyst"]
    city = [c for c in CITY_ORDER if c != "北京"]
    X, names = [], ["const"]
    for r in rows:
        row = [1.0]
        row += [1.0 if r["exp"] == e else 0.0 for e in exp]
        row += [1.0 if r["Auto_Job_Family"] == f else 0.0 for f in fam]
        row += [1.0 if r["City"] == c else 0.0 for c in city]
        if include_platform:
            row.append(1.0 if r["Platform"] == "Liepin" else 0.0)
        if include_ai:
            row.append(1.0 if str(r["Auto_AI_Related_Requirement"]) == "1" else 0.0)
        X.append(row)
    names += [f"exp: {e}" for e in exp] + [f"fam: {f}" for f in fam] + [f"city: {c}" for c in city]
    if include_platform:
        names.append("platform: Liepin (vs BOSS)")
    if include_ai:
        names.append("AI mentioned in excerpt")
    return np.array(X), names


def fit(rows, label, include_platform=False, include_ai=False):
    sub = [r for r in rows if r["log_salary"] is not None]
    X, names = design(sub, include_platform, include_ai)
    y = np.array([r["log_salary"] for r in sub])
    res = ols(y, X, names)
    terms = []
    for row in res.tidy():
        is_const = row["term"] == "const"
        terms.append({
            "term": row["term"],
            "coef": round(row["coef"], 3),
            "level_k": round(math.exp(row["coef"]), 1) if is_const else None,
            "pct": None if is_const else round((math.exp(row["coef"]) - 1) * 100, 1),
            "pct_lo": None if is_const else round((math.exp(row["ci_lo"]) - 1) * 100, 1),
            "pct_hi": None if is_const else round((math.exp(row["ci_hi"]) - 1) * 100, 1),
            "p": round(row["p"], 3),
        })
    return {"label": label, "n": res.n, "r2": round(res.r2, 3),
            "adj_r2": round(res.adj_r2, 3), "terms": terms,
            "sd_resid": round(float(np.std(res.resid, ddof=1)), 3), "_res": res,
            "_has_platform": include_platform}


def oaxaca(rows, a_name, b_name, a_filter, b_filter, label):
    """Two-fold decomposition with a pooled reference structure (Neumark)."""
    sub = [r for r in rows if r["log_salary"] is not None]
    X, names = design(sub, include_platform=False)
    y = np.array([r["log_salary"] for r in sub])
    pool = ols(y, X, names)
    keep = [i for i, n in enumerate(names) if not n.startswith("fam:")]
    ia = [i for i, r in enumerate(sub) if a_filter(r)]
    ib = [i for i, r in enumerate(sub) if b_filter(r)]
    if len(ia) < 5 or len(ib) < 5:
        return None
    xa, xb = X[ia].mean(axis=0)[keep], X[ib].mean(axis=0)[keep]
    beta = pool.beta[keep]
    gap = float(y[ia].mean() - y[ib].mean())
    explained = float((xa - xb) @ beta)
    contrib = {}
    for i, n in enumerate([names[j] for j in keep]):
        if n == "const":
            continue
        contrib[n.split(":")[0]] = contrib.get(n.split(":")[0], 0.0) + float((xa[i] - xb[i]) * beta[i])
    return {"label": label, "a": a_name, "b": b_name, "n_a": len(ia), "n_b": len(ib),
            "median_a": round(float(np.exp(np.median([sub[i]["log_salary"] for i in ia]))), 1),
            "median_b": round(float(np.exp(np.median([sub[i]["log_salary"] for i in ib]))), 1),
            "gap_pct": round((math.exp(gap) - 1) * 100, 1),
            "explained_pct": round((math.exp(explained) - 1) * 100, 1),
            "composition_share": round(explained / gap, 3) if gap else None,
            "unexplained_pct": round((math.exp(gap - explained) - 1) * 100, 1),
            "contributions_pct": {k: round((math.exp(v) - 1) * 100, 1) for k, v in contrib.items()}}


def decision(rows, model):
    """Expected entry-level pay (1-3 years, bachelor, BOSS) for family x city."""
    cells = []
    for f in FAM_ORDER:
        for c in CITY_ORDER:
            obs = [r["salary"] for r in rows if r["Auto_Job_Family"] == f and r["City"] == c and r["salary"]]
            fake = {"exp": EXP_REF, "Auto_Job_Family": f, "City": c, "Platform": "BOSS直聘",
                    "Auto_AI_Related_Requirement": "0", "log_salary": 0.0}
            X, names = design([fake], include_platform=model["_has_platform"])
            pred = float(X[0] @ model["_res"].beta)
            se = float(np.sqrt(X[0] @ model["_res"].cov_beta @ X[0]))
            crit = t_crit(model["_res"].df)
            cells.append({"family": f, "city": c, "n_observed": len(obs),
                          "median_observed": round(float(np.median(obs)), 1) if obs else None,
                          "predicted_k": round(math.exp(pred), 1),
                          "pred_lo": round(math.exp(pred - crit * se), 1),
                          "pred_hi": round(math.exp(pred + crit * se), 1),
                          "supported": len(obs) >= 5})
    sup = [c for c in cells if c["supported"]]
    best = max(sup, key=lambda c: c["predicted_k"])
    status_quo = next(c for c in cells if c["family"] == "Data Analyst" and c["city"] == "北京")
    worst = min(sup, key=lambda c: c["predicted_k"])
    # family plan: average fitted pay over the four cities whose city effect is
    # not distinguishable from Beijing (Guangzhou is the only clear discount).
    plan = {}
    for f in FAM_ORDER:
        vals = [c["predicted_k"] for c in cells if c["family"] == f and c["city"] != "广州"]
        plan[f] = round(float(np.mean(vals)), 1)
    return {"family_plan": plan,
            "cells": cells, "n_supported": len(sup), "best": best,
            "status_quo": status_quo,
            "uplift_vs_status_quo_pct": round((best["predicted_k"] / status_quo["predicted_k"] - 1) * 100, 1),
            "gap_best_vs_worst_pct": round((best["predicted_k"] / worst["predicted_k"] - 1) * 100, 1),
            "worst": {k: worst[k] for k in ("family", "city", "predicted_k")}}


def main():
    rows = load()
    desc = describe(rows)
    n_desc = sum(1 for r in rows if r["Job_Description_Clean"] not in ("", "None"))
    n_codable = sum(1 for r in rows if str(r["Auto_AI_Related_Requirement"]) in ("0", "1"))

    skills = []
    for label, col in SKILLS:
        k = sum(1 for r in rows if str(r["Auto_AI_Related_Requirement"]) in ("0", "1") and r[col] == "1")
        lo, hi = wilson(k, n_codable)
        skills.append({"skill": label, "k": k, "pct": round(100 * k / n_codable, 1), "ci": [lo, hi]})

    typology = {k: {"n": len(v), "ids": v} for k, v in AI_TYPOLOGY.items()}

    m_full = fit(rows, "M1 all postings with pay, platform controlled", include_platform=True)
    boss_rows = [r for r in rows if r["Platform"] == "BOSS直聘"]
    m_boss = fit(boss_rows, "M2 BOSS subsample (single source)", include_platform=False)
    boss_ai = [r for r in boss_rows if str(r["Auto_AI_Related_Requirement"]) in ("0", "1")]
    m_ai = fit(boss_ai, "M3 BOSS subsample + AI indicator", include_platform=False, include_ai=True)

    dec_fam = oaxaca(boss_rows, "Business / Management", "BI / Reporting",
                     lambda r: r["Auto_Job_Family"] == "Business / Management Analyst",
                     lambda r: r["Auto_Job_Family"] == "BI / Reporting Analyst",
                     "Business vs BI")
    dec_ops = oaxaca(boss_rows, "Operations / Supply Chain", "BI / Reporting",
                     lambda r: r["Auto_Job_Family"] == "Operations / Supply Chain Analyst",
                     lambda r: r["Auto_Job_Family"] == "BI / Reporting Analyst",
                     "Operations vs BI")
    dec_ai = oaxaca(boss_ai, "AI mentioned", "AI absent",
                    lambda r: str(r["Auto_AI_Related_Requirement"]) == "1",
                    lambda r: str(r["Auto_AI_Related_Requirement"]) == "0",
                    "AI-positive vs AI-absent")

    ladder = {}
    for e in EXP_ORDER:
        vals = [r["salary"] for r in rows if r["exp"] == e and r["salary"]]
        if not vals:
            continue
        ladder[e] = {"n": len(vals), "median": round(float(np.median(vals)), 1),
                     "q1": round(float(np.quantile(vals, .25)), 1),
                     "q3": round(float(np.quantile(vals, .75)), 1)}
    ref_med = ladder[EXP_REF]["median"]
    for e, v in ladder.items():
        v["vs_ref_pct"] = round((v["median"] / ref_med - 1) * 100, 1)

    a = np.array([r["log_salary"] for r in rows if r["exp"] == "5+ years" and r["log_salary"]])
    b = np.array([r["log_salary"] for r in rows if r["exp"] == EXP_REF and r["log_salary"]])
    exp_test = welch(a, b)
    fa = np.array([r["log_salary"] for r in rows if r["Auto_Job_Family"] == "Business / Management Analyst" and r["log_salary"]])
    fb = np.array([r["log_salary"] for r in rows if r["Auto_Job_Family"] == "BI / Reporting Analyst" and r["log_salary"]])
    fam_test = welch(fa, fb)
    pa = np.array([r["log_salary"] for r in rows if r["Platform"] == "Liepin" and r["log_salary"]])
    pb = np.array([r["log_salary"] for r in rows if r["Platform"] == "BOSS直聘" and r["log_salary"]])
    plat_test = welch(pa, pb)

    pos = [r["log_salary"] for r in boss_ai if str(r["Auto_AI_Related_Requirement"]) == "1"]
    neg = [r["log_salary"] for r in boss_ai if str(r["Auto_AI_Related_Requirement"]) == "0"]
    w = welch(np.array(pos), np.array(neg))
    sd_res = m_boss["sd_resid"]
    se_mdes = sd_res * math.sqrt(1 / len(pos) + 1 / len(neg))
    mdes = (t_crit(len(pos) + len(neg) - 2) + 0.8416) * se_mdes
    se_gap = math.sqrt(np.var(pos, ddof=1) / len(pos) + np.var(neg, ddof=1) / len(neg))

    out = {
        "n_records": len(rows),
        "provenance": {"n": len(rows), "n_with_pay": sum(1 for r in rows if r["salary"]),
                       "n_with_description": n_desc, "n_codable": n_codable,
                       "by_platform": {p: {"n": sum(1 for r in rows if r["Platform"] == p),
                                           "with_desc": sum(1 for r in rows if r["Platform"] == p
                                                            and r["Job_Description_Clean"] not in ("", "None"))}
                                       for p in ("BOSS直聘", "Liepin")},
                       "missing_salary_ids": [r["Job_ID"] for r in rows if not r["salary"]]},
        "descriptives": desc,
        "skills": skills,
        "ai": {"n_positive": len(pos), "share_pct": round(100 * len(pos) / n_codable, 1),
               "typology": typology,
               "gap_pct": round((math.exp(w["diff"]) - 1) * 100, 1),
               "gap_p": round(w["p"], 4),
               "gap_ci": [round((math.exp(w["diff"] - t_crit(w["df"]) * se_gap) - 1) * 100, 1),
                          round((math.exp(w["diff"] + t_crit(w["df"]) * se_gap) - 1) * 100, 1)],
               "median_pos_k": round(float(np.median(np.exp(pos))), 1),
               "median_neg_k": round(float(np.median(np.exp(neg))), 1),
               "mdes_pct": round((math.exp(mdes) - 1) * 100, 1)},
        "models": [{k: v for k, v in m.items() if not k.startswith("_")} for m in (m_full, m_boss, m_ai)],
        "oaxaca": [d for d in (dec_fam, dec_ops, dec_ai) if d],
        "experience_ladder": ladder,
        "tests": {"5+ vs 1-3": {"pct": round((math.exp(exp_test["diff"]) - 1) * 100, 1),
                                  "p": round(exp_test["p"], 4), "n_a": exp_test["n_a"], "n_b": exp_test["n_b"]},
                  "business vs BI": {"pct": round((math.exp(fam_test["diff"]) - 1) * 100, 1),
                                     "p": round(fam_test["p"], 4)},
                  "liepin vs BOSS": {"pct": round((math.exp(plat_test["diff"]) - 1) * 100, 1),
                                     "p": round(plat_test["p"], 4)}},
    }
    out["decision"] = decision(rows, m_full)

    OUT.mkdir(exist_ok=True)
    (OUT / "analysis_outputs.json").write_text(json.dumps(out, ensure_ascii=False, indent=2, default=float),
                                               encoding="utf-8")

    print(f"N={out['n_records']} pay={out['provenance']['n_with_pay']} desc={n_desc} codable={n_codable}")
    print("overall:", out["descriptives"]["overall"])
    for k in ("family", "city", "experience", "platform"):
        print(k, {a: (b["n"], b["median"]) for a, b in out["descriptives"][k].items()})
    for m in out["models"]:
        print(f"\n[{m['label']}] n={m['n']} R2={m['r2']} adj={m['adj_r2']}")
        for t in m["terms"]:
            if t["term"] == "const":
                print(f"   const = {t['level_k']}K")
            else:
                print(f"   {t['term']:36s} {t['pct']:7.1f}%  [{t['pct_lo']:6.1f}, {t['pct_hi']:6.1f}]  p={t['p']:.3f}")
    for d in out["oaxaca"]:
        print(f"\n{d['label']}: gap={d['gap_pct']}% explained={d['explained_pct']}% "
              f"({d['composition_share']:.0%}) unexplained={d['unexplained_pct']}% {d['contributions_pct']}")
    print("\nladder:", {k: (v["median"], v["vs_ref_pct"]) for k, v in ladder.items()})
    print("tests:", out["tests"])
    print("AI:", {k: out["ai"][k] for k in ("n_positive", "gap_pct", "gap_ci", "gap_p", "mdes_pct")})
    print("skills:", [(s["skill"], s["k"], s["ci"]) for s in skills])
    d = out["decision"]
    print(f"\nbest: {d['best']['family']} / {d['best']['city']} {d['best']['predicted_k']}K "
          f"CI[{d['best']['pred_lo']},{d['best']['pred_hi']}] vs status quo {d['status_quo']['predicted_k']}K "
          f"(+{d['uplift_vs_status_quo_pct']}%)")


if __name__ == "__main__":
    main()
