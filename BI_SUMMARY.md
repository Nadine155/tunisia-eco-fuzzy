# BI, Visualization, and GUI Audit

Audit basis: repository data and reports in this worktree on 2026-12-30. Scores below
are the values currently stored in the repository; derived percentages and aggregates
are computed from those rows.

## 1. Executive KPI table

| KPI | Result | Unit / definition | Source |
|---|---:|---|---|
| Raw source rows | 9 | Site records before preparation | [`data/tunisia_eco_sites.csv`](data/tunisia_eco_sites.csv) |
| Duplicate source rows removed | 1 | Duplicate `(site_id, region, season)` key; 11.11% of raw rows | [`prepare_data.py`](prepare_data.py) |
| Prepared / scored sites | 8 | Unique site records; 100% of analysis base | [`outputs/clean_tunisia_sites.csv`](outputs/clean_tunisia_sites.csv), [`outputs/scored_tunisia_sites.csv`](outputs/scored_tunisia_sites.csv) |
| Raw missing values | 1 | `soil_moisture` at Tozeur Oasis | [`data/tunisia_eco_sites.csv`](data/tunisia_eco_sites.csv) |
| Prepared / scored missing values | 0 / 0 | All columns; the missing input is mean-imputed | [`outputs/clean_tunisia_sites.csv`](outputs/clean_tunisia_sites.csv), [`outputs/scored_tunisia_sites.csv`](outputs/scored_tunisia_sites.csv) |
| Sites in heat-stress category | Low 2 (25.00%); Medium 1 (12.50%); High 5 (62.50%) | Counts / share of 8 sites; `pd.cut` edges 0, 40, 70, 100 (`include_lowest=True`) | [`outputs/clean_tunisia_sites.csv`](outputs/clean_tunisia_sites.csv) |
| Season distribution | Ete 5 (62.50%); Printemps 2 (25.00%); Automne 1 (12.50%) | Count / share of 8 sites | [`outputs/scored_tunisia_sites.csv`](outputs/scored_tunisia_sites.csv) |
| Ecological risk tier by dominant fuzzy membership | Low 1 (12.50%); Moderate 6 (75.00%); High 1 (12.50%) | Count / share; assigned to the configured risk term with greatest membership, not a stored hard tier | [`outputs/scored_tunisia_sites.csv`](outputs/scored_tunisia_sites.csv), [`config/fuzzy_config.json`](config/fuzzy_config.json) |
| Ecological risk score | Min 23.01; median 57.20; mean 53.39; max 86.46 | Normalized, unitless 0–100 score points | [`outputs/scored_tunisia_sites.csv`](outputs/scored_tunisia_sites.csv) |
| Recommended action priority | Min 24.62; median 40.28; mean 44.97; max 65.31 | Normalized, unitless 0–100 score points | [`outputs/scored_tunisia_sites.csv`](outputs/scored_tunisia_sites.csv) |
| Highest-risk site | Sfax Industrial — 86.46 risk; 65.31 action priority | Score points | [`outputs/scored_tunisia_sites.csv`](outputs/scored_tunisia_sites.csv) |
| Lowest-risk site | Ichkeul Wetland — 23.01 risk; 24.62 action priority | Score points | [`outputs/scored_tunisia_sites.csv`](outputs/scored_tunisia_sites.csv) |
| Recalculation difference | 0.00 max absolute difference for both outputs | Fresh engine evaluation versus saved CSV, keyed by region | [`fuzzy_engine.py`](fuzzy_engine.py), [`outputs/scored_tunisia_sites.csv`](outputs/scored_tunisia_sites.csv) |

Risk score summary values use the eight saved scores: 23.01, 36.66, 45.99, 57.06,
57.34, 60.18, 60.39, and 86.46. Action priority summary values use the matching
`recommended_action` column. Displayed summary statistics are rounded to two decimals;
tiers and percentages use exact stored scores. For the tier calculation, configured
triangles are Low `[0, 0, 35]`, Moderate `[25, 50, 75]`, and High `[65, 100, 100]`;
none of the eight scores is tied for greatest membership.

## 2. Regional and seasonal risk breakdown

There is one unique prepared record per region, so the regional breakdown is the
site-level listing (not a multi-record regional average).

| Region | Season | Ecological risk | Action priority |
|---|---|---:|---:|
| Ichkeul Wetland | Printemps | 23.01 | 24.62 |
| Cap Bon | Printemps | 36.66 | 39.22 |
| Bizerte Lagoon | Automne | 45.99 | 39.63 |
| Kasserine Steppe | Ete | 57.06 | 54.22 |
| Djerba Coast | Ete | 57.34 | 38.40 |
| Tozeur Oasis | Ete | 60.18 | 57.43 |
| Sousse Coast | Ete | 60.39 | 40.92 |
| Sfax Industrial | Ete | 86.46 | 65.31 |

| Season | Sites | Ecological risk mean | Risk range | Action priority mean |
|---|---:|---:|---:|---:|
| Automne | 1 | 45.990 | 45.99–45.99 | 39.630 |
| Ete | 5 | 64.286 | 57.06–86.46 | 51.256 |
| Printemps | 2 | 29.835 | 23.01–36.66 | 31.920 |

Season shares are Ete 62.50%, Printemps 25.00%, and Automne 12.50%. The source's
English season names are normalized to `Ete`, `Printemps`, and `Automne` by
`prepare_data.py`.

## 3. Cross-file reconciliation log

