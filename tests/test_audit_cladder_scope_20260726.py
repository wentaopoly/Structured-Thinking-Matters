"""Regression tests for the strict legacy CLADDER scope audit."""
from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
MODULE_PATH = ROOT / "analysis" / "audit_cladder_scope_20260726.py"
SPEC = importlib.util.spec_from_file_location("cladder_scope_audit", MODULE_PATH)
assert SPEC and SPEC.loader
AUDIT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AUDIT)


class AuditRealArtifactsTests(unittest.TestCase):
    def test_all_expected_numeric_results_and_provenance_boundary(self) -> None:
        report = AUDIT.audit(ROOT)
        expected = {
            "27b_rung1": (0.97, 0.97, 0.0, 1, 1, 1.0),
            "9b_rung1": (0.9633333333333334, 0.9266666666666666, -3.6666666666666736, 11, 0, 0.0009765625),
            "9b_anti_commonsense": (0.96, 0.9366666666666666, -2.3333333333333317, 8, 1, 0.0390625),
            "9b_rung2": (0.8666666666666667, 0.83, -3.6666666666666736, 28, 17, 0.1351564508456704),
        }
        self.assertEqual(report["audit_mode"], "strict_read_only")
        self.assertTrue(report["scope"]["not_a_grade"])
        for pair in report["pairs"]:
            baseline, structured, delta, baseline_only, structured_only, p_value = expected[pair["pair"]]
            self.assertEqual(pair["n"], 300)
            self.assertAlmostEqual(pair["baseline"]["accuracy"], baseline)
            self.assertAlmostEqual(pair["structured"]["accuracy"], structured)
            self.assertAlmostEqual(pair["delta_accuracy_percentage_points"], delta)
            self.assertEqual(pair["correctness_discordance"]["baseline_only_correct"], baseline_only)
            self.assertEqual(pair["correctness_discordance"]["structured_only_correct"], structured_only)
            self.assertAlmostEqual(pair["correctness_discordance"]["exact_mcnemar_two_sided_p"], p_value)
            self.assertEqual(pair["provenance_boundary"], {
                "explicit_sample_ids_present": False,
                "seed_present": False,
                "immutable_model_revision_present": False,
            })
            self.assertEqual(set(pair["baseline"]["input_sha256"]),
                             {"results.json", "evaluation.json", "metadata.json"})


class AuditValidationTests(unittest.TestCase):
    def write_run(self, directory: Path, *, labels: list[int], predictions: list[int], variables: list[int],
                  recorded_accuracy: float | None = None) -> None:
        directory.mkdir()
        correct = sum(label == prediction for label, prediction in zip(labels, predictions)) / len(labels)
        (directory / "results.json").write_text(json.dumps({
            "labels": labels, "predictions": predictions, "num_variables": variables,
        }))
        (directory / "evaluation.json").write_text(json.dumps({
            "accuracy": correct if recorded_accuracy is None else recorded_accuracy, "n_samples": 300,
        }))
        (directory / "metadata.json").write_text(json.dumps({
            "model": {"model_id": "test/model"}, "dataset": "test", "method": "test", "n_samples": 300,
        }))

    def valid_pair(self, temporary: Path) -> tuple[Path, Path]:
        labels = [index % 2 for index in range(300)]
        baseline, structured = temporary / "baseline", temporary / "structured"
        self.write_run(baseline, labels=labels, predictions=labels[:], variables=[3] * 300)
        self.write_run(structured, labels=labels, predictions=labels[:], variables=[3] * 300)
        return baseline, structured

    def test_rejects_mismatched_labels_nonbinary_predictions_and_bad_evaluation(self) -> None:
        cases = (
            ("mismatched labels", "labels", [1] + [index % 2 for index in range(1, 300)], None,
             "labels are not exactly identical"),
            ("nonbinary prediction", "predictions", [2] + [index % 2 for index in range(1, 300)], None,
             "must contain only integer binary"),
            ("wrong prediction count", "predictions", [index % 2 for index in range(299)], None,
             "must contain exactly 300 items"),
            ("mismatched num_variables", "num_variables", [4] + [3] * 299, None,
             "num_variables are not exactly identical"),
            ("incorrect saved accuracy", None, None, 0.5, "does not match recomputed"),
        )
        for case_name, field, replacement, saved_accuracy, message in cases:
            with self.subTest(case_name), tempfile.TemporaryDirectory() as temporary_name:
                baseline, structured = self.valid_pair(Path(temporary_name))
                if field:
                    results_path = structured / "results.json"
                    results = json.loads(results_path.read_text())
                    results[field] = replacement
                    results_path.write_text(json.dumps(results))
                    if field == "labels":
                        evaluation_path = structured / "evaluation.json"
                        evaluation = json.loads(evaluation_path.read_text())
                        evaluation["accuracy"] = 299 / 300
                        evaluation_path.write_text(json.dumps(evaluation))
                if saved_accuracy is not None:
                    evaluation_path = structured / "evaluation.json"
                    evaluation = json.loads(evaluation_path.read_text())
                    evaluation["accuracy"] = saved_accuracy
                    evaluation_path.write_text(json.dumps(evaluation))
                with self.assertRaisesRegex(AUDIT.AuditError, message):
                    AUDIT.audit_pair("synthetic", baseline, structured)

    def test_atomic_output(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_name:
            output = Path(temporary_name) / "nested" / "report.json"
            AUDIT.write_json_atomically(output, {"ok": True})
            self.assertEqual(json.loads(output.read_text()), {"ok": True})
            self.assertEqual(list(output.parent.glob("*.tmp")), [])


if __name__ == "__main__":
    unittest.main()
