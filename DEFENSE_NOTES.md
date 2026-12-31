# Tunisia Ecological Risk DSS — Defense and Handoff Notes

## Evidence and scope

Use the numbers below as demonstration outputs, not operational environmental
measurements. Inputs and outputs are normalized, unitless 0–100 indices. The scored
dataset has eight unique site rows; the ecological-risk tiers below are classified
by the dominant configured fuzzy membership, not by stored hard thresholds.

Primary evidence:

- `outputs/scored_tunisia_sites.csv` — exact site rows and saved scores.
- `outputs/evaluation_report.txt` — the `Extreme Stress` scenario, its output scores,
  input values, and strongest activated rules.
- `BI_SUMMARY.md` — audited counts, computed seasonal summaries, cross-file
  reconciliation, and visualization audit.
- `README.md` — architecture, setup, reproducibility, and limitations.

## 1. 50/50 contribution matrix

This is a responsibility split, not a LOC or effort estimate.

| Binome — inference engine and validation (50%) | BI/GUI owner — presentation and handoff (50%) |
|---|---|
| Implemented the Mamdani engine in `fuzzy_engine.py`: validated inputs/configuration, built the fuzzy system, evaluated site/scenario scores, ranked rule activations, calculated sensitivity, and exported reports. | Owns preprocessing and BI presentation in `prepare_data.py`: de-duplication, mean imputation, season normalization, heat categories, and descriptive chart generation. |
| Maintains `config/fuzzy_config.json`: 10 inputs, two outputs, membership sets, 30 rule presets, and inference settings including centroid defuzzification. | Owns Tkinter ergonomics in `app.py`: site/scenario controls, result hierarchy, rule/sensitivity panels, report-export status, scrollbars, responsive sizing, and high-DPI evaluation output. |
| Added/maintains `tests/test_validation.py`, including validation, scenarios, sensitivity, report-export, and real-site score expectations. | Owns `outputs/heat_levels_bar.png`, `outputs/seasons_pie.png`, and the generated `outputs/gui_evaluation.png`; documents score interpretation and reproducibility in `README.md`, `BI_SUMMARY.md`, and this handoff. |
| Backend handoff evidence: the evaluated site scores are in `outputs/scored_tunisia_sites.csv`; `outputs/evaluation_report.txt` is an engine-exported `Extreme Stress` report. | Reviewed the integration boundary for this handoff: read the engine API and config, checked the protected test expectations, reconciled saved site scores against a fresh engine evaluation, and compared the scenario report against a fresh engine export. |

**Review boundary:** the current branch tip is merge commit `5948630`, titled
“Merge pull request #1 from Nadine155/feature/fuzzy-engine-quality.” This handoff
review checks the merged interface and output consistency; it does not claim that a
new PR review or approval has already occurred for the uncommitted BI/GUI changes.
The protected engine, config, and test files remain unmodified.

## 2. Slide-by-slide blueprint

Nine slides fit the requested scope. Use a restrained layout: one main visual and a
few high-value callouts per slide.

### Slide 1 — Title and scope

- **Title:** Tunisia Ecological Risk DSS: Interpretable Risk Scoring and Decision Support.
- **Left:** project name, presenter names/50–50 responsibilities, and a one-line
  scope statement: “A small demonstration system for comparing normalized
  environmental scenarios.”
- **Right:** crop of `outputs/gui_evaluation.png` as the hero image.
- **Footer:** “Eight prepared site records; normalized 0–100 indices; not an
  operational forecast.”

### Slide 2 — Ecological problem in Tunisia

- **Top:** frame the decision-support question: how can multiple environmental
  indicators be combined into an explainable risk/action-priority view?
- **Left column:** list examples represented in this project—heat stress, water
  salinity, soil moisture/erosion, biodiversity, runoff, and fire hazard.
- **Right column:** small conceptual flow `indicators → fuzzy rules → risk and
  action-priority outputs`.