| Item checked | Finding |
|---|---|
| Raw → prepared record count | Matched: 9 raw rows become 8 rows after dropping the repeated Sfax key. |
| Missing input handling | Matched: raw Tozeur `soil_moisture` is null; preprocessing imputes the mean of the deduplicated valid observations (44.7142857), and the prepared/scored files have no nulls. |
| Prepared → scored site rows | Matched: the same 8 unique sites and input values appear in both files. No malformed keys, out-of-range input values, or duplicate keys remain. |
| Saved risk and action scores | Matched: recomputing all rows from the prepared CSV using the configured engine gives exact saved values (maximum absolute difference 0.00 for each output). |
| Risk tiers | The scored CSV contains continuous scores, not an ecological-tier column. Counts above are an explicit audit classification by maximum membership in the configured Low/Moderate/High risk sets. They are not hard score cutoffs or a CSV field. |
| [`outputs/evaluation_report.txt`](outputs/evaluation_report.txt) scores | Matched to an independent engine-generated export for its declared `Extreme Stress` scenario: ecological risk 87.86/100 and action priority 67.80/100. These are scenario results, not a site row in the scored CSV, so they are not a site-score mismatch. |
| Evaluation-report action label and rules | Matched: 67.80 falls in the GUI's Targeted Conservation action range; the listed R1–R5 activations and 0.778 strengths match a fresh engine-generated report for that same scenario. |
| Evaluation-report units | `/100` is present for both outputs. Input values are printed without an explicit unit; README now clarifies that all model values are normalized, unitless index scores. |
| README model facts | The 10 inputs, 30 configured rule presets, 0–100 universe, unit step, and centroid setting agree with the engine/configuration; these implementation facts are not independently encoded in the scored CSV. |
| README real-site validation claim | The protected test's stated Ichkeul (<30), Sfax (>80), and Bizerte (40–60) risk expectations match their saved scores: 23.01, 86.46, and 45.99. |
| README data/output paths | Corrected the report destination to `outputs/evaluation_report.txt`, which is the GUI's default save directory. Data and chart filenames agree with the scripts. |
| Protected engine findings | No reproducible engine defect or saved-score mismatch was found in this audit. The lack of a persisted risk-tier column is documented above as a reporting/interpretation constraint, not an engine bug. No protected file was modified. |

## 4. Visualization audit and changes

| Chart | Before | After / consistency |
|---|---|---|
| [`outputs/heat_levels_bar.png`](outputs/heat_levels_bar.png) | 640×480 at about 100 DPI; generic title, raw column name on x-axis, no count-axis label or count labels. | Explicit title/context, normalized-index band description, category counts, colorblind-conscious blue/orange/vermillion palette, projector-sized text; 300 DPI and tight bounding box. Counts are 2/1/5 and match the prepared CSV. |
| [`outputs/seasons_pie.png`](outputs/seasons_pie.png) | 640×480 at about 100 DPI; malformed literal percentage text (`%1.1f%%`) and no record counts. | Correct percentages, each season's count in its outside label, total and context subtitle, high-contrast palette and spacing; 300 DPI and tight bounding box. Shares match counts 5/2/1. |
| [`outputs/gui_evaluation.png`](outputs/gui_evaluation.png) | Previous render was 900×720 at about 150 DPI; fuzzy-term names used underscores and score markers had no legend labels or axis units. | Readable term labels, explicit score markers and axes, membership-degree y-axis, consistent colorblind-conscious colors, grid and spacing; app exports at 250 DPI with tight bounds. Current render is the `Extreme Stress` scenario and matches the evaluation report's 87.86 / 67.80 scores. |

Generation paths: the two descriptive charts are created in `prepare_data.py`;
`EcoFuzzyGUI.evaluate` in `app.py` creates the GUI chart. The engine provides the
membership terms and score values used by that GUI chart; it does not generate these
PNG files. The chart filenames remain compatible with this README and the app.

## 5. GUI audit and live-demo hardening

- Window size is selected from screen dimensions, bounded by the previous 1280×900
  maximum, with a matching minimum size so the requested minimum does not exceed the
  selected geometry.
- Long activated-rule and sensitivity text now has vertical scrollbars. Plot legends
  and control labels are clearer; plot exports are high-DPI.
- Empty and invalid site selections and unknown scenario names produce status text
  rather than an uncaught callback failure. Loading a preset clears the prepared-site
  selection so the current scenario is unambiguous.
- Input edits, evaluation completion/failure, scenario/site loading, export
  cancellation, export completion, and export failure have visible status feedback.
  Successful report export no longer blocks the demo with a modal dialog; errors
  remain explicit.
- Existing scenario buttons, engine calls, activated-rule explanation, sensitivity
  analysis, and report-export flow remain connected.

## 6. Reproducibility and protected-file notes

- Added `requirements.txt` with exact versions observed in the working `.venv`:
  matplotlib 3.11.2, networkx 3.7, numpy 2.5.5, pandas 3.1.2,
  scikit-fuzzy 0.5.0, and scipy 1.18.1.
- The audited runtime is Python 3.14.4 on Windows. Tkinter is supplied by the
  Windows Python installation and is intentionally not a pip dependency. The
  existing suite passes; scikit-fuzzy emits a NumPy deprecation warning during
  inference tests, which is upstream of the files in this BI/UI scope.
- The Pylance workspace-default import scan reported numpy, pandas, matplotlib,
  and skfuzzy unresolved, while the explicit `.venv` package inventory found each
  installed. Select this repository's `.venv` interpreter in VS Code if those editor
  diagnostics appear.
- `fuzzy_engine.py`, `config/fuzzy_config.json`, and `tests/test_validation.py` were
  inspected for cross-checks but not edited. No protected-engine follow-up is
  currently evidenced by this audit.
