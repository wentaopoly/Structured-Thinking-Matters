import csv
import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("generated_graph_decomposition", ROOT / "analysis" / "decompose_generated_graph_query_20260726.py")
REAL_REPORT = (
    ROOT
    / "experiments/rebuttal_20260726/symbolic_query_decomposition/"
    "structured_seed62_full1162.json"
)
mod = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(mod)


TEXT = ("Premise: Suppose there is a closed system of 2 variables, A and B. "
        "All the statistical relations among these 2 variables are as follows: A correlates with B.\n"
        "Hypothesis: A directly causes B.")
VALID = {"variables": ["A", "B"], "skeleton": ["A-B"], "non_adjacent": [],
         "v_structures": [], "directed": [], "undirected": ["A-B"]}
INVALID = {"variables": ["A", "B"], "skeleton": ["A-B"], "non_adjacent": [],
           "v_structures": [], "directed": ["A->B"], "undirected": ["A-B"]}


class GeneratedGraphDecompositionTests(unittest.TestCase):
    def fixture(self, directory: Path, labels=(1, 1, 0, 0), predictions=(1, 0, 1, 0), invalid_last=False):
        dataset, kg = directory / "test.csv", directory / "kg"
        kg.mkdir()
        with dataset.open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=("input", "label", "num_variables"))
            writer.writeheader()
            for label in labels:
                writer.writerow({"input": TEXT, "label": label, "num_variables": 2})
        for idx in range(len(labels)):
            graph = INVALID if invalid_last and idx == len(labels) - 1 else VALID
            (kg / f"sample_{idx}.json").write_text(json.dumps({"valid": idx != len(labels) - 1, "parsed": graph}))
        compact = directory / "compact.json"
        compact.write_text(json.dumps({"labels": list(labels), "predictions": list(predictions), "num_variables": [2] * len(labels)}))
        return dataset, kg, compact

    def test_real_two_node_cpdag_evaluator(self):
        valid, errors, extensions = mod.validate_cpdag(VALID)
        self.assertTrue(valid, errors)
        self.assertEqual(extensions, 2)
        self.assertEqual(mod.cpdag_query_truth(VALID, TEXT), (0, 2))

    def test_categories_valid_invalid_and_solver_sensitivity(self):
        with tempfile.TemporaryDirectory() as temp:
            dataset, kg, compact = self.fixture(Path(temp))
            # z=1 makes the four records respectively the four required categories.
            with patch.object(mod, "cpdag_query_truth", return_value=(1, 2)), \
                 patch.object(mod, "independent_solver_truth", side_effect=[(0, "parent", 2), (1, "parent", 2), (0, "parent", 2), (0, "parent", 2)]):
                report = mod.decompose(dataset, kg, compact)
            self.assertEqual(report["population"]["valid_graph"], 4)
            self.assertEqual(report["population"]["pipeline_invalid"], 1)
            self.assertEqual(report["population"]["official_vs_solver_disagreement"], 1)
            categories = report["exact_valid_decomposition"]["official_label_primary"]["categories"]["categories"]
            self.assertEqual({key: value["count"] for key, value in categories.items()}, {
                "both_stages_correct": 1, "pure_turn2_readout_error": 1,
                "turn1_query_wrong_faithful_follow": 1, "graph_override_bypass": 1})
            self.assertEqual(report["exact_valid_decomposition"]["solver_truth_sensitivity"]["categories"]["denominator_exact_valid_with_target"], 4)
            self.assertIn("parent", report["exact_valid_decomposition"]["official_label_primary"]["stratified"]["by_query_kind"])

    def test_invalid_graph_excluded_from_exact_valid_denominator(self):
        with tempfile.TemporaryDirectory() as temp:
            dataset, kg, compact = self.fixture(Path(temp), labels=(0, 0), predictions=(0, 1), invalid_last=True)
            with patch.object(mod, "independent_solver_truth", return_value=(0, "parent", 2)):
                report = mod.decompose(dataset, kg, compact)
            self.assertEqual((report["population"]["valid_graph"], report["population"]["invalid_graph"]), (1, 1))
            self.assertIsNone(report["records"][1]["z"])
            self.assertEqual(report["exact_valid_decomposition"]["official_label_primary"]["categories"]["denominator_exact_valid_with_target"], 1)

    def test_missing_ids_label_mismatch_and_hash_mismatch_fail_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            dataset, kg, compact = self.fixture(root, labels=(0, 1), predictions=(0, 1))
            (kg / "sample_1.json").unlink()
            with self.assertRaisesRegex(ValueError, "kg files"):
                mod.decompose(dataset, kg, compact)
            (kg / "sample_1.json").write_text(json.dumps({"valid": True, "parsed": VALID}))
            bad = json.loads(compact.read_text()); bad["labels"][1] = 0; compact.write_text(json.dumps(bad))
            with self.assertRaisesRegex(ValueError, "labels do not match"):
                mod.decompose(dataset, kg, compact)
            bad["labels"][1] = 1; compact.write_text(json.dumps(bad))
            with self.assertRaisesRegex(ValueError, "SHA256 mismatch"):
                mod.decompose(dataset, kg, compact, expected_dataset_sha256="0" * 64)
            with self.assertRaisesRegex(ValueError, "KG manifest SHA256 mismatch"):
                mod.decompose(
                    dataset,
                    kg,
                    compact,
                    expected_kg_manifest_sha256="0" * 64,
                )

    def test_cli_output_is_byte_deterministic(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            dataset, kg, compact = self.fixture(root, labels=(0, 1), predictions=(0, 1))
            a, b = root / "a.json", root / "b.json"
            expected_dataset = hashlib.sha256(dataset.read_bytes()).hexdigest()
            expected_compact = hashlib.sha256(compact.read_bytes()).hexdigest()
            _, _, _, hashes = mod.read_inputs(dataset, kg, compact)
            arguments = ["--dataset", str(dataset), "--kg-dir", str(kg), "--compact-predictions", str(compact),
                         "--expected-dataset-sha256", expected_dataset, "--expected-compact-sha256", expected_compact,
                         "--expected-kg-manifest-sha256", hashes["kg_manifest_sha256"]]
            self.assertEqual(mod.main(arguments + ["--output", str(a)]), 0)
            self.assertEqual(mod.main(arguments + ["--output", str(b)]), 0)
            self.assertEqual(a.read_bytes(), b.read_bytes())

    def test_real_full1162_report_is_internally_closed(self):
        report = json.loads(REAL_REPORT.read_text())
        self.assertEqual(
            report["schema_version"],
            "corr2cause.generated_graph_query_decomposition.v1",
        )
        self.assertEqual(
            report["inputs"]["dataset_sha256"],
            "c7bc74205a19627a9c185258d04317a42b5ed9088dce9f98cbdb76f6ce9520be",
        )
        self.assertEqual(
            report["inputs"]["compact_predictions_sha256"],
            "f9d0f932fa83eef0543e103979a961b9190d5e861db1a22cc1d15e3d6a2507c2",
        )
        self.assertEqual(
            report["inputs"]["kg_manifest_sha256"],
            "e0e99f2b87f37a74479c072d37b7b773a88fa8ca363847dcae842c1b7ce24de2",
        )
        self.assertEqual(
            report["population"],
            {
                "invalid_graph": 182,
                "official_vs_solver_disagreement": 18,
                "pipeline_invalid": 59,
                "record_evaluator_errors": 0,
                "solver_errors": 0,
                "total": 1162,
                "valid_graph": 980,
            },
        )
        self.assertEqual([record["idx"] for record in report["records"]], list(range(1162)))
        self.assertTrue(report["validation"]["outcome_evidence"])
        expected_categories = {
            "official_label_primary": {
                "both_stages_correct": 951,
                "pure_turn2_readout_error": 10,
                "turn1_query_wrong_faithful_follow": 15,
                "graph_override_bypass": 4,
            },
            "solver_truth_sensitivity": {
                "both_stages_correct": 964,
                "pure_turn2_readout_error": 12,
                "turn1_query_wrong_faithful_follow": 2,
                "graph_override_bypass": 2,
            },
        }
        for view, expected in expected_categories.items():
            decomposition = report["exact_valid_decomposition"][view]
            categories = decomposition["categories"]
            self.assertEqual(categories["denominator_exact_valid_with_target"], 980)
            self.assertEqual(
                {key: value["count"] for key, value in categories["categories"].items()},
                expected,
            )
            all_ids = [
                idx
                for value in categories["categories"].values()
                for idx in value["ids"]
            ]
            self.assertEqual(len(all_ids), 980)
            self.assertEqual(len(set(all_ids)), 980)
            self.assertEqual(
                decomposition["graph_and_model_metrics"][
                    "generated_graph_agreement_yhat_eq_z"
                ]["count"],
                966,
            )


if __name__ == "__main__":
    unittest.main()
