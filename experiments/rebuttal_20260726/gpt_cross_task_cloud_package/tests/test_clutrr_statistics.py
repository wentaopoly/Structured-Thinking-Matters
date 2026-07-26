from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from _contract import package_module


def _record(
    *,
    arm: str,
    example_id: str,
    task: int,
    length: int,
    gold: str,
    prediction: str | None,
    failure_class: str | None = None,
) -> dict[str, object]:
    return {
        "model": "model-a",
        "arm": arm,
        "example_id": example_id,
        "task": task,
        "length": length,
        "gold": gold,
        "prediction": prediction,
        "outcome": "correct" if prediction == gold else "incorrect",
        "failure_class": failure_class,
        "failure_stage": "turn1" if failure_class else None,
    }


def _records() -> list[dict[str, object]]:
    items = (
        ("item-1", 1, 5, "a"),
        ("item-2", 1, 6, "b"),
        ("item-3", 4, 7, "a"),
        ("item-4", 4, 8, "b"),
    )
    predictions = {
        "Structured2": ("a", "b", "b", None),
        "Prose2": ("a", "a", "a", None),
        "Gold1": ("a", "a", "b", "a"),
        "Direct1": ("a", "b", "a", "b"),
    }
    return [
        _record(
            arm=arm,
            example_id=example_id,
            task=task,
            length=length,
            gold=gold,
            prediction=prediction,
            failure_class=(
                "item_protocol_incorrect"
                if arm == "Structured2" and example_id == "item-4"
                else None
            ),
        )
        for arm, arm_predictions in predictions.items()
        for (example_id, task, length, gold), prediction in zip(items, arm_predictions)
    ]


class ClutrrStatisticsTests(unittest.TestCase):
    def test_denominator_metrics_breakdowns_and_paired_statistics_keep_failures(self):
        statistics = package_module("clutrr_statistics")

        report = statistics.analyze_records(_records(), bootstrap_reps=100, seed=7)

        structured = report["models"]["model-a"]["arms"]["Structured2"]
        self.assertEqual(structured["n"], 4)
        self.assertEqual(structured["correct"], 2)
        self.assertEqual(structured["accuracy"], 0.5)
        self.assertEqual(structured["coverage"], 0.75)
        self.assertAlmostEqual(structured["macro_f1"], 7 / 12)
        self.assertEqual(structured["protocol_failures"], {
            "by_class": {"item_protocol_incorrect": 1},
            "by_stage": {"turn1": 1},
        })

        paired = report["models"]["model-a"]["paired"]
        comparison = paired["Structured2_vs_Prose2"]
        self.assertEqual(comparison["n"], 4)
        self.assertEqual(comparison["accuracy_difference"], 0.0)
        self.assertEqual(comparison["four_cell"], {
            "both_correct": 1,
            "left_only_correct": 1,
            "right_only_correct": 1,
            "both_incorrect": 1,
        })
        self.assertEqual(comparison["mcnemar_exact_two_sided_p"], 1.0)
        confidence_interval = comparison["bootstrap_95_percentile_ci"]
        self.assertEqual(confidence_interval["lower"], -0.5)
        self.assertAlmostEqual(confidence_interval["upper"], 0.63125)
        self.assertEqual(paired["Gold1_vs_Structured2"]["accuracy_difference"], -0.25)

        breakdowns = report["models"]["model-a"]["breakdowns"]
        self.assertEqual(breakdowns["task"]["1"]["Structured2"]["n"], 2)
        self.assertEqual(breakdowns["relation_length"]["8"]["Structured2"]["coverage"], 0.0)

    def test_pairs_must_have_the_same_complete_item_set(self):
        statistics = package_module("clutrr_statistics")
        incomplete = [row for row in _records() if not (
            row["arm"] == "Prose2" and row["example_id"] == "item-4"
        )]

        with self.assertRaisesRegex(ValueError, "paired item sets differ"):
            statistics.analyze_records(incomplete, bootstrap_reps=1)

    def test_cli_writes_stable_json_atomically(self):
        statistics = package_module("clutrr_statistics")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            records_path = root / "records.json"
            output_path = root / "nested" / "report.json"
            records_path.write_text(json.dumps(_records()), encoding="utf-8")

            exit_code = statistics.main([
                str(records_path), "--output", str(output_path),
                "--bootstrap-reps", "100", "--seed", "7",
            ])

            self.assertEqual(exit_code, 0)
            first = output_path.read_bytes()
            self.assertTrue(first.endswith(b"\n"))
            self.assertEqual(json.loads(first), statistics.analyze_records(_records(), bootstrap_reps=100, seed=7))
            statistics.main([
                str(records_path), "--output", str(output_path),
                "--bootstrap-reps", "100", "--seed", "7",
            ])
            self.assertEqual(first, output_path.read_bytes())


if __name__ == "__main__":
    unittest.main()
