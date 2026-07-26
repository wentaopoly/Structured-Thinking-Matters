"""Regression tests for the frozen full-64 raw CPDAG audit."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "analysis/audit_turn1_full_cpdag_validity_20260726.py"
RESULTS = ROOT / "experiments/rebuttal_20260725/gold_decomposition/nextron_tp2_full64/output/full64/results.json"
E5_KG = ROOT / "experiments/e5-oracle-cpdag-s42-h100/kg_generation"
L3_KG = ROOT / "experiments/l3-unconstrained-s42-h100/kg_generation"

SPEC = importlib.util.spec_from_file_location("full_cpdag_audit", SCRIPT)
assert SPEC and SPEC.loader
AUDIT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AUDIT)


class FullCPDAGValidityAuditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = AUDIT.audit_results(RESULTS)

    def test_frozen_run_counts_and_rates(self) -> None:
        population = self.report["population"]
        validity = self.report["predicted_raw_graph_theoretic_cpdag_validity"]
        self.assertEqual(population["total_records"], 64)
        self.assertEqual(population["predicted_graph_raw_parsed_present"], 61)
        self.assertEqual(validity["valid"], 53)
        self.assertEqual(validity["invalid"], 8)
        self.assertAlmostEqual(validity["valid_overall_rate"], 0.828125)
        self.assertAlmostEqual(validity["valid_among_present_rate"], 53 / 61)

    def test_error_attribution_and_missing_raw_graphs(self) -> None:
        population = self.report["population"]
        validity = self.report["predicted_raw_graph_theoretic_cpdag_validity"]
        self.assertEqual(population["missing_predicted_graph_raw_parsed_ids"], [2, 36, 895])
        self.assertEqual(
            validity["error_code_counts"],
            {"duplicates": 2, "no_pdag_extension": 6, "not_essential_graph": 2},
        )
        reasons_by_id = {item["idx"]: item["errors"] for item in validity["invalid_records"]}
        self.assertEqual(reasons_by_id[603], ["duplicates", "not_essential_graph"])
        self.assertEqual(reasons_by_id[166], ["duplicates", "not_essential_graph"])
        self.assertEqual(
            sorted(idx for idx, reasons in reasons_by_id.items() if reasons == ["no_pdag_extension"]),
            [318, 337, 678, 961, 965, 1074],
        )

    def test_gold_control_and_order_insensitive_match_views(self) -> None:
        gold = self.report["gold_graph_theoretic_cpdag_control"]
        matches = self.report["exact_match_to_gold_order_insensitive"]
        self.assertEqual((gold["valid"], gold["invalid"], gold["total"]), (64, 0, 64))
        self.assertEqual(matches["full_schema_payload"]["matches"], 9)
        self.assertEqual(matches["cpdag_graph_fields_only"]["matches"], 52)

    def test_cli_writes_requested_json(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "audit.json"
            completed = subprocess.run(
                [sys.executable, str(SCRIPT), "--results", str(RESULTS), "--output", str(output)],
                check=True,
                text=True,
                capture_output=True,
            )
            self.assertEqual(completed.stdout, "")
            persisted = json.loads(output.read_text())
            self.assertEqual(persisted, self.report)

    def test_e5_kg_graph_only_counts_and_continuity(self) -> None:
        report = AUDIT.audit_kg_dir(E5_KG)
        exact = report["exact_essential_graph_cpdag_validity"]
        self.assertEqual((report["n_files"], report["pipeline_valid"]["valid"], exact["valid"]), (1162, 1129, 928))
        self.assertAlmostEqual(report["pipeline_valid"]["overall_rate"], 1129 / 1162)
        self.assertAlmostEqual(exact["overall_rate"], 928 / 1162)
        self.assertAlmostEqual(exact["conditional_rate_given_pipeline_valid"], 928 / 1129)
        self.assertTrue(report["filename_index_continuity"]["continuous_zero_based"])
        self.assertEqual(report["filename_index_continuity"]["missing_indices_from_zero_through_last"], [])

    def test_l3_kg_graph_only_counts_and_cli(self) -> None:
        report = AUDIT.audit_kg_dir(L3_KG)
        exact = report["exact_essential_graph_cpdag_validity"]
        self.assertEqual((report["n_files"], report["pipeline_valid"]["valid"], exact["valid"]), (1162, 866, 731))
        self.assertAlmostEqual(report["pipeline_valid"]["overall_rate"], 866 / 1162)
        self.assertAlmostEqual(exact["overall_rate"], 731 / 1162)
        self.assertAlmostEqual(exact["conditional_rate_given_pipeline_valid"], 731 / 866)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "kg-audit.json"
            subprocess.run(
                [sys.executable, str(SCRIPT), "--kg-dir", str(L3_KG), "--output", str(output)],
                check=True,
                text=True,
                capture_output=True,
            )
            self.assertEqual(json.loads(output.read_text()), report)


if __name__ == "__main__":
    unittest.main()
