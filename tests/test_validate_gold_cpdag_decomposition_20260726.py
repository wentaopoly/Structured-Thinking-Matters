import csv
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("gold_validator", ROOT / "analysis" / "validate_gold_cpdag_decomposition_20260726.py")
validator = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(validator)


class GoldValidatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (ROOT / "datasets/corr2cause/test.csv").open() as f:
            cls.rows = list(csv.DictReader(f))
        cls.oracle = json.loads((ROOT / "analysis/oracle_cpdag_id.json").read_text())
        cls.audit = json.loads((ROOT / "analysis/label_audit_results.json").read_text())

    def make_run(self, directory, *, missing_predicted_no=False, mismatch_ids=False):
        ids = list(range(128))
        records = []
        missing_pos = next(i for i in ids if int(float(self.rows[i]["label"])) == 0)
        for idx in ids:
            label = int(float(self.rows[idx]["label"]))
            missing = missing_predicted_no and idx == missing_pos
            turn1 = {"idx": idx, "well_formed": not missing, "exact_graph_equals_gold": not missing, "errors": ["pipeline_parse_or_validation"] if missing else []}
            pred = None if missing else label
            records.append({
                "idx": idx, "label": label, "predicted_graph_raw_parsed": None if missing else self.oracle[idx],
                "predicted_graph": None if missing else self.oracle[idx], "gold_graph": self.oracle[idx],
                "predicted_graph_answer": pred, "gold_graph_answer": label,
                "predicted_turn2_attempts": 0 if missing else 1, "gold_turn2_attempts": 1,
                "turn1": turn1, "turn1_construction_error": missing,
                "predicted_turn2_error": missing, "gold_turn2_error": False,
                "overlap_construction_and_gold_turn2": False,
            })
        observed = list(reversed(ids)) if mismatch_ids else ids
        if mismatch_ids:
            records = list(reversed(records))
        labels = [r["label"] for r in records]
        summary = {
            "status": "COMPLETE_DESCRIPTIVE_PILOT", "n": 128, "selected_tier": 128,
            "record_ids_exact_frozen_match": not mismatch_ids,
            "metrics": {arm: validator.runner_metric(labels, [r[f"{arm}_answer"] for r in records]) for arm in validator.ARMS},
            "decomposition": {key: sum(bool(r[key]) for r in records) for key in ("turn1_construction_error", "predicted_turn2_error", "gold_turn2_error", "overlap_construction_and_gold_turn2")},
        }
        plan = {"status": "FROZEN_BEFORE_MODEL_OUTCOMES", "dataset_sha256": validator.DATASET_SHA256,
                "oracle_sha256": validator.ORACLE_SHA256, "decoder": {"model_revision": validator.MODEL_REVISION},
                "tier_ids": {"128": ids}}
        (directory / "frozen_plan.json").write_text(json.dumps(plan))
        (directory / "results.json").write_text(json.dumps({"records": records}))
        (directory / "summary.json").write_text(json.dumps(summary))
        (directory / "tier_decision.json").write_text(json.dumps({"selected_tier": 128, "frozen_before_answer_metrics": True}))
        return observed

    def test_missing_predicted_graph_official_no_not_ordinary_fp(self):
        with tempfile.TemporaryDirectory() as temp:
            self.make_run(Path(temp), missing_predicted_no=True)
            report = validator.validate_run(Path(temp), self.rows, self.oracle, self.audit)
            self.assertEqual(report["validation_errors"], [])
            pred = report["reporting_views"]["per_arm"]["predicted_graph"]
            self.assertEqual(pred["ordinary_parsed_answer_metrics"]["confusion"]["fp"], 0)
            self.assertEqual(pred["all_record_fail_closed"]["confusion"]["fp"], 1)
            warning = report["reporting_views"]["runner_predicted_class_metric_warning"]
            self.assertTrue(warning["raw_runner_class_metrics_are_synthetic_fail_as_error"])
            self.assertEqual(len(warning["official_no_missing_predicted_graph_ids"]), 1)

    def test_transition_counts(self):
        records = [
            {"label": 1, "predicted_graph_answer": 0, "gold_graph_answer": 1},
            {"label": 0, "predicted_graph_answer": 0, "gold_graph_answer": 1},
            {"label": 1, "predicted_graph_answer": 1, "gold_graph_answer": 1},
            {"label": 0, "predicted_graph_answer": None, "gold_graph_answer": None},
        ]
        self.assertEqual(validator.transitions(records), {"rescued_by_gold": 1, "degraded_by_gold": 1, "both_correct": 1, "both_wrong_or_unparsed": 1})

    def test_exact_id_mismatch_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            self.make_run(Path(temp), mismatch_ids=True)
            report = validator.validate_run(Path(temp), self.rows, self.oracle, self.audit)
            self.assertIn("record_ids_not_exact_ordered_unique_frozen_128", report["validation_errors"])

    def test_two_seed_comparison(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            self.make_run(Path(a))
            self.make_run(Path(b), missing_predicted_no=True)
            report_a = validator.validate_run(Path(a), self.rows, self.oracle, self.audit)
            report_b = validator.validate_run(Path(b), self.rows, self.oracle, self.audit)
            raw_a = json.loads((Path(a) / "results.json").read_text())["records"]
            raw_b = json.loads((Path(b) / "results.json").read_text())["records"]
            comparison = validator.cross_seed([report_a, report_b], [raw_a, raw_b])
            self.assertTrue(comparison["identical_ordered_ids"])
            self.assertEqual(comparison["construction_errors"]["seed_a"], 0)
            self.assertEqual(comparison["construction_errors"]["seed_b"], 1)
            self.assertIn("predicted_graph", comparison["per_arm"])


if __name__ == "__main__":
    unittest.main()
