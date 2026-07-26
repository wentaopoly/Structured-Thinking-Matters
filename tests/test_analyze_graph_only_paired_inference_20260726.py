import importlib.util
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "analysis/analyze_graph_only_paired_inference_20260726.py"
SPEC = importlib.util.spec_from_file_location("graph_only_paired", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class GraphOnlyPairedInferenceTests(unittest.TestCase):
    def test_exact_mcnemar_known_values(self):
        self.assertEqual(MODULE.exact_mcnemar_two_sided(0, 0), 1.0)
        self.assertEqual(MODULE.exact_mcnemar_two_sided(1, 0), 1.0)
        self.assertAlmostEqual(
            MODULE.exact_mcnemar_two_sided(5, 0), 0.0625
        )
        self.assertEqual(MODULE.exact_mcnemar_two_sided(3, 3), 1.0)

    def test_paired_table_bookkeeping(self):
        rows = [
            {"target": True, "control": True},
            {"target": True, "control": False},
            {"target": False, "control": True},
            {"target": False, "control": False},
            {"target": True, "control": False},
        ]
        table = MODULE.paired_table(
            rows,
            target=lambda row: row["target"],
            control=lambda row: row["control"],
        )
        self.assertEqual(table["both"], 1)
        self.assertEqual(table["target_only"], 2)
        self.assertEqual(table["control_only"], 1)
        self.assertEqual(table["neither"], 1)
        self.assertEqual(table["target_count"], 3)
        self.assertEqual(table["control_count"], 2)
        self.assertAlmostEqual(table["paired_difference"], 0.2)

    def test_percentile_type7(self):
        values = [0.0, 1.0, 2.0, 3.0, 4.0]
        self.assertEqual(MODULE.percentile(values, 0.0), 0.0)
        self.assertEqual(MODULE.percentile(values, 0.5), 2.0)
        self.assertEqual(MODULE.percentile(values, 1.0), 4.0)
        self.assertAlmostEqual(MODULE.percentile(values, 0.25), 1.0)

    def test_real_frozen_inputs_validate_and_recompute(self):
        summary_path = MODULE.DEFAULT_SUMMARY
        outcomes_path = MODULE.DEFAULT_OUTCOMES
        manifest_path = MODULE.DEFAULT_MANIFEST
        import json

        payload = MODULE.analyze(
            json.loads(summary_path.read_text()),
            json.loads(outcomes_path.read_text()),
            summary_path=summary_path,
            outcomes_path=outcomes_path,
            manifest_path=manifest_path,
            resamples=200,
            seed=MODULE.BOOTSTRAP_SEED,
        )
        self.assertEqual(payload["validation"]["triplets"], 192)
        self.assertEqual(payload["validation"]["raw_tasks"], 576)
        target = payload["paired"][
            "target_consistent_flip_vs_serialization_control"
        ]
        self.assertEqual(target["target_count"], 54)
        self.assertEqual(target["control_count"], 6)
        self.assertAlmostEqual(target["paired_difference"], 0.25)
        self.assertTrue(
            payload["interpretation_guard"]["posthoc_not_preregistered"]
        )
        self.assertEqual(payload["model_calls"], 0)


if __name__ == "__main__":
    unittest.main()
