# Data documentation

**Dataset:** Chinese business-analytics job advertisements, 150 unique postings, five cities.
**Collection window:** 28 September 2026 (BOSS Zhipin, 100 records) and 4 November 2026 (Liepin, 50 records).
**Unit of observation:** one public job listing, identified by `Job_ID` (`JOB001`–`JOB150`).
**Currency and units:** monthly gross pay in RMB thousands (`Salary_Midpoint_Monthly_K = 24.0` means 24,000 RMB per month).

## 1. Files

| File | Rows | Contents |
|---|---:|---|
| `raw_job_postings.csv` | 150 | fields exactly as collected, including full original strings |
| `cleaned_job_postings.csv` | 150 | A2 cleaned file, carried forward unchanged as the archival record |
| `cleaned_job_postings_a3.csv` | 150 | analysis file; experience field re-parsed by `clean_v2.py` |
| `gold_sample_150.csv` | 150 | hand-coded skill flags, family label, BA-relevance label |
| `audit_sample_40.csv` | 40 | blind re-code used for the reliability check |
| `codebook.csv` | 12 rules | decision rule for every coded variable |
| `collection_log.csv` | 2 | wave, date, platform, keyword, pages, records kept |
| `validation_summary_a2.csv` | — | the A2 workbook's own validation sheet, retained |

`data/4701_assignment2_final.xlsx` is the A2 submission workbook. It is the archival copy of the collection and is never edited by the scripts.

## 2. Schema

Grouped for readability; the CSV keeps the flat order.

**Identity and source**

| Field | Type | Notes |
|---|---|---|
| `Job_ID` | string | unique; assigned at collection, stable across files |
| `Platform` | category | `BOSS直聘` (100), `Liepin` (50) |
| `Company_Name` | string | as displayed on the public card; 90 distinct companies in wave 1 |
| `Job_Title_Original` | string | verbatim title |
| `Job_Title_Standardized` | string | normalised title used for reading, not for modelling |

**Location, industry, pay**

| Field | Type | Notes |
|---|---|---|
| `City` | category | Beijing, Shanghai, Shenzhen, Guangzhou, Hangzhou |
| `Industry_Original` / `Industry_Standardized` | string / category | original label and a 50-level standardisation |
| `Salary_Text_Original` | string | e.g. `30-50K·15薪`; two records read `面议` |
| `Salary_Min_Monthly_K`, `Salary_Max_Monthly_K` | float | parsed bounds, monthly RMB thousands |
| `Salary_Midpoint_Monthly_K` | float | `(min + max) / 2`; **analysis outcome**, 148 non-missing |

The annual-multiplier suffix (`·15薪`) is recorded in the original string but not applied to the monthly midpoint; the report is explicit that these are advertised monthly figures.

**Requirements**

| Field | Type | Notes |
|---|---|---|
| `Experience_Original` | string | verbatim, e.g. `3-5年`, `经验不限`, `2年以上` |
| `Experience_Group` | category | A2 standardisation; superseded, see §4 |
| `Experience_Group_A3` | category | repaired bands: `<1 year`, `1-3 years`, `2-5 years`, `5-10 years`, `10+ years`, `Open (no limit)`, `Unspecified` |
| `Education_Original` / `Education_Group` | string / category | 大专, 本科, 硕士, 不限 |
| `Employment_Type` | category | full-time unless stated |

**Text**

| Field | Type | Notes |
|---|---|---|
| `Job_Description_Original` | string | the listing-card excerpt as printed; empty for all 50 Liepin records |
| `Job_Description_Clean` | string | whitespace-normalised, markup stripped; mean length ≈ 30 characters |

**Coded variables (hand-coded gold set)**

Nine binary skill flags — `Auto_Python`, `Auto_SQL`, `Auto_Excel`, `Auto_PowerBI`, `Auto_Tableau`, `Auto_Statistics`, `Auto_MachineLearning`, `Auto_Communication`, `Auto_GenerativeAI_LLM` — plus `Auto_AI_Related_Requirement` (0/1/9), `Auto_BA_Related` (0/1) and `Auto_Job_Family` (four families + `Not BA-Related`).

`9` is **not codable**, not "no". It is applied wherever the description is missing, and every rate in the report divides by the 100 codable records, never by 150.

**Housekeeping**

