import json
import math
from pathlib import Path
import numpy as np
import pandas as pd
import skfuzzy as fuzz
from skfuzzy import control as ctrl


def validate_config(cfg):
    required_keys = {"project_name", "inference", "inputs", "outputs", "input_sets", "rule_presets"}
    missing = sorted(required_keys - set(cfg))
    if missing:
        raise ValueError("Missing configuration key(s): " + ", ".join(missing))

    inputs = cfg["inputs"]
    if not isinstance(inputs, list) or len(inputs) < 10:
        raise ValueError("Configuration must define at least 10 input variables.")
    if len(set(inputs)) != len(inputs):
        raise ValueError("Input variable names must be unique.")

    inference = cfg["inference"]
    required_inference = {"method", "defuzzify", "universe_min", "universe_max", "step"}
    missing_inference = sorted(required_inference - set(inference))
    if missing_inference:
        raise ValueError("Missing inference setting(s): " + ", ".join(missing_inference))

    u_min = float(inference["universe_min"])
    u_max = float(inference["universe_max"])
    step = float(inference["step"])
    if not all(math.isfinite(v) for v in (u_min, u_max, step)):
        raise ValueError("Universe bounds and step must be finite numbers.")
    if u_min >= u_max:
        raise ValueError("Universe minimum must be smaller than universe maximum.")
    if step <= 0:
        raise ValueError("Universe step must be greater than zero.")

    if not cfg["rule_presets"]:
        raise ValueError("Configuration must define at least one fuzzy rule.")
    if len(cfg["rule_presets"]) < 30:
        raise ValueError("Configuration must define at least 30 fuzzy rules.")

    input_terms = set(cfg["input_sets"])
    if not input_terms:
        raise ValueError("Configuration must define input membership terms.")

    output_names = set(cfg["outputs"])
    if not {"ecological_risk", "recommended_action"}.issubset(output_names):
        raise ValueError("Configuration must define ecological_risk and recommended_action outputs.")

    output_terms = set()
    for name, sets in cfg["outputs"].items():
        if not isinstance(sets, dict) or not sets:
            raise ValueError(f"Output '{name}' must contain membership sets.")
        output_terms.update(sets)

    membership_sets = [(f"input '{name}'", sets) for name, sets in cfg["input_sets"].items()]
    for output_name, sets in cfg["outputs"].items():
        membership_sets.extend((f"output '{output_name}.{name}'", set_points)
                               for name, set_points in sets.items())
    for label, points in membership_sets:
        if not isinstance(points, list) or len(points) != 3:
            raise ValueError(f"{label} membership set must contain exactly 3 points.")
        if not all(isinstance(point, (int, float)) and math.isfinite(float(point))
                   for point in points):
            raise ValueError(f"{label} membership set points must be finite numbers.")
        if not (points[0] <= points[1] <= points[2]):
            raise ValueError(
                f"{label} membership set points must be ordered from low to high."
            )

    valid_output_terms = {}
    for output_name, sets in cfg["outputs"].items():
        valid_output_terms[output_name] = set(sets)

    seen_rules = set()
    for index, rule in enumerate(cfg["rule_presets"], start=1):
        if not isinstance(rule, dict) or "when" not in rule:
            raise ValueError(f"Rule {index} must contain a 'when' condition.")
        if "risk" not in rule or "action" not in rule:
            raise ValueError(f"Rule {index} must define 'risk' and 'action' outputs.")

        if not isinstance(rule["when"], dict) or not rule["when"]:
            raise ValueError(f"Rule {index} must contain at least one input condition.")

        normalized_conditions = []
        for name, term in rule["when"].items():
            if name not in inputs:
                raise ValueError(f"Rule {index} references unknown input '{name}'.")
            if term not in input_terms:
                raise ValueError(
                    f"Rule {index} references unknown term '{term}' for input '{name}'."
                )
            normalized_conditions.append((name, term))

        if rule["risk"] not in valid_output_terms["ecological_risk"]:
            raise ValueError(
                f"Rule {index} references unknown ecological_risk term '{rule['risk']}'."
            )
        if rule["action"] not in valid_output_terms["recommended_action"]:
            raise ValueError(
                f"Rule {index} references unknown recommended_action term '{rule['action']}'."
            )

        normalized_rule = (
            tuple(sorted(normalized_conditions)),
            rule["risk"],
            rule["action"],
        )
        if normalized_rule in seen_rules:
            raise ValueError(f"Rule {index} duplicates an earlier fuzzy rule.")
        seen_rules.add(normalized_rule)

    return True


