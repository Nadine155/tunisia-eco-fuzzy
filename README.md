# Tunisia Ecological Risk DSS

An offline Python decision-support system for assessing ecological risk at Tunisian environmental sites.
It combines pandas preprocessing, a Mamdani fuzzy-inference system, Tkinter interaction, Matplotlib
visualizations, rule explanations, sensitivity analysis, and evaluation report export.

## System architecture

- `prepare_data.py` cleans the raw site data and creates descriptive charts.
- `config/fuzzy_config.json` stores inputs, membership functions, rules, universe settings, and inference parameters.
- `fuzzy_engine.py` validates configuration and inputs, builds the scikit-fuzzy system, scores sites,
  explains activated rules, analyzes sensitivity, and exports evaluation reports.
- `app.py` provides the interactive Tkinter interface.
- `tests/test_validation.py` validates configuration, input boundaries, inference, scenarios, batch data,
  report export, and real Tunisian site results.

## Environmental inputs

The system accepts 10 values between 0 and 100:

1. Air pollution AQI
2. Water salinity
3. Soil moisture
4. Soil erosion
5. Vegetation cover
6. Biodiversity index
7. Heat stress
8. Coastal runoff
9. Groundwater depletion
10. Fire hazard

For each input, the fuzzy model uses `low`, `medium`, and `high` triangular membership sets.
Input and output values are normalized, unitless 0–100 index scores, not physical measurements.

## Outputs

- **Ecological risk:** `low`, `moderate`, or `high`
- **Recommended action:** `monitor`, `targeted conservation`, or `emergency intervention`

The scores are continuous centroid outputs; the membership labels are fuzzy sets rather than
hard, mutually exclusive score bands.

The current inference settings use:

- Mamdani implication and aggregation
- `AND` composition for two-condition rules
- A 0–100 universe with a step of 1
- Centroid defuzzification
- 30 configurable Mamdani rule presets

## Windows setup

Run these commands from the project directory (Python 3.14.4 was used for the current
validation):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Tkinter is part of the Windows Python installation and is not installed from pip.
The pinned environment runs on Python 3.14.4; scikit-fuzzy currently emits a NumPy
deprecation warning during some tests, but the test suite passes. The application is
designed to operate offline after installation.

## Complete workflow

Run each command in the activated virtual environment:

```powershell
python prepare_data.py
python fuzzy_engine.py
python -m unittest discover -s tests -p "test_*.py" -v
python app.py
```

The original validation module command is also supported:

```powershell
python -m tests.test_validation
```

## GUI features

- Select prepared Tunisian sites or adjust all 10 sliders manually
- Load healthy, moderate, drought/fire, coastal, industrial, or extreme stress scenarios
- Evaluate ecological risk and recommended action
- View integrated ecological-risk and action membership charts
- Inspect the strongest activated fuzzy rules
- Display ±10-point sensitivity effects
- Export a text evaluation report

## Generated files

- `outputs/clean_tunisia_sites.csv`: cleaned and deduplicated site data
- `outputs/scored_tunisia_sites.csv`: site data with risk and action scores
- `outputs/heat_levels_bar.png`: site heat-level comparison
- `outputs/seasons_pie.png`: seasonal record distribution
- `outputs/gui_evaluation.png`: latest GUI evaluation chart
- `outputs/evaluation_report.txt`: default location for the optional user-exported text report

The preprocessing charts are exported at 300 DPI; the GUI evaluation chart is exported at
250 DPI for presentation use.

## Validation

The tests cover:

- Missing and invalid configuration
- Invalid membership shapes
- Unknown inputs and rule terms
- Duplicate rules
- Missing, non-numeric, boolean, NaN, and infinite inputs
- Input boundaries 0, 50, and 100
- Deterministic inference
- Output ranges
- Batch scoring and invalid-row diagnostics
- Activated rules
- Demo scenarios
- Sensitivity analysis
- Evaluation report export
- Real Tunisian site risk tiers

## Limitations

- The rulebase is expert-style and may require calibration from environmental specialists.
- The 0–100 inputs are normalized categories rather than universally measured scientific indices.
- The dataset is a small demonstration dataset, not an operational environmental database.
- The model does not include temporal trends or geographic spatial dependencies.