- **Bottom note:** the repository contains a small demonstration dataset, not
  national monitoring evidence; do not make unsupported claims about prevalence,
  trends, or impacts across Tunisia.

### Slide 3 — Dataset and preprocessing

- **Left:** a four-step pipeline: raw CSV (9 rows) → remove one duplicate key →
  mean-impute one missing `soil_moisture` value → 8 clean/scored sites.
- **Center:** place `outputs/heat_levels_bar.png`.
- **Right KPI cards:** `8` unique scored sites; `1` duplicate removed; `1` raw null
  imputed; `0` nulls after preprocessing.
- **Callout:** the missing value is at Tozeur Oasis; its prepared
  `soil_moisture` is `44.7142857`. Source: `BI_SUMMARY.md` and
  `outputs/clean_tunisia_sites.csv`.

### Slide 4 — Mamdani fuzzy architecture

- **Across the slide:** draw three boxes with arrows.
  1. **Inputs:** air pollution AQI, water salinity, soil moisture, soil erosion,
     vegetation cover, biodiversity index, heat stress, coastal runoff,
     groundwater depletion, fire hazard.
  2. **Inference:** Low/Medium/High input memberships; 30 configured rule presets;
     Mamdani aggregation; centroid defuzzification over 0–100.
  3. **Outputs:** ecological risk and recommended-action priority.
- **Bottom-left:** include a compact membership-function sketch from
  `outputs/gui_evaluation.png`.
- **Bottom-right:** explain that the result is a continuous index score; fuzzy
  membership labels are not probability or confidence.
- **Source:** `config/fuzzy_config.json`, `README.md`.

### Slide 5 — BI KPIs and regional/seasonal patterns

- **Left 60%:** a sorted site table from `outputs/scored_tunisia_sites.csv`, showing
  region, season, ecological risk, and action priority. Highlight:
  - CSV data row 3, `site_id=3`, Ichkeul Wetland (Printemps): **23.01 / 24.62**
    (lowest risk).
  - CSV data row 5, `site_id=5`, Sfax Industrial (Ete): **86.46 / 65.31**
    (highest risk).
- **Upper-right:** `outputs/seasons_pie.png` with Ete 5 (62.50%),
  Printemps 2 (25.00%), Automne 1 (12.50%).
- **Lower-right:** three-row seasonal risk table from `BI_SUMMARY.md`:
  - Ete: n=5; mean risk 64.286; range 57.06–86.46.
  - Printemps: n=2; mean risk 29.835; range 23.01–36.66.
  - Automne: n=1; mean risk 45.990; range 45.99–45.99.
- **Caption:** one prepared site per region; this is site-level comparison, not a
  spatially modeled regional average. Optional tier card: dominant membership
  Low 1, Moderate 6, High 1; explicitly label it “audit-derived, not stored tier.”

### Slide 6 — GUI walkthrough

- **Left half:** screenshot of `app.py` with the `Extreme Stress` result displayed;
  use `outputs/gui_evaluation.png` as the exported chart inset.
- **Right half:** annotate the exact controls: prepared-site combobox, preset
  scenario buttons, **Evaluate Risk**, **Export Evaluation Report**, strongest
  activated rules, and sensitivity panel.
- **Top banner:** `Extreme Stress` — risk **87.86/100**, action priority
  **67.80/100 (Targeted Conservation)** from `outputs/evaluation_report.txt`.
- **Small note:** this is a preset scenario, not a ninth scored site.

### Slide 7 — Sensitivity and explainability

- **Left:** use the R1–R5 excerpt from `outputs/evaluation_report.txt`. For example,
  R1 activation strength **0.778**:
  `heat_stress=high AND fire_hazard=high → risk=high,
  action=emergency_intervention`.
