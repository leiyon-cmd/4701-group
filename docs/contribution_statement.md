# Contribution statement

Team 4701, MGS 4701 Business Analytics, Fall 2026. Initials follow the report (Appendix D).

| Initials | A1 – A2 | A3 contribution | Defence role |
|---|---|---|---|
| **L.Y.** | Collection and protocol; 100 BOSS records, search-term design, inclusion rules | Wave-2 Liepin fallback collection; provenance audit that established which fields survive from each wave; the coverage figure | Data provenance and the source failure — presents §2, answers why half the sample has no description |
| **W.Y.** | Cleaning and coding; gold-set rules, 150-record coding | Experience-field repair (`scripts/clean_v2.py`) and the A2→A3 audit trail; 40-record blind re-code; agreement, κ and PABAK; the disagreement table | Validation and coding disagreement — presents §3, answers why κ alone overstates reliability here |
| **W.Z.** | Analysis and writing; descriptive results, draft report | Pay models with HC1 errors, Oaxaca–Blinder decomposition, minimum detectable effect, the constrained decision problem and stop rule; report and deck | Findings, recommendation and stop rule — presents §4–6, states what the team would do differently |

## Shared

All three members read the full draft, checked the numbers against `outputs/analysis_outputs.json`, and agreed the wording of the limitations section. Every member speaks in the defence and is prepared to answer on any section, including sections they did not draft.

## Work split by output

| Output | Lead | Review |
|---|---|---|
| `data/cleaned_job_postings_a3.csv` | W.Y. | L.Y. |
| `outputs/analysis_outputs.json` | W.Z. | W.Y. |
| `outputs/validation_outputs.json` | W.Y. | W.Z. |
| `figures/` (9 figures) | W.Z. | L.Y. |
| Report (`4701_A3_Final_Report.docx`) | W.Z. | W.Y., L.Y. |
| Deck (`4701_A3_Defence_Slides.pptx`) | W.Z. | W.Y., L.Y. |

## Declaration

The work is ours. Generative AI was used as disclosed in `docs/ai_use_log.md`: code scaffolding, figure styling, document build scripts and language editing. No data, code label, disagreement or conclusion was produced by a tool without a team member checking it against the repository outputs.
