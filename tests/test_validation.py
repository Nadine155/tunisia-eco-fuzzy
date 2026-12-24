import math
from copy import deepcopy

import pandas as pd

from fuzzy_engine import (
    analyze_sensitivity,
    build_fuzzy_system,
    evaluate_dataframe,
    evaluate_site,
    get_demo_scenarios,
    get_rule_activations,
    load_config,
    validate_config,
    validate_inputs,
)


def assert_value_error(call, expected_text):
    try:
        call()
        raise AssertionError(f"Expected ValueError containing: {expected_text}")
    except ValueError as exc:
        assert expected_text in str(exc)

cfg = load_config("config/fuzzy_config.json")
valid = {name: 50.0 for name in cfg["inputs"]}

cleaned = validate_inputs(valid, cfg["inputs"])
assert len(cleaned) == len(cfg["inputs"])

assert validate_config(cfg) is True

for name in cfg["inputs"]:
    bad_missing = dict(valid)
    del bad_missing[name]
    assert_value_error(
        lambda bad_missing=bad_missing, name=name:
        validate_inputs(bad_missing, cfg["inputs"]),
        f"Missing input value for '{name}'",
    )

for bad_value in (math.inf, -math.inf, "not-a-number", None, True, False):
    invalid = dict(valid)
    invalid["heat_stress"] = bad_value
    assert_value_error(
        lambda invalid=invalid:
        validate_inputs(invalid, cfg["inputs"]),
        "between 0 and 100",
    )

bad_high = dict(valid)
bad_high["heat_stress"] = 150
assert_value_error(
    lambda: validate_inputs(bad_high, cfg["inputs"]),
    "between 0 and 100",
)

bad_low = dict(valid)
bad_low["water_salinity"] = -5
assert_value_error(
    lambda: validate_inputs(bad_low, cfg["inputs"]),
    "between 0 and 100",
)

bad_nan = dict(valid)
bad_nan["soil_moisture"] = math.nan
assert_value_error(
    lambda: validate_inputs(bad_nan, cfg["inputs"]),
    "between 0 and 100",
)

# Numeric strings are accepted and normalized to floats.
string_values = {name: "50" for name in cfg["inputs"]}
clean_string_values = validate_inputs(string_values, cfg["inputs"])
assert all(isinstance(value, float) for value in clean_string_values.values())

# Every input must accept both boundary values and the midpoint.
for name in cfg["inputs"]:
    for boundary in (0.0, 50.0, 100.0):
        boundary_values = dict(valid)
        boundary_values[name] = boundary
        cleaned_boundary = validate_inputs(boundary_values, cfg["inputs"])
        assert cleaned_boundary[name] == boundary

# Configuration mutations should fail with clear diagnostics.
missing_key_cfg = deepcopy(cfg)
del missing_key_cfg["inference"]
assert_value_error(
    lambda: validate_config(missing_key_cfg),
    "Missing configuration key",
)

invalid_universe_cfg = deepcopy(cfg)
invalid_universe_cfg["inference"]["step"] = 0
assert_value_error(
    lambda: validate_config(invalid_universe_cfg),
    "Universe step",
)

invalid_membership_cfg = deepcopy(cfg)
invalid_membership_cfg["input_sets"]["low"] = [45, 0, 100]
assert_value_error(
    lambda: validate_config(invalid_membership_cfg),
    "membership set points",
)

unknown_rule_cfg = deepcopy(cfg)
unknown_rule_cfg["rule_presets"][0]["when"]["unknown_variable"] = "high"
assert_value_error(
    lambda: validate_config(unknown_rule_cfg),
    "unknown input 'unknown_variable'",
)

duplicate_rule_cfg = deepcopy(cfg)
duplicate_rule_cfg["rule_presets"][1] = deepcopy(duplicate_rule_cfg["rule_presets"][0])
assert_value_error(
    lambda: validate_config(duplicate_rule_cfg),
    "duplicates an earlier fuzzy rule",
)

# Core inference must be deterministic and keep both outputs in range.
antecedents, consequents, system = build_fuzzy_system(cfg)

scenarios = (
    "healthy",
    "mixed",
    "stressed",
)