- **Right:** show the live sensitivity panel for Sfax Industrial (CSV data row 5).
  On a fresh `±10` analysis from that row:
  - `groundwater_depletion` 75 → 65: risk delta **−20.01**, action delta **0.00**.
  - `soil_moisture` 22 → 32: risk delta **−17.35**, action delta **0.00**.
  - `vegetation_cover` 25 → 35: risk delta **−10.62**, action delta **−6.02**.
- **Footer:** rule activation strength is not a probability; sensitivity deltas are
  model responses around this specific input row, not causal estimates.

### Slide 8 — Limitations and future work

- **Left column — current limitations:** eight demonstration sites; five are Ete;
  normalized index inputs rather than physical units; expert-style rulebase requiring
  specialist calibration; no temporal trends or geographic spatial dependencies.
- **Right column — next steps:** expand and document representative monitoring data;
  validate input definitions with environmental experts; test rules and memberships
  with domain reviewers; add temporal/spatial evidence only when available; benchmark
  against a suitable labeled-data baseline if labels are collected.
- **Bottom strip:** separate “demonstrated now” from “proposed future work.”
- **Source:** `README.md`, `BI_SUMMARY.md`.

### Slide 9 — Conclusion and decision boundary

- **Left:** restate the deliverable: a reproducible, inspectable desktop prototype
  that combines indicators and displays scores, rules, and sensitivity.
- **Center:** repeat the verified comparison: Ichkeul Wetland **23.01**, Sfax
  Industrial **86.46**, and separate `Extreme Stress` scenario **87.86**.
- **Right:** decision boundary: use results for demonstration and discussion only;
  do not present as validated national risk ranking or operational intervention
  advice.
- **Close:** “The next defensible step is better data and expert calibration—not
  stronger claims from this small demo.”

## 3. Timed two-minute live demo

The dropdown labels below follow `app.py`’s zero-based dataframe index. CSV data-row
numbers exclude the header. Each numeric result is also present in
`outputs/scored_tunisia_sites.csv` or `outputs/evaluation_report.txt`.

### 0:00–0:20 — Establish the baseline

- **0:00–0:04:** launch `python app.py`; let the initial prepared site load.
- **0:04–0:08:** open **Load prepared site** and select
  `2: Ichkeul Wetland (Printemps)` (CSV data row 3, `site_id=3`).
- **0:08–0:20 — Say:** “Ichkeul is the lowest-risk scored site here:
  **23.01/100** risk and **24.62/100** action priority, classified as Monitor by the
  GUI’s action rule. These are normalized demo indices.”

### 0:20–0:50 — Contrast the highest-risk scored site

- **0:20–0:24:** reopen the prepared-site combobox and select
  `4: Sfax Industrial (Ete)` (CSV data row 5, `site_id=5`).
- **0:24–0:35 — Say:** “Sfax Industrial is **86.46/100** risk and **65.31/100**
  action priority. Compared with Ichkeul, the risk score is higher by 63.45 points.”
- **0:35–0:50:** point to the result label and plotted score marker; say the GUI
  labels this action priority Targeted Conservation. Do not equate that action
  label with a validated field intervention.

### 0:50–1:25 — Load the scenario and explain rules

- **0:50–0:56:** click the **Extreme Stress** preset button.
- **0:56–1:08 — Say:** “This is a preset stress-test, not a measured site:
  `outputs/evaluation_report.txt` records **87.86/100** risk and **67.80/100**
  action priority, labeled Targeted Conservation.”
- **1:08–1:25:** point to **Why this result? | Strongest activated rules**. Read R1:
  strength **0.778**, high heat stress AND high fire hazard, high risk and emergency
  intervention. Clarify that rule activation strength is not a probability.

### 1:25–1:50 — Demonstrate sensitivity

- **1:25–1:30:** select `4: Sfax Industrial (Ete)` again to restore the saved site
  inputs.
- **1:30–1:45 — Say:** “For this site, a ten-point groundwater-depletion decrease
  (75 to 65) produces a **−20.01** risk delta; increasing soil moisture from 22 to
  32 produces **−17.35**. These are local model sensitivities, not causal effects.”