def load_config(path="config/fuzzy_config.json"):
    with open(path, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    validate_config(cfg)
    return cfg


def validate_inputs(values, input_names):
    if not isinstance(values, dict):
        raise ValueError("Input values must be provided as a dictionary.")
    cleaned = {}
    for name in input_names:
        if name not in values:
            raise ValueError(f"Missing input value for '{name}'.")
        if isinstance(values[name], bool):
            raise ValueError(f"'{name}' must be a number between 0 and 100.")
        try:
            val = float(values[name])
        except (TypeError, ValueError):
            raise ValueError(f"'{name}' must be a number between 0 and 100.")
        if not math.isfinite(val) or not (0.0 <= val <= 100.0):
            raise ValueError(f"'{name}' must be a number between 0 and 100.")
        cleaned[name] = val
    return cleaned


def build_fuzzy_system(cfg):
    validate_config(cfg)
    u_min = cfg["inference"]["universe_min"]
    u_max = cfg["inference"]["universe_max"]
    step = cfg["inference"]["step"]
    universe = np.arange(u_min, u_max + step, step)

    antecedents = {}
    for name in cfg["inputs"]:
        ant = ctrl.Antecedent(universe, name)
        for label, pts in cfg["input_sets"].items():
            ant[label] = fuzz.trimf(ant.universe, pts)
        antecedents[name] = ant

    consequents = {}
    for out_name, sets in cfg["outputs"].items():
        cons = ctrl.Consequent(universe, out_name, defuzzify_method=cfg["inference"]["defuzzify"])
        for label, pts in sets.items():
            cons[label] = fuzz.trimf(cons.universe, pts)
        consequents[out_name] = cons

    rules = []
    for item in cfg["rule_presets"]:
        cond = None
        for var_name, term in item["when"].items():
            expr = antecedents[var_name][term]
            cond = expr if cond is None else (cond & expr)
        rules.append(ctrl.Rule(cond, consequents["ecological_risk"][item["risk"]]))
        rules.append(ctrl.Rule(cond, consequents["recommended_action"][item["action"]]))

    system = ctrl.ControlSystem(rules)
    return antecedents, consequents, system

def evaluate_site(values, cfg, antecedents, consequents, system):
    clean_vals = validate_inputs(values, cfg["inputs"])
    sim = ctrl.ControlSystemSimulation(system)
    for k, v in clean_vals.items():
        sim.input[k] = v
    sim.compute()
    risk = float(sim.output["ecological_risk"])
    action = float(sim.output["recommended_action"])
    if not math.isfinite(risk) or not math.isfinite(action):
        raise ValueError("Fuzzy inference produced a non-finite output.")
    if not (0.0 <= risk <= 100.0 and 0.0 <= action <= 100.0):
        raise ValueError("Fuzzy inference produced an output outside 0 to 100.")
    return risk, action


def get_rule_activations(values, cfg, antecedents, limit=5):
    clean_vals = validate_inputs(values, cfg["inputs"])
    activations = []

    for index, rule in enumerate(cfg["rule_presets"], start=1):
        memberships = []
        for name, term_name in rule["when"].items():
            membership = float(
                fuzz.interp_membership(
                    antecedents[name].universe,
                    antecedents[name][term_name].mf,
                    clean_vals[name],
                )
            )
            memberships.append((name, term_name, membership))

        activation = min(item[2] for item in memberships)
        if activation > 0:
            activations.append(
                {
                    "rule_number": index,
                    "activation": activation,
                    "conditions": memberships,
                    "risk": rule["risk"],
                    "action": rule["action"],
                }
            )

    activations.sort(
        key=lambda item: (-item["activation"], item["rule_number"])
    )
    return activations[:limit]


def export_evaluation_report(
    path,
    values,
    cfg,
    antecedents,
    consequents,
    system,
    site_name="Custom Environmental Scenario",
):
    cleaned = validate_inputs(values, cfg["inputs"])
    risk, action = evaluate_site(
        cleaned, cfg, antecedents, consequents, system
    )
    activations = get_rule_activations(
        cleaned, cfg, antecedents, limit=5
    )

    if action < 40:
        action_text = "Monitor"
    elif action < 70:
        action_text = "Targeted Conservation"
    else:
        action_text = "Emergency Intervention"

    lines = [
        "Tunisia Ecological Risk DSS - Evaluation Report",
        "=" * 48,
        f"Site/scenario: {site_name}",
        f"Ecological risk: {risk:.2f}/100",
        f"Recommended action: {action:.2f}/100 ({action_text})",
        "",
        "Input values:",
    ]
    for name in cfg["inputs"]:
        lines.append(f"- {name}: {cleaned[name]:.2f}")

    lines.extend(["", "Strongest activated rules:"])
    if activations:
        for item in activations:
            conditions = " AND ".join(
                f"{name}={term}"
                for name, term, _ in item["conditions"]
            )
            lines.append(
                f"- R{item['rule_number']} (strength={item['activation']:.3f}): "
                f"{conditions} -> risk={item['risk']}, action={item['action']}"
            )
    else:
        lines.append("- No rule was activated.")

    report_path = Path(path)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report_path


def analyze_sensitivity(values, cfg, antecedents, consequents, system, delta=10.0):
    clean_vals = validate_inputs(values, cfg["inputs"])
    if isinstance(delta, bool):
        raise ValueError("Sensitivity delta must be greater than zero.")
    try:
        delta = float(delta)
    except (TypeError, ValueError):
        raise ValueError("Sensitivity delta must be greater than zero.")
    if not math.isfinite(delta) or delta <= 0:
        raise ValueError("Sensitivity delta must be greater than zero.")

    base_risk, base_action = evaluate_site(
        clean_vals, cfg, antecedents, consequents, system
    )
    results = []

    for name in cfg["inputs"]:
        for direction in ("increase", "decrease"):
            changed = dict(clean_vals)
            candidate = clean_vals[name] + delta if direction == "increase" else clean_vals[name] - delta
            if candidate < 0.0 or candidate > 100.0:
                continue
            changed[name] = candidate
            risk, action = evaluate_site(
                changed, cfg, antecedents, consequents, system
            )
            results.append(
                {
                    "input": name,
                    "direction": direction,
                    "candidate_value": candidate,
                    "risk_delta": risk - base_risk,
                    "action_delta": action - base_action,
                }
            )

    return {
        "base_risk": base_risk,
        "base_action": base_action,
        "changes": results,
    }


def get_demo_scenarios(cfg):
    validate_config(cfg)
    input_names = cfg["inputs"]
    protective_inputs = {
        "soil_moisture",
        "vegetation_cover",
        "biodiversity_index",
    }

    healthy = {}
    stressed = {}
    moderate = {}
    drought = {}
    coastal = {}
    industrial = {}

    for name in input_names:
        moderate[name] = 50.0
        if name in protective_inputs:
            healthy[name] = 90.0
            stressed[name] = 10.0
        else:
            healthy[name] = 10.0
            stressed[name] = 90.0

    drought.update(stressed)
    drought.update(
        {
            "soil_moisture": 10.0,
            "heat_stress": 95.0,
            "fire_hazard": 95.0,
            "groundwater_depletion": 95.0,
            "vegetation_cover": 15.0,
            "biodiversity_index": 20.0,
        }
    )

    coastal.update(moderate)
    coastal.update(
        {
            "water_salinity": 90.0,
            "coastal_runoff": 95.0,
            "groundwater_depletion": 85.0,
            "biodiversity_index": 20.0,
            "vegetation_cover": 25.0,
        }
    )

    industrial.update(moderate)
    industrial.update(
        {
            "air_pollution_aqi": 95.0,
            "heat_stress": 90.0,
            "soil_erosion": 85.0,
            "vegetation_cover": 20.0,
            "biodiversity_index": 25.0,
        }
    )

    scenarios = {
        "Healthy Environment": healthy,
        "Moderate Conditions": moderate,
        "Drought & Fire Crisis": drought,
        "Coastal Pollution": coastal,
        "Industrial Stress": industrial,
        "Extreme Stress": stressed,
    }
    for name, values in scenarios.items():
        scenarios[name] = validate_inputs(values, input_names)
    return scenarios


def evaluate_dataframe(df, cfg, antecedents, consequents, system):
    if df is None:
        raise ValueError("No site data was provided.")

    risks = []
    actions = []
    for row_number, (_, row) in enumerate(df.iterrows(), start=2):
        try:
            risk, action = evaluate_site(
                row.to_dict(), cfg, antecedents, consequents, system
            )
        except (KeyError, ValueError, TypeError) as exc:
            site_name = row["region"] if "region" in row else f"row {row_number}"
            raise ValueError(
                f"Could not evaluate site '{site_name}' (CSV row {row_number}): {exc}"
            ) from exc
        risks.append(round(risk, 2))
        actions.append(round(action, 2))

    scored = df.copy()
    scored["ecological_risk"] = risks
    scored["recommended_action"] = actions
    return scored

if __name__ == "__main__":
    cfg = load_config()
    antecedents, consequents, system = build_fuzzy_system(cfg)
    df = pd.read_csv("outputs/clean_tunisia_sites.csv")
    scored = evaluate_dataframe(df, cfg, antecedents, consequents, system)
    scored.to_csv("outputs/scored_tunisia_sites.csv", index=False)
    print(
        scored[
            ["region", "season", "ecological_risk", "recommended_action"]
        ]
    )
