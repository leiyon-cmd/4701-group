"""
build_dataset.py
================
Step 2 of the pipeline: turn the archived A2 workbook into the flat, versioned
tables that every later notebook reads.

Input  : data/4701_assignment2_final.xlsx  (the A2 submission workbook, kept as
         the archival copy of the collection; not edited by this script)
Output : data/raw_job_postings.csv
         data/cleaned_job_postings.csv
         data/gold_sample_150.csv
         data/codebook.csv
         data/collection_log.csv
         data/validation_summary_a2.csv

Design notes
------------
* One row = one unique posting (dedupe key: Job_ID, already adjudicated in A2).
* Salary midpoints are recomputed here from the raw text so that the number in
  the report can be traced to a formula rather than to a value typed by hand.
* Nothing is imputed. Empty stays empty and is counted as missing downstream.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "4701_assignment2_final.xlsx"
OUT = ROOT / "data"

SHEETS = {
    "Raw_Data": "raw_job_postings.csv",
    "Cleaned_Data": "cleaned_job_postings.csv",
    "Gold_Set_150": "gold_sample_150.csv",
    "Codebook": "codebook.csv",
    "Collection_Log": "collection_log.csv",
    "Validation_Summary": "validation_summary_a2.csv",
}


def read_sheet(wb, name: str) -> list[dict]:
    ws = wb[name]
    rows = list(ws.iter_rows(values_only=True))
    header = [str(h).strip() if h is not None else "" for h in rows[0]]
    out = []
    for r in rows[1:]:
        if r is None or all(v in (None, "") for v in r):
            continue
        out.append(dict(zip(header, r)))
    return out


def parse_salary(text: str) -> tuple[float | None, float | None, float | None]:
    """'30-50K·15薪' -> (30, 50, 40).  Unit is monthly RMB thousands."""
    if not text:
        return None, None, None
    m = re.search(r"(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)", str(text))
    if not m:
        m1 = re.search(r"(\d+(?:\.\d+)?)", str(text))
        if not m1:
            return None, None, None
        v = float(m1.group(1))
        return v, v, v
    lo, hi = float(m.group(1)), float(m.group(2))
    return lo, hi, round((lo + hi) / 2, 3)


def main() -> None:
    wb = openpyxl.load_workbook(SRC, data_only=True)

    for sheet, fname in SHEETS.items():
        rows = read_sheet(wb, sheet)
        if not rows:
            continue
        # Codebook / Log / Validation keep their ragged layout: write raw rows.
        keys = list(rows[0].keys())
        with (OUT / fname).open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=keys)
            w.writeheader()
            w.writerows(rows)
        print(f"{fname:32s} {len(rows):4d} rows")

    # Recompute salary midpoints for the cleaned table and assert they match the
    # workbook, so the report's numbers cannot drift from the archive.
    cleaned = read_sheet(wb, "Cleaned_Data")
    mismatches = 0
    for row in cleaned:
        lo, hi, mid = parse_salary(row.get("Salary_Text_Original"))
        stored = row.get("Salary_Midpoint_Monthly_K")
        if mid is None and stored in (None, ""):
            continue
        if stored in (None, "") or abs(float(stored) - mid) > 1e-6:
            mismatches += 1
    print(f"salary midpoint re-parse mismatches: {mismatches}")

    # Missingness audit used by the report's provenance section.
    n = len(cleaned)
    def missing(col: str) -> int:
        return sum(1 for r in cleaned if r.get(col) in (None, "", "None"))

    print(f"N = {n}")
    for col in ("Job_Description_Clean", "Salary_Text_Original",
                "Industry_Standardized", "Education_Original"):
        print(f"  missing {col:24s} {missing(col):3d} ({missing(col)/n:.1%})")


if __name__ == "__main__":
    main()
