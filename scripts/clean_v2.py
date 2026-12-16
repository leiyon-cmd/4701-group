"""
clean_v2.py
===========
The cleaning repair introduced in A3, kept separate from `build_dataset.py` so
that the A2 archive stays untouched.

What was broken in A2
---------------------
The `Experience_Group` field in the A2 workbook was standardised in two steps
that did not survive contact with the fallback source:

1. `经验不限` ("no experience limit") was folded into `0 years / entry`. That is a
   coding error, not a synonym: an open requirement is a posting that does not
   screen on experience, and in the sample those nine postings are mostly senior
   titles. Treating them as entry-level manufactured a +70% "entry premium" in
   the A2 model.
2. The fifty fallback (Liepin) records use a different convention (`N年以上`,
   `1年以下`). Nineteen of them fell through to `Not standardized`, so the
   experience variable was only usable on the BOSS subsample.

Rule applied here (lower bound rule)
------------------------------------
`N年以内` / `N年以下` -> band containing N (so `1年以内` is <1 year)
`N年以上`             -> band whose lower bound equals N (`2年以上` -> 2-5)
`A-B年`               -> band containing the lower bound A (`2-4年` -> 2-5)
`经验不限`            -> Open, its own category, never merged with entry level
Unparseable           -> Unspecified, kept as its own category and reported as
                         missing rather than silently assigned.

Output: data/cleaned_job_postings_a3.csv plus outputs/cleaning_report.json
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BANDS = ["<1 year", "1-3 years", "2-5 years", "5-10 years", "10+ years",
         "Open (no limit)", "Unspecified"]


def band(raw: str) -> str:
    s = (raw or "").strip()
    if not s or s in ("None", "nan"):
        return "Unspecified"
    if "不限" in s:
        return "Open (no limit)"
    if "以内" in s or "以下" in s:
        return "<1 year"
    m = re.search(r"(\d+)\s*-\s*(\d+)", s)
    if m:
        lo = int(m.group(1))
    else:
        m = re.search(r"(\d+)\s*年", s)
        if not m:
            return "Unspecified"
        lo = int(m.group(1))
    if lo < 1:
        return "<1 year"
    if lo <= 1:
        return "1-3 years"
    if lo <= 2:
        return "2-5 years"
    if lo <= 3:
        return "2-5 years"
    if lo < 5:
        return "2-5 years"
    if lo < 10:
        return "5-10 years"
    return "10+ years"


def main() -> None:
    src = ROOT / "data" / "cleaned_job_postings.csv"
    rows = list(csv.DictReader(src.open(encoding="utf-8-sig")))
    moved = 0
    for r in rows:
        new = band(r["Experience_Original"])
        r["Experience_Group_A3"] = new
        if new != r["Experience_Group"]:
            moved += 1

    out = ROOT / "data" / "cleaned_job_postings_a3.csv"
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    from collections import Counter
    dist_new = Counter(r["Experience_Group_A3"] for r in rows)
    dist_old = Counter(r["Experience_Group"] for r in rows)
    report = {
        "n": len(rows),
        "changed": moved,
        "old_distribution": dict(dist_old),
        "new_distribution": {b: dist_new.get(b, 0) for b in BANDS},
        "open_group_median_salary": None,
    }
    open_sal = [float(r["Salary_Midpoint_Monthly_K"]) for r in rows
                if r["Experience_Group_A3"] == "Open (no limit)" and r["Salary_Midpoint_Monthly_K"]]
    if open_sal:
        report["open_group_median_salary"] = round(sorted(open_sal)[len(open_sal) // 2], 1)
        report["open_group_n_salary"] = len(open_sal)

    (ROOT / "outputs").mkdir(exist_ok=True)
    (ROOT / "outputs" / "cleaning_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