`Duplicate_Removed` (0/1), `Cleaning_Notes` (free text, one line per changed record).

## 3. Collection and inclusion

Population: business-analytics, data-analysis and business-intelligence roles advertised in mainland China in the study window.

Search terms: `Business Analyst`, `Data Analyst`, `BI Analyst`, `Business Intelligence Analyst`, `商业分析师`, `数据分析师`, `经营分析`, plus AI terms (`AI`, `Generative AI`, `大模型`) used only to identify AI-related requirements, not to add records.

Inclusion: title or duties clearly analytical; located in one of the five cities; salary or experience stated; not a duplicate.

Exclusion: software engineering, data engineering/infrastructure, IT support, data entry, sales, accounting — unless analytical decision support is a core duty; duplicates; postings outside mainland China; postings missing the fields required for the analysis.

Wave 1 read 28 public listing pages and kept 100 records. Wave 2 read 3 Liepin listing pages and kept 50. The fallback was triggered by a security page on BOSS detail pages during the second session; the fallback wave carries no description text, which is the single largest limitation in the dataset.

## 4. Cleaning decisions

1. **Salary parsing.** `parse_salary()` handles `K`, `千`, `万`, ranges with `-`/`–`, and the `·N薪` suffix. Unparseable or `面议` → empty. Two records are empty (`JOB129`, `JOB135`); nothing is imputed.
2. **Experience repair (`clean_v2.py`).** The A2 field mapped `经验不限` to `0 years / entry`, which manufactured a spurious entry premium, and left 19 Liepin records as `Not standardized`. A3 re-parses the original strings with a lower-bound rule: `N年以内`/`N年以下` → `<1 year`; `A-B年` → the band containing A; `N年以上` → the band whose lower bound is N; `经验不限` → its own `Open (no limit)` category; anything else → `Unspecified`, reported as missing. Both cleaned files are kept so the change is auditable.
3. **Sparse bands.** `<1 year` (n = 2) and `10+ years` (n = 3) are merged into neighbours before estimation; the analysis uses four bands, each with n ≥ 9.
4. **Duplicates.** Adjudicated in A2 on title + company + city; the surviving record is flagged `Duplicate_Removed = 0`. No fuzzy dedupe is applied afterwards.
5. **Standardisation.** City and industry labels are mapped to fixed vocabularies; original labels are retained. Job family is assigned from duties, never from company industry.
6. **No imputation anywhere.** Missing stays missing and is counted.

## 5. Coding rules

The codebook is deliberately exclusionary: a tool is counted only when the text names it in a requirement or duty, never because the employer uses it, never from a generic mention of "programming", "databases", "dashboards" or "AI". Family assignment takes the primary business function; the company's industry is not evidence of family.

`Auto_AI_Related_Requirement` requires a candidate-facing duty or qualification. An AI company, an AI product, or AI in the company description does not qualify. The ten positives split into three readings: AI as a tool the analyst uses (2), AI product as the subject of analysis (5), model or pipeline work (3).

## 6. Reliability check

Forty records drawn at random from the 100 codable postings (`seed = 20261217`) were re-coded against the codebook without reference to the machine labels. Ten binary variables × 40 records = 400 cells.

| Statistic | Value |
|---|---|
| Raw agreement | 98.8% (395/400) |
| Cohen's κ | 0.86 |
| PABAK | 0.975 |
| Disagreements | 5 |
| Prevalence of positives | 4.25% of cells |

The five disagreements are all false negatives where a tool appears in a compressed phrase (for example a stack listed as `SQL/Python/Excel` inside a longer sentence). Per-variable κ is unstable when a variable has one or two positives in a 40-record sample; the report therefore shows agreement and κ together and treats the audit as evidence of consistent rule application, not as inter-coder reliability between two independent humans.

## 7. Known limitations

- Fifty postings have no description; every text-based share rests on 100 records.
- Descriptions are listing-card excerpts (~30 characters), not full job descriptions.
- Advertised pay is an employer statement, not observed pay; midpoints discard range width and the annual multiplier.
- Two platforms and two dates are pooled only with a platform control; the decomposition is restricted to the BOSS subsample.
- The five cities are a convenience frame, not a random sample of the Chinese market.

## 8. Ethics

Public listing fields only. No login-walled pages, no recruiter or candidate information, no personal data. Company names appear only as printed on the public card. Coursework use only.