- **1:45–1:50:** point to the live sensitivity panel; mention that it ranks the
  largest tested one-input changes.

### 1:50–2:00 — Close with the limitation

- **1:50–2:00 — Say:** “The prototype makes a small set of site and scenario results
  inspectable. With eight demo sites, normalized indices, and no spatial or temporal
  model, the next step is expert calibration and broader validated data—not
  operational deployment.”

### Backup if Tkinter or the display lags

1. Do not repeatedly click while the synchronous callback is working.
2. Switch to the already generated `outputs/gui_evaluation.png` and
   `outputs/evaluation_report.txt`; narrate the Extreme Stress result **87.86/100**
   and **67.80/100** plus R1 strength **0.778**.
3. Use `outputs/scored_tunisia_sites.csv` or the sorted table on Slide 5 for the
   Ichkeul/Sfax comparison (**23.01** vs. **86.46**).
4. State plainly that the live UI paused and continue with the verified static
   outputs; do not claim the demo interaction completed.

## 4. Jury Q&A bank

### 1. Why use fuzzy logic instead of a machine-learning model?

The prototype has a configurable expert-style rulebase and no labeled training set
in the repository, so fuzzy inference makes the decision path inspectable without
claiming learned predictive performance. A supervised baseline could be compared if
representative labels become available. **Do not claim fuzzy logic is more accurate
than ML.**

### 2. Why exactly 30 rules?

`config/fuzzy_config.json` contains 30 rule presets spanning Low, Moderate, and High
output terms; the current engine applies those configured rules. The count is a
design choice in this prototype, not an empirically optimized or exhaustive rule
set. **Do not claim the rulebase is complete or scientifically optimal.**

### 3. Aren’t the membership functions subjective?

Yes. The current input sets and output terms are explicit configuration choices, and
the README calls the rulebase expert-style and in need of environmental-specialist
calibration. The UI and rule report expose the resulting reasoning, but
interpretability does not remove subjectivity. **Do not describe the memberships as
validated thresholds.**

### 4. How sensitive are results to centroid defuzzification?

The configured output is a continuous centroid score on a 0–100 universe; local
input sensitivity is shown separately. The Sfax row’s tested groundwater-depletion
change from 75 to 65 yields a −20.01 risk delta, but that is not a comparison of
defuzzification methods. **Do not call centroid scores robust to alternate
membership shapes or defuzzifiers without testing them.**

### 5. Is eight sites enough to represent Tunisia?

No. `outputs/scored_tunisia_sites.csv` has eight unique sites, five in Ete, two in
Printemps, and one in Automne; the README explicitly describes the dataset as a
small demonstration dataset. **Do not generalize its rankings or seasonal pattern
to the country.**

### 6. Does the system model geographic or seasonal dependence?

No spatial relationships or temporal trends are modeled; the README lists both as
limitations. The seasonal table is a descriptive grouping of the available records,
and each prepared region has one site record. **Do not call this spatial analysis,
forecasting, or a seasonal causal effect.**

### 7. Can the GUI scale to a large dataset or heavy sensitivity workloads?

`app.py` runs evaluation, sensitivity analysis, and chart updates synchronously from
Tkinter callbacks. That is adequate for this small demonstration, but a much larger
workload could make the window feel unresponsive; background execution and
thread-safe UI updates would need separate design and testing. **Do not claim
large-scale or concurrent production readiness.**

### 8. How can someone reproduce the result?

Use the pinned `requirements.txt`, the Windows setup and workflow in `README.md`,
then run `python prepare_data.py`, `python fuzzy_engine.py`, the documented unittest
discovery command, and `python app.py`. The audited environment was Python 3.14.4;
the tests pass, while scikit-fuzzy emits a NumPy deprecation warning during some
inference tests. **Do not promise identical results across untested dependency or
platform combinations.**

### 9. Why is the report score higher than the highest site score?

