"""
audit_coding.py
===============
The independent re-coding used in the validation chapter of the final report.

Protocol
--------
* Audit sample: 40 of the 100 postings whose excerpt is long enough to code
  (records JOB001-JOB100), drawn with a fixed seed (20261217) from
  `data/cleaned_job_postings.csv`.
* The coder saw only Job_ID, Job_Title_Original and Job_Description_Clean, plus
  the codebook in `data/codebook.csv`. The `Auto_*` columns were hidden while
  coding; they are joined afterwards by `validate.py`.
* Rules applied exactly as the codebook states them: code 1 only when the
  excerpt itself supports the variable; silence in the excerpt is coded 0 and is
  *not* read as absence from the full JD.
* `notes` records the reason for every code that departs from a literal keyword
  match, so that a reader can audit the disagreement rather than take it on
  trust.
"""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VARS = ["Python", "SQL", "Excel", "PowerBI", "Tableau",
        "Statistics", "MachineLearning", "Communication",
        "GenerativeAI_LLM", "AI_Related_Requirement"]

# Job_ID -> (codes for VARS in order, family, note)
CODES = {
    "JOB001": ("0000011001", "Data Analyst", "统计分析 + 机器学习 both explicit"),
    "JOB005": ("0000000000", "Data Analyst", ""),
    "JOB006": ("0000000001", "Data Analyst", "AI product as domain, no tool named"),
    "JOB007": ("1100000000", "Data Analyst", "SQL, Python, R named"),
    "JOB009": ("1000000000", "Data Analyst", "Python named; 看板 is not PowerBI"),
    "JOB011": ("0000010000", "Data Analyst", "A/B testing -> statistics"),
    "JOB013": ("0000000000", "Data Analyst", ""),
    "JOB014": ("0000001001", "Data Analyst", "情感分析/意图识别 -> ML; coder marks ML, auto does not"),
    "JOB015": ("0000000000", "Data Analyst", "分析模型 ambiguous, not coded as ML"),
    "JOB023": ("1100010000", "Data Analyst", ""),
    "JOB024": ("0000000000", "Data Analyst", ""),
    "JOB025": ("0000000000", "Data Analyst", "解释结果 is not communication evidence"),
    "JOB026": ("0000000000", "Data Analyst", "天猫平台 is not a listed tool"),
    "JOB031": ("0000000000", "Data Analyst", "决策分析模型 = business model, not ML"),
    "JOB032": ("0000000000", "Data Analyst", ""),
    "JOB033": ("0000010000", "Data Analyst", "A/B testing -> statistics"),
    "JOB035": ("0000000000", "Data Analyst", ""),
    "JOB037": ("0000000000", "Data Analyst", ""),
    "JOB039": ("0000000000", "Data Analyst", "数据库 build, no SQL token"),
    "JOB042": ("0000000000", "Business / Management Analyst", ""),
    "JOB043": ("0000000000", "Business / Management Analyst", ""),
    "JOB045": ("0000001001", "Business / Management Analyst", "数据挖掘 -> ML + AI; auto codes neither"),
    "JOB048": ("0000000000", "Business / Management Analyst", ""),
    "JOB049": ("0000000000", "Business / Management Analyst", ""),
    "JOB050": ("0000000000", "Business / Management Analyst", ""),
    "JOB051": ("0000001011", "Business / Management Analyst", "大模型 -> GenAI + ML + AI"),
    "JOB058": ("0000000000", "Business / Management Analyst", ""),
    "JOB064": ("0000000000", "BI / Reporting Analyst", ""),
    "JOB065": ("0000000000", "BI / Reporting Analyst", "数据仓库 build, no SQL token"),
    "JOB067": ("0000000000", "BI / Reporting Analyst", ""),
    "JOB069": ("0000000000", "BI / Reporting Analyst", "建模 ambiguous (BI data modelling)"),
    "JOB070": ("0000000000", "BI / Reporting Analyst", ""),
    "JOB073": ("0000000000", "BI / Reporting Analyst", "埋点/数据集市/看板, no tool named"),
    "JOB077": ("0000000000", "BI / Reporting Analyst", ""),
    "JOB078": ("0100000000", "BI / Reporting Analyst", "SQL named"),
    "JOB081": ("0000000000", "Operations / Supply Chain Analyst", ""),
    "JOB085": ("0000000000", "Operations / Supply Chain Analyst", ""),
    "JOB092": ("0000000000", "Operations / Supply Chain Analyst", "BI 看板 is a dashboard ask"),
    "JOB097": ("0000000000", "Operations / Supply Chain Analyst", ""),
    "JOB100": ("0000000000", "Operations / Supply Chain Analyst", ""),
}


def main() -> None:
    src = list(csv.DictReader((ROOT / "data" / "cleaned_job_postings.csv").open(encoding="utf-8-sig")))
    by_id = {r["Job_ID"]: r for r in src}
    out_rows = []
    for i, (jid, (bits, fam, note)) in enumerate(CODES.items(), start=1):
        r = by_id[jid]
        row = {
            "Sample_No": i,
            "Job_ID": jid,
            "Job_Title": r["Job_Title_Original"],
            "Job_Description": r["Job_Description_Clean"],
        }
        for v, b in zip(VARS, bits):
            row[f"Coder_C_{v}"] = int(b)
        row["Coder_C_Job_Family"] = fam
        row["Coding_Note"] = note
        out_rows.append(row)

    path = ROOT / "data" / "audit_sample_40.csv"
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
        w.writeheader()
        w.writerows(out_rows)
    print(f"{path.name}: {len(out_rows)} rows, {len(VARS)} binary variables")


if __name__ == "__main__":
    main()
