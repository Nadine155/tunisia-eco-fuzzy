import json
import numpy as np
import pandas as pd
import skfuzzy as fuzz
from skfuzzy import control as ctrl

def load_config(path="config/fuzzy_config.json"):
    with open(path, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    if len(cfg.get("inputs", [])) < 10:
        raise ValueError("Need at least 10 input variables in config.")
    if len(cfg.get("rule_presets", [])) < 30:
        raise ValueError("Need at least 30 fuzzy rules in config.")
    return cfg

def validate_inputs(values, input_names):
    cleaned = {}
    for name in input_names:
        if name not in values:
            raise ValueError(f"Missing input value for '{name}'.")
        val = float(values[name])
        if np.isnan(val) or not (0.0 <= val <= 100.0):
            raise ValueError(f"'{name}' must be a number between 0 and 100.")
        cleaned[name] = val
    return cleaned

def build_fuzzy_system(cfg):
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
    return risk, action

if __name__ == "__main__":
    cfg = load_config()
    antecedents, consequents, system = build_fuzzy_system(cfg)
    df = pd.read_csv("outputs/clean_tunisia_sites.csv")
    risks = []
    actions = []
    for _, row in df.iterrows():
        r, a = evaluate_site(row.to_dict(), cfg, antecedents, consequents, system)
        risks.append(round(r, 2))
        actions.append(round(a, 2))
    df["ecological_risk"] = risks
    df["recommended_action"] = actions
    df.to_csv("outputs/scored_tunisia_sites.csv", index=False)
    print(df[["region", "season", "ecological_risk", "recommended_action"]])