`outputs/evaluation_report.txt` is for the named `Extreme Stress` preset, not a row
from the site CSV: it reports risk **87.86** and action priority **67.80**. The
highest saved site is Sfax Industrial in CSV data row 5 at risk **86.46** and action
priority **65.31**. **Do not mix scenario outputs into site KPIs.**

### 10. Do rule strengths or fuzzy tiers represent probability/confidence?

No. The report’s R1–R5 strength **0.778** values are fuzzy activation strengths,
while the Low/Moderate/High audit counts in `BI_SUMMARY.md` are derived from the
largest configured membership for each saved score; neither is calibrated
probability. **Do not call them confidence, probability, or hard risk classes.**

## 5. PR and merge readiness packet

### Branch and commit message

Verified branch state: `feature/bi-gui-polish` currently points to merge commit
`5948630` (`Merge pull request #1 from Nadine155/feature/fuzzy-engine-quality`),
the same commit as `main`; `git log main..HEAD` is empty. Therefore, there are no
branch-only commit messages yet.

**Proposed exact commit message for the current BI/GUI handoff changes** (not an
existing commit):

```text
Polish BI visuals and add defense handoff

Improve chart readability and DPI, harden GUI feedback and scrolling,
align setup documentation, and add audited BI and defense notes.
```

### Concise PR description

**Title:** Polish BI visuals and prepare defense handoff

**Description:** Improve presentation of site heat and season distributions and the
GUI score chart; add clearer GUI status, scrolling, and screen-aware sizing; align
README setup/output guidance; pin the current runtime dependencies; and add
`BI_SUMMARY.md` plus this defense/handoff guide. Site-score data and engine outputs
were reconciled before documenting KPI callouts.

**Files in scope:** `app.py`, `prepare_data.py`, `README.md`, `requirements.txt`,
`BI_SUMMARY.md`, `DEFENSE_NOTES.md`, and the regenerated
`outputs/heat_levels_bar.png`, `outputs/seasons_pie.png`, and
`outputs/gui_evaluation.png`.

**Verification:** 11/11 existing unittests pass; `import app, fuzzy_engine` succeeds;
Tkinter smoke check initializes the GUI, loads `Extreme Stress`, handles empty
selection and canceled report export, and confirms all expected outputs are
non-empty; `pip check` reports no broken requirements. The same test run logs
scikit-fuzzy/NumPy deprecation warnings.

**Deferred backend coordination:** no reproducible scoring mismatch was found.
Keep the distinction between continuous scores and audit-derived dominant
membership tiers explicit. The upstream scikit-fuzzy/NumPy deprecation warning and
any future domain calibration or persisted tier requirement should be coordinated
with the engine owner; no protected engine/config/test files were changed here.

### Final Go / No-Go checklist

- [x] Pass A BI audit reconciles all eight saved site rows; Extreme Stress report
      matches a fresh export.
- [x] Protected files remain untouched: `fuzzy_engine.py`,
      `config/fuzzy_config.json`, `tests/test_validation.py`.
- [x] 11/11 tests, imports, GUI smoke checks, and output-file checks pass.
- [x] Defense script uses exact dropdown labels, scenario name, site rows, and
      verified output values.
- [ ] Commit the current worktree with the proposed message and verify the resulting
      branch diff against `main`.
- [ ] Open the BI/GUI PR and request the binome’s review of the handoff boundary and
      deferred dependency warning.
- [ ] Confirm the defense machine has the pinned environment, Windows Tkinter,
      selected `.venv` interpreter, and the static-image/report backup ready.
- [ ] Rehearse the two-minute timing once on the target display; verify the dropdown
      choices and visible status text at presentation resolution.

**Go / No-Go:** **No-Go for merge at this moment** because the branch currently has
no branch-only commit or PR for these worktree changes. **Go for commit and PR
creation** once the checklist’s pending items are completed; merge after review and
the target-machine rehearsal.
