# AI use log — A3

Disclosure of generative-AI assistance in the final assignment, in the form the course brief asks for: what the tool did, what we did, and how each output was checked. The team remains responsible for every number, coding decision and sentence in the submission.

## Tools

| Tool | Used for | Not used for |
|---|---|---|
| ChatGPT | planning language, restructuring the A1 brief, tightening report prose | producing data, coding records, choosing the research question |
| Claude (via WorkBuddy) | code scaffolding for the analysis and figure scripts, document/deck build scripts, consistency checks between report and outputs | interpreting results, writing the recommendation without review |

## Log

| # | Stage | What the tool produced | What we did with it | Check |
|---|---|---|---|---|
| 1 | Question | alternative wordings of the A1 research question | selected and narrowed the question ourselves; the A2→A3 narrowing is our decision | compared against the A1 brief |
| 2 | Cleaning | first draft of the experience-band parser | rewrote the rules (lower-bound rule, `经验不限` as its own category); the parser is ours | unit-checked on 19 Liepin strings and 9 open-limit records; counts in `cleaning_report.json` |
| 3 | Analysis | skeleton for OLS with HC1 errors and the Oaxaca–Blinder decomposition | specified the models, reference groups, and the merge of sparse bands | coefficients recomputed in `scripts/analysis.py`; every number read from `analysis_outputs.json`, none typed by hand |
| 4 | Figures | matplotlib styling, axis and annotation code | chose what each figure had to show; reworked labels after rendering | each figure inspected as PNG at final print size; nine figures, no overlap |
| 5 | Validation | draft of the agreement/κ/PABAK script | drew the 40-record sample ourselves and re-coded it blind | 400 cells, 5 disagreements listed by record and variable in Appendix C |
| 6 | Report | language editing for clarity and length | rewrote the argument, checked every claim against the outputs | page-by-page PDF render; each cited number traced to `analysis_outputs.json` |
| 7 | Deck | slide layout code and transition settings | chose the narrative, the one-idea-per-slide rule, and the speaker notes | all 19 slides rendered to PNG and inspected; transitions verified in the PPTX XML |

## What the AI did not do

- It did not collect any record, assign any code, or resolve any disagreement in the audit.
- It did not decide the recommendation or the stop rule; both follow from the decision table the team specified.
- It did not invent a source, a citation or a statistic. Where the evidence was thin — ten AI positives, five skill mentions — the report says so instead of filling the gap.

## Verification rule we applied

Every quantitative sentence in the report must be reproducible by running the scripts in `repo/scripts` in the documented order. If a number could not be traced to `outputs/analysis_outputs.json` or `outputs/validation_outputs.json`, it was removed rather than adjusted.