scenario_values = {
    "healthy": {name: 10.0 for name in cfg["inputs"]},
    "mixed": {name: 50.0 for name in cfg["inputs"]},
    "stressed": {name: 90.0 for name in cfg["inputs"]},
}

for scenario in scenarios:
    values = scenario_values[scenario]
    first = evaluate_site(values, cfg, antecedents, consequents, system)
    second = evaluate_site(values, cfg, antecedents, consequents, system)

    assert first == second, f"Inference is not deterministic for {scenario}"
    assert all(0.0 <= output <= 100.0 for output in first)

healthy_risk, healthy_action = evaluate_site(
    scenario_values["healthy"], cfg, antecedents, consequents, system
)
stressed_risk, stressed_action = evaluate_site(
    scenario_values["stressed"], cfg, antecedents, consequents, system
)
assert stressed_risk > healthy_risk
assert stressed_action > healthy_action

# Rule explanations must be ordered by activation and contain valid rule metadata.
stressed_activations = get_rule_activations(
    scenario_values["stressed"], cfg, antecedents, limit=5
)
assert 0 < len(stressed_activations) <= 5
assert all(
    stressed_activations[index]["activation"]
    >= stressed_activations[index + 1]["activation"]
    for index in range(len(stressed_activations) - 1)
)
assert all(0.0 < item["activation"] <= 1.0 for item in stressed_activations)
assert all(item["rule_number"] in range(1, len(cfg["rule_presets"]) + 1)
           for item in stressed_activations)

# Demo scenarios must be complete, valid, and reproducible.
scenarios = get_demo_scenarios(cfg)
expected_scenarios = {
    "Healthy Environment",
    "Moderate Conditions",
    "Drought & Fire Crisis",
    "Coastal Pollution",
    "Industrial Stress",
    "Extreme Stress",
}
assert set(scenarios) == expected_scenarios
for name, values in scenarios.items():
    assert set(values) == set(cfg["inputs"]), f"Incomplete scenario: {name}"
    cleaned = validate_inputs(values, cfg["inputs"])
    assert cleaned == values

healthy_scores = evaluate_site(
    scenarios["Healthy Environment"],
    cfg,
    antecedents,
    consequents,
    system,
)
extreme_scores = evaluate_site(
    scenarios["Extreme Stress"],
    cfg,
    antecedents,
    consequents,
    system,
)
assert extreme_scores[0] > healthy_scores[0]
assert extreme_scores[1] > healthy_scores[1]

# Sensitivity analysis must remain bounded and include real input directions.
sensitivity = analyze_sensitivity(
    scenario_values["mixed"],
    cfg,
    antecedents,
    consequents,
    system,
)
assert sensitivity["base_risk"] == 50.0
assert len(sensitivity["changes"]) == 20
assert all(0.0 <= item["candidate_value"] <= 100.0
           for item in sensitivity["changes"])
assert all(-100.0 <= item["risk_delta"] <= 100.0
           for item in sensitivity["changes"])
assert all(-100.0 <= item["action_delta"] <= 100.0
           for item in sensitivity["changes"])

assert_value_error(
    lambda: analyze_sensitivity(
        scenario_values["mixed"],
        cfg,
        antecedents,
        consequents,
        system,
        delta=0,
    ),
    "Sensitivity delta",
)

# Batch evaluation must preserve data and add two rounded score columns.
batch = pd.DataFrame(
    [
        {"region": "Healthy Test", **scenario_values["healthy"]},
        {"region": "Stressed Test", **scenario_values["stressed"]},
    ]
)
scored = evaluate_dataframe(
    batch, cfg, antecedents, consequents, system
)
assert len(scored) == 2
assert "ecological_risk" in scored.columns
assert "recommended_action" in scored.columns
assert scored["recommended_action"].tolist()[1] > scored["recommended_action"].tolist()[0]
assert scored["ecological_risk"].between(0.0, 100.0).all()
assert scored["recommended_action"].between(0.0, 100.0).all()

# A bad row must identify its CSV location and site name.
bad_batch = pd.DataFrame(
    [
        {"region": "Invalid Test", **scenario_values["healthy"], "heat_stress": 150}
    ]
)
assert_value_error(
    lambda: evaluate_dataframe(
        bad_batch, cfg, antecedents, consequents, system
    ),
    "Invalid Test",
)

print("All validation tests passed!")
