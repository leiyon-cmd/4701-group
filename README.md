# MGS 4701 · Team 4701 · Final submission (A3)

**What Chinese business-analytics advertisements actually pay for: role family, experience and the AI question in 150 postings, September–November 2026.**

This repository holds the data, code, figures and validation record behind the final report and the defence deck. Every number quoted in the report is produced by a script here; nothing is typed in by hand.

## The question and the answer

*Which role families and experience bands in the Chinese business-analytics market pay above the market median for a bachelor's holder with one to three years' experience — and what does the evidence say about AI requirements?*

Median advertised monthly pay across 148 postings with a stated range is **24.0K** (IQR 16.5–31.8K). Pay is ordered by experience first and role family second:

- **Experience.** Moving from 1–3 years to 2–5 years is associated with about **+25%**; to 5+ years, about **+88%**. Postings that state no experience limit pay **+103%** relative to the entry band — they are senior roles in disguise, not an entry route.
- **Role family.** After controls, **Business / Management Analyst** carries the largest premium (**+29%**, 95% CI +10 to +49) and **BI / Reporting Analyst** the largest discount (**−18%**, CI −27 to −9). Data Analyst and Operations sit between them and are not distinguishable from the reference.
- **AI.** Ten of 100 codable postings mention AI. Their median pay is 33.8K against 22.5K, a **+40%** gap (CI +11 to +77, p = 0.007) — but with ten positives the design can only resolve effects above **44%**, so a 20% premium would be invisible here. The gap is a signal, not an estimate to act on.
- **Skills.** No skill is named in more than 5 of 100 postings. The descriptions average about thirty characters, so absence of a tool means "not printed", not "not required". The report therefore quotes no skills share as a market rate.

The decision rule in the report maximises fitted entry pay subject to at least five postings per chosen cell: **Business / Management Analyst** is the recommendation (19.3K fitted), against 10.8K for the worst supported cell (BI / Reporting Analyst in Guangzhou), a gap of 82%.

## What is in the repository

```
data/            raw, cleaned and audit datasets, codebook, collection log
scripts/         every step, in run order
notebooks/       same steps as executed notebooks, outputs retained
figures/         nine report figures (figures/deck/ holds slide variants)
outputs/         analysis_outputs.json, validation_outputs.json, cleaning_report.json
docs/            data documentation, AI-use log, contribution statement
```

Key files:

| File | What it is |
|---|---|
| `data/raw_job_postings.csv` | 150 records as collected, original text fields |
| `data/cleaned_job_postings_a3.csv` | analysis file, experience field repaired (see §Known issues) |
| `data/cleaned_job_postings.csv` | A2 cleaned file, carried forward unchanged for comparison |
| `data/gold_sample_150.csv` | hand-coded gold set with the nine skill flags and family labels |
| `data/audit_sample_40.csv` | the 40-record blind re-code used for the reliability check |
| `data/codebook.csv` | decision rules for every coded variable |
| `data/collection_log.csv` | two collection waves, dates, platforms, page counts |
| `outputs/analysis_outputs.json` | every estimate, interval, test and decision cell in the report |

## Data provenance in one paragraph

Two waves. Records JOB001–JOB100 are public BOSS Zhipin listing excerpts collected on 28 September 2026; each carries a 30-character card summary, which is the only text we hold. Records JOB101–JOB150 are Liepin fallback listings collected on 4 November 2026, imported because BOSS detail pages served a security page during that session; these have salary, city, experience and education but **no description at all**. Pay is available for 148 of 150 (two are "negotiable"), descriptions for 100 of 150. All description-derived variables are therefore computed on the BOSS subsample and never on the full 150. Full schema and cleaning rules: [`docs/data_documentation.md`](docs/data_documentation.md).

## Reproduce

From the repository root, Python 3.11+ with the packages in `requirements.txt`:

```bash
python scripts/build_dataset.py        # xlsx -> raw / cleaned / gold CSVs
python scripts/clean_v2.py             # repair the experience field -> *_a3.csv
python scripts/audit_coding.py         # draw the 40-record audit sample
python scripts/validate.py             # agreement, Cohen's kappa, PABAK
python scripts/analysis.py             # models, decomposition, power, decision
python scripts/figures.py              # nine figures
```

Notebooks `01`–`05` run the same sequence with outputs retained; open them from `notebooks/` so relative paths resolve. `DECK=1 python scripts/figures.py` writes the slide variants (no in-figure titles, transparent background) to `figures/deck/`.

The report and deck are built by `../build/make_report.py` and `../build/make_slides.py`, which read `outputs/analysis_outputs.json` directly. They are kept outside the repository because they depend on local Word/PowerPoint automation.

## Validation

A 40-record sample was re-coded against the codebook without looking at the machine labels: 400 binary cells, **98.8% raw agreement, Cohen's κ = 0.86, PABAK = 0.975**, five disagreements. The high κ is flattered by the low prevalence of positives (4.25% of cells); per-variable κ is unstable where a variable has one or two positives in the sample, which is why the report shows agreement and κ side by side rather than quoting κ alone. The check establishes that the coding rules are applied consistently — it is not inter-coder reliability between two independent humans.

## Known issues

- **Experience field.** The A2 workbook collapsed "经验不限" into a single bucket and overflowed short bands; `clean_v2.py` re-parses the original strings into four bands (1–3, 2–5, 5+, Open). Both files are kept so the change is auditable. Bands with fewer than five postings were merged before estimation ("<1 year", "10+ years").
- **No descriptions for the fallback wave.** This is the binding constraint on every text-based claim, and the reason the report's question narrowed between A2 and A3.
- **Advertised pay, not paid pay.** Ranges are employer statements; midpoints are used throughout.
- **Two waves, two platforms.** The pay model controls for platform; the decomposition is run on the BOSS subsample only.

## Ethics and terms of use

Only publicly visible listing fields were recorded. No login-walled pages were scraped, no recruiter or candidate data was collected, and company names are kept only as they appeared on the public card. The dataset is for coursework and is not redistributed beyond the course.

## AI use and contributions

Generative AI was used for code scaffolding, figure styling, document build scripts and language editing; all estimates were regenerated from the scripts above and checked against the report. Details: [`docs/ai_use_log.md`](docs/ai_use_log.md). Division of work: [`docs/contribution_statement.md`](docs/contribution_statement.md).

## Release

Tag `final` on `main`. Report: `4701_A3_Final_Report.docx` (also `.doc` and PDF). Deck: `4701_A3_Defence_Slides.pptx`, 19 slides, transitions on every slide, speaker notes on every slide.
