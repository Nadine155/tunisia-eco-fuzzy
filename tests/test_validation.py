import math
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

import pandas as pd

from fuzzy_engine import (
    analyze_sensitivity,
    build_fuzzy_system,
    evaluate_dataframe,
    evaluate_site,
    export_evaluation_report,
    get_demo_scenarios,
    get_rule_activations,
    load_config,
    validate_config,
    validate_inputs,
)


class FuzzyEngineValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = load_config("config/fuzzy_config.json")
        cls.valid = {name: 50.0 for name in cls.cfg["inputs"]}
        cls.antecedents, cls.consequents, cls.system = build_fuzzy_system(cls.cfg)

    def assert_value_error(self, call, expected_text):
        with self.assertRaises(ValueError) as context:
            call()
        self.assertIn(expected_text, str(context.exception))

    def test_valid_config_and_inputs(self):
        self.assertTrue(validate_config(self.cfg))
        cleaned = validate_inputs(self.valid, self.cfg["inputs"])
        self.assertEqual(len(cleaned), len(self.cfg["inputs"]))

    def test_missing_and_non_numeric_inputs_are_rejected(self):
        for name in self.cfg["inputs"]:
            bad_missing = dict(self.valid)
            del bad_missing[name]
            self.assert_value_error(
                lambda bad_missing=bad_missing:
                validate_inputs(bad_missing, self.cfg["inputs"]),
                f"Missing input value for '{name}'",
            )

        for bad_value in (math.inf, -math.inf, "not-a-number", None, True, False):
            invalid = dict(self.valid)
            invalid["heat_stress"] = bad_value
            self.assert_value_error(
                lambda invalid=invalid:
                validate_inputs(invalid, self.cfg["inputs"]),
                "between 0 and 100",
            )

    def test_range_boundaries_and_numeric_strings(self):
        string_values = {name: "50" for name in self.cfg["inputs"]}
        cleaned_strings = validate_inputs(string_values, self.cfg["inputs"])
        self.assertTrue(
            all(isinstance(value, float) for value in cleaned_strings.values())
        )

        for name in self.cfg["inputs"]:
            for boundary in (0.0, 50.0, 100.0):
                boundary_values = dict(self.valid)
                boundary_values[name] = boundary
                cleaned = validate_inputs(boundary_values, self.cfg["inputs"])
                self.assertEqual(cleaned[name], boundary)

        bad_high = dict(self.valid)
        bad_high["heat_stress"] = 150
        self.assert_value_error(
            lambda: validate_inputs(bad_high, self.cfg["inputs"]),
            "between 0 and 100",
        )

        bad_low = dict(self.valid)
        bad_low["water_salinity"] = -5
        self.assert_value_error(
            lambda: validate_inputs(bad_low, self.cfg["inputs"]),
            "between 0 and 100",
        )

        bad_nan = dict(self.valid)
        bad_nan["soil_moisture"] = math.nan
        self.assert_value_error(
            lambda: validate_inputs(bad_nan, self.cfg["inputs"]),
            "between 0 and 100",
        )

    def test_invalid_configurations_are_rejected(self):
        missing_key_cfg = deepcopy(self.cfg)
        del missing_key_cfg["inference"]
        self.assert_value_error(
            lambda: validate_config(missing_key_cfg),
            "Missing configuration key",
        )

        invalid_universe_cfg = deepcopy(self.cfg)
        invalid_universe_cfg["inference"]["step"] = 0
        self.assert_value_error(
            lambda: validate_config(invalid_universe_cfg),
            "Universe step",
        )

        invalid_membership_cfg = deepcopy(self.cfg)
        invalid_membership_cfg["input_sets"]["low"] = [45, 0, 100]
        self.assert_value_error(
            lambda: validate_config(invalid_membership_cfg),
            "membership set points",
        )

        unknown_rule_cfg = deepcopy(self.cfg)
        unknown_rule_cfg["rule_presets"][0]["when"]["unknown_variable"] = "high"
        self.assert_value_error(
            lambda: validate_config(unknown_rule_cfg),
            "unknown input 'unknown_variable'",
        )

        duplicate_rule_cfg = deepcopy(self.cfg)
        duplicate_rule_cfg["rule_presets"][1] = deepcopy(
            duplicate_rule_cfg["rule_presets"][0]
        )
        self.assert_value_error(
            lambda: validate_config(duplicate_rule_cfg),
            "duplicates an earlier fuzzy rule",
        )

    def test_inference_is_deterministic_and_bounded(self):
        scenario_values = {
            "healthy": {name: 10.0 for name in self.cfg["inputs"]},
            "mixed": {name: 50.0 for name in self.cfg["inputs"]},
            "stressed": {name: 90.0 for name in self.cfg["inputs"]},
        }

        for values in scenario_values.values():
            first = evaluate_site(
                values, self.cfg, self.antecedents, self.consequents, self.system
            )
            second = evaluate_site(
                values, self.cfg, self.antecedents, self.consequents, self.system
            )
            self.assertEqual(first, second)
            self.assertTrue(all(0.0 <= output <= 100.0 for output in first))

        healthy = evaluate_site(
            scenario_values["healthy"],
            self.cfg,
            self.antecedents,
            self.consequents,
            self.system,
        )
        stressed = evaluate_site(
            scenario_values["stressed"],
            self.cfg,
            self.antecedents,
            self.consequents,
            self.system,
        )
        self.assertGreater(stressed[0], healthy[0])
        self.assertGreater(stressed[1], healthy[1])

    def test_rule_activations_are_ordered_and_valid(self):
        stressed_values = {name: 90.0 for name in self.cfg["inputs"]}
        activations = get_rule_activations(
            stressed_values, self.cfg, self.antecedents, limit=5
        )
        self.assertGreater(len(activations), 0)
        self.assertLessEqual(len(activations), 5)

        strengths = [item["activation"] for item in activations]
        self.assertEqual(strengths, sorted(strengths, reverse=True))
        self.assertTrue(all(0.0 < strength <= 1.0 for strength in strengths))

    def test_demo_scenarios_are_complete_and_ordered(self):
        scenarios = get_demo_scenarios(self.cfg)
        expected = {
            "Healthy Environment",
            "Moderate Conditions",
            "Drought & Fire Crisis",
            "Coastal Pollution",
            "Industrial Stress",
            "Extreme Stress",
        }
        self.assertEqual(set(scenarios), expected)

        for name, values in scenarios.items():
            self.assertEqual(set(values), set(self.cfg["inputs"]))
            self.assertEqual(
                validate_inputs(values, self.cfg["inputs"]),
                values,
                name,
            )

        healthy = evaluate_site(
            scenarios["Healthy Environment"],
            self.cfg,
            self.antecedents,
            self.consequents,
            self.system,
        )
        extreme = evaluate_site(
            scenarios["Extreme Stress"],
            self.cfg,
            self.antecedents,
            self.consequents,
            self.system,
        )
        self.assertGreater(extreme[0], healthy[0])
        self.assertGreater(extreme[1], healthy[1])

    def test_real_tunisian_sites_produce_expected_risk_tiers(self):
        clean_path = Path("outputs") / "clean_tunisia_sites.csv"
        if not clean_path.exists():
            clean_path = Path(__file__).resolve().parents[1] / clean_path

        sites = pd.read_csv(clean_path)
        scored = evaluate_dataframe(
            sites,
            self.cfg,
            self.antecedents,
            self.consequents,
            self.system,
        )

        by_region = scored.set_index("region")
        ichkeul_risk = by_region.loc["Ichkeul Wetland", "ecological_risk"]
        sfax_risk = by_region.loc["Sfax Industrial", "ecological_risk"]
        bizerte_risk = by_region.loc["Bizerte Lagoon", "ecological_risk"]

        self.assertLess(ichkeul_risk, 30.0)
        self.assertGreater(sfax_risk, 80.0)
        self.assertGreaterEqual(bizerte_risk, 40.0)
        self.assertLess(bizerte_risk, 60.0)

        ichkeul_action = by_region.loc["Ichkeul Wetland", "recommended_action"]
        sfax_action = by_region.loc["Sfax Industrial", "recommended_action"]
        self.assertLess(ichkeul_action, 40.0)
        self.assertGreater(sfax_action, ichkeul_action)

        if hasattr(self, "subTest"):
            for region, row in by_region.iterrows():
                with self.subTest(region=region):
                    self.assertGreaterEqual(row["ecological_risk"], 0.0)
                    self.assertLessEqual(row["ecological_risk"], 100.0)
                    self.assertGreaterEqual(row["recommended_action"], 0.0)
                    self.assertLessEqual(row["recommended_action"], 100.0)

    def test_sensitivity_analysis_is_bounded(self):
        mixed = {name: 50.0 for name in self.cfg["inputs"]}
        sensitivity = analyze_sensitivity(
            mixed,
            self.cfg,
            self.antecedents,
            self.consequents,
            self.system,
        )
        self.assertEqual(sensitivity["base_risk"], 50.0)
        self.assertEqual(len(sensitivity["changes"]), 20)
        self.assertTrue(
            all(
                0.0 <= item["candidate_value"] <= 100.0
                for item in sensitivity["changes"]
            )
        )

        self.assert_value_error(
            lambda: analyze_sensitivity(
                mixed,
                self.cfg,
                self.antecedents,
                self.consequents,
                self.system,
                delta=0,
            ),
            "Sensitivity delta",
        )

    def test_evaluation_report_export(self):
        mixed = {name: 50.0 for name in self.cfg["inputs"]}
        with tempfile.TemporaryDirectory() as temp_dir:
            report_path = Path(temp_dir) / "evaluation_report.txt"
            returned_path = export_evaluation_report(
                report_path,
                mixed,
                self.cfg,
                self.antecedents,
                self.consequents,
                self.system,
                site_name="Test Scenario",
            )
            self.assertEqual(returned_path, report_path)
            report = report_path.read_text(encoding="utf-8")
            self.assertIn("Tunisia Ecological Risk DSS", report)
            self.assertIn("Ecological risk:", report)
            self.assertIn("Recommended action:", report)
            self.assertIn("Strongest activated rules:", report)
            self.assertIn("Test Scenario", report)

    def test_batch_evaluation_and_bad_row_diagnostics(self):
        mixed = {name: 50.0 for name in self.cfg["inputs"]}
        stressed = {name: 90.0 for name in self.cfg["inputs"]}
        batch = pd.DataFrame(
            [
                {"region": "Healthy Test", **mixed},
                {"region": "Stressed Test", **stressed},
            ]
        )
        scored = evaluate_dataframe(
            batch,
            self.cfg,
            self.antecedents,
            self.consequents,
            self.system,
        )
        self.assertEqual(len(scored), 2)
        self.assertIn("ecological_risk", scored.columns)
        self.assertIn("recommended_action", scored.columns)
        self.assertGreater(
            scored["recommended_action"].tolist()[1],
            scored["recommended_action"].tolist()[0],
        )
        self.assertTrue(scored["ecological_risk"].between(0.0, 100.0).all())
        self.assertTrue(scored["recommended_action"].between(0.0, 100.0).all())

        bad_batch = pd.DataFrame(
            [{"region": "Invalid Test", **mixed, "heat_stress": 150}]
        )
        self.assert_value_error(
            lambda: evaluate_dataframe(
                bad_batch,
                self.cfg,
                self.antecedents,
                self.consequents,
                self.system,
            ),
            "Invalid Test",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
