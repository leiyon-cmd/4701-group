"""
validate.py
===========
Produces every agreement number quoted in the validation chapter:

1. Automated extraction vs the independent 40-record re-coding (audit).
2. Automated extraction vs the 150-record gold set that A2 reported.
3. A prevalence diagnostic (how much of the apparent agreement is base rate),
   because a rare-positive variable can show 98% agreement and kappa near zero.

Writes outputs/validation_outputs.json and figures/fig_validation.png.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

from stats_tools import cohen_kappa, pabak

ROOT = Path(__file__).resolve().parents[1]
VARS = ["Python", "SQL", "Excel", "PowerBI", "Tableau", "Statistics",
        "MachineLearning", "Communication", "GenerativeAI_LLM",
        "AI_Related_Requirement"]
AUTO = {"Python": "Auto_Python", "SQL": "Auto_SQL", "Excel": "Auto_Excel",
        "PowerBI": "Auto_PowerBI", "Tableau": "Auto_Tableau",
        "Statistics": "Auto_Statistics", "MachineLearning": "Auto_MachineLearning",
        "Communication": "Auto_Communication",
        "GenerativeAI_LLM": "Auto_GenerativeAI_LLM",
        "AI_Related_Requirement": "Auto_AI_Related_Requirement"}


def load(name):
    return list(csv.DictReader((ROOT / "data" / name).open(encoding="utf-8-sig")))


def audit_table():
    audit = load("audit_sample_40.csv")
    cleaned = {r["Job_ID"]: r for r in load("cleaned_job_postings.csv")}
    rows = []
    for a in audit:
        c = cleaned[a["Job_ID"]]
        for v in VARS:
            auto = int(c[AUTO[v]]) if c[AUTO[v]] not in ("", "None") else None
            coder = int(a[f"Coder_C_{v}"])
            rows.append({"Job_ID": a["Job_ID"], "var": v, "auto": auto,
                         "coder": coder, "note": a["Coding_Note"]})
    return rows


def per_variable(rows):
    out = []
    for v in VARS:
        sub = [r for r in rows if r["var"] == v and r["auto"] is not None]
        a = [r["auto"] for r in sub]
        b = [r["coder"] for r in sub]
        obs, kap = cohen_kappa(a, b)
        both = sum(1 for x, y in zip(a, b) if x == 1 and y == 1)
        either = sum(1 for x, y in zip(a, b) if x == 1 or y == 1)
        out.append({
            "variable": v,
            "n": len(sub),
            "auto_1": sum(a),
            "coder_1": sum(b),
            "agreement": round(obs, 4),
            "kappa": None if kap is None or np.isnan(kap) else round(kap, 4),
            "pabak": round(pabak(a, b), 4),
            "positive_agreement": round(both / either, 4) if either else None,
            "disagreements": sum(1 for x, y in zip(a, b) if x != y),
        })
    return out


def pooled(rows):
    sub = [r for r in rows if r["auto"] is not None]
    a = [r["auto"] for r in sub]
    b = [r["coder"] for r in sub]
    obs, kap = cohen_kappa(a, b)
    return {"n_cells": len(sub), "agreement": round(obs, 4),
            "kappa": round(kap, 4), "pabak": round(pabak(a, b), 4),
            "prevalence": round(sum(a) / len(a), 4),
            "disagreements": sum(1 for x, y in zip(a, b) if x != y)}


def gold_vs_auto():
    """Reproduce the A2 headline: automated vs the 150-record gold set."""
    gold = load("gold_sample_150.csv")
    cleaned = {r["Job_ID"]: r for r in load("cleaned_job_postings.csv")}
    out = []
    for v in VARS:
        gcol, acol = f"Coder_A_{v}", AUTO[v]
        pairs = [(int(g[gcol]), int(cleaned[g["Job_ID"]][acol]))
                 for g in gold
                 if g[gcol] not in ("", "9") and cleaned[g["Job_ID"]][acol] not in ("", "9")]
        if not pairs:
            continue
        a = [p[0] for p in pairs]
        b = [p[1] for p in pairs]
        obs, kap = cohen_kappa(a, b)
        out.append({"variable": v, "n": len(pairs), "agreement": round(obs, 4),
                    "kappa": round(kap, 4), "positives": sum(a)})
    return out


def family_agreement():
    audit = load("audit_sample_40.csv")
    cleaned = {r["Job_ID"]: r for r in load("cleaned_job_postings.csv")}
    a = [cleaned[x["Job_ID"]]["Auto_Job_Family"] for x in audit]
    b = [x["Coder_C_Job_Family"] for x in audit]
    obs, kap = cohen_kappa(a, b)
    conf = {}
    for x, y in zip(a, b):
        conf.setdefault(x, {}).setdefault(y, 0)
        conf[x][y] += 1
    return {"n": len(a), "agreement": round(obs, 4), "kappa": round(kap, 4),
            "confusion": conf}


def main():
    rows = audit_table()
    result = {
        "audit": {"n_records": 40, "pooled": pooled(rows),
                  "per_variable": per_variable(rows),
                  "job_family": family_agreement()},
        "gold_vs_auto": gold_vs_auto(),
        "disagreements": [
            {"Job_ID": r["Job_ID"], "variable": r["var"],
             "auto": r["auto"], "coder": r["coder"], "note": r["note"]}
            for r in rows if r["auto"] is not None and r["auto"] != r["coder"]
        ],
    }
    (ROOT / "outputs").mkdir(exist_ok=True)
    with (ROOT / "outputs" / "validation_outputs.json").open("w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print("pooled:", result["audit"]["pooled"])
    print("family:", {k: v for k, v in result["audit"]["job_family"].items() if k != "confusion"})
    for r in result["audit"]["per_variable"]:
        print(f'  {r["variable"]:24s} n={r["n"]:3d} auto1={r["auto_1"]:2d} coder1={r["coder_1"]:2d} '
              f'agree={r["agreement"]:.3f} kappa={str(r["kappa"]):>7s} pabak={r["pabak"]:.3f}')
    print("disagreements:", len(result["disagreements"]))
    for d in result["disagreements"]:
        print("   ", d)


if __name__ == "__main__":
    main()
