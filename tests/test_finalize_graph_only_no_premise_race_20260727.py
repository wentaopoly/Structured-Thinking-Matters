from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "graph_only_race_finalizer", ROOT / "scripts/finalize_graph_only_no_premise_race_20260727.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def triplet(idx: int, original_truth: int, original: int, counterfactual: int, control: int) -> list[dict]:
    values = []
    for arm, truth, prediction in (
        ("original", original_truth, original),
        ("counterfactual", 1 - original_truth, counterfactual),
        ("permutation_control", original_truth, control),
    ):
        values.append({"idx": idx, "arm": arm, "oracle_truth": truth, "prediction": prediction})
    return values


class GraphOnlyRaceFinalizerTests(unittest.TestCase):
    def test_per_instance_keeps_all_predictions_and_truths(self):
        outcomes = []
        for idx in range(192):
            outcomes.extend(triplet(idx, idx % 2, idx % 2, 1 - (idx % 2), idx % 2))
        rows = MODULE.per_instance(outcomes)
        self.assertEqual(rows[4]["original_prediction"], 0)
        self.assertEqual(rows[4]["counterfactual_prediction"], 1)
        self.assertEqual(rows[4]["control_prediction"], 0)
        self.assertTrue(rows[4]["target_consistent_flip"])
        self.assertFalse(rows[4]["control_flip"])

    def test_paired_stats_has_exact_mcnemar_direction_and_fixed_bootstrap(self):
        rows = [
            {"direction": "0_to_1", "original_truth": 0, "counterfactual_truth": 1, "control_truth": 0,
             "original_prediction": 0, "counterfactual_prediction": 1, "control_prediction": 0,
             "target_flip": True, "target_consistent_flip": True, "control_flip": False},
            {"direction": "1_to_0", "original_truth": 1, "counterfactual_truth": 0, "control_truth": 1,
             "original_prediction": 1, "counterfactual_prediction": 0, "control_prediction": 1,
             "target_flip": True, "target_consistent_flip": True, "control_flip": False},
        ]
        stats = MODULE.paired_stats(rows, resamples=50, seed=7)
        table = stats["paired"]["target_consistent_flip_vs_serialization_control"]
        self.assertEqual(table["target_only"], 2)
        self.assertEqual(table["control_only"], 0)
        self.assertEqual(table["exact_mcnemar_two_sided_p"], 0.5)
        self.assertEqual(stats["triplet_bootstrap_95_percentile_ci"]["seed"], 7)
        self.assertEqual(set(stats["direction_breakdown"]), {"0_to_1", "1_to_0"})

    def test_cas_json_never_overwrites_different_content(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "evidence.json"
            MODULE.cas_json(path, {"value": 1})
            MODULE.cas_json(path, {"value": 1})
            with self.assertRaisesRegex(RuntimeError, "refusing_to_overwrite"):
                MODULE.cas_json(path, {"value": 2})

    def test_incomplete_certificate_is_refused_without_polling(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            certificate = root / "certificate.json"
            status = root / "status.json"
            certificate.write_text("{}")
            status.write_text("{}")
            with self.assertRaisesRegex(ValueError, "winner_certificate_not_current_complete"):
                MODULE._certificate_and_status(certificate, status)

    def test_v3_is_categorically_rejected_before_status_or_artifact_reads(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            certificate = root / "certificate.json"
            certificate.write_text(json.dumps({"schema_version": 3}))
            with self.assertRaisesRegex(ValueError, "v3_categorically_revoked"):
                MODULE.selected_sources(
                    certificate, root / "absent-status.json",
                    root / "absent-collected", root / "absent-evidence",
                )


if __name__ == "__main__":
    unittest.main()
