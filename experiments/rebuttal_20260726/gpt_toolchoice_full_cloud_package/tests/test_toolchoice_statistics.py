import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from toolchoice_statistics import (
    PairedRecord,
    paired_summary,
    precision_grid,
    unknown_sensitivity,
    validate_records,
)


class StatisticsTests(unittest.TestCase):
    def test_primary_metrics_and_deterministic_bootstrap(self):
        records = (
            PairedRecord("1", 1, 0, 1, "a"), PairedRecord("2", 0, 0, 1, "a"),
            PairedRecord("3", 1, 1, 0, "b"), PairedRecord("4", 0, 1, 0, "b"),
        )
        result = paired_summary(records, ("1", "2", "3", "4"), bootstrap_samples=300, seed=7)
        self.assertTrue(result.ok, result.message)
        self.assertEqual(result.value.accuracy_difference, 0.5)
        self.assertEqual(result.value.bootstrap_ci, paired_summary(records, ("1", "2", "3", "4"), bootstrap_samples=300, seed=7).value.bootstrap_ci)
        self.assertEqual(result.value.mcnemar_p_value, 0.5)
        self.assertIn(0.01, result.value.sensitivity)
        self.assertIn("auto", result.value.yes_metrics)
        self.assertEqual(set(result.value.strata), {"a", "b"})
        self.assertIn(3, precision_grid(result.value))

    def test_duplicate_missing_wrong_ids_fail_closed(self):
        record = PairedRecord("1", 1, 0, 1, "a")
        for records, expected in (((record, record), ("1",)), ((record,), ("1", "2")),
                                  ((record,), ("x",))):
            self.assertFalse(validate_records(records, expected).ok)

    def test_equivalence_boundary_requires_ci_inside_half_point(self):
        records = tuple(PairedRecord(str(i), 1, 1, 1, "x") for i in range(20))
        result = paired_summary(records, tuple(str(i) for i in range(20)), bootstrap_samples=50, seed=1)
        self.assertTrue(result.value.equivalent_0_5pp)

    def test_bad_bootstrap_parameters_fail_closed(self):
        records = (PairedRecord("1", 1, 1, 1, "x"),)
        self.assertFalse(paired_summary(records, ("1",), bootstrap_samples=0).ok)
        self.assertFalse(paired_summary(records, ("1",), seed=True).ok)

    def test_unknown_observed_tie_is_not_equivalent_under_extremes(self):
        records = (
            PairedRecord("1", 1, 1, 1, "x"),
            PairedRecord("2", 1, 1, 1, "x"),
        )
        result = unknown_sensitivity(
            records, ("1", "2"), auto_unknown_ids=("1",),
            forced_unknown_ids=("2",), bootstrap_samples=20, seed=3,
        )
        self.assertTrue(result.ok, result.message)
        self.assertEqual(result.value.lower.accuracy_difference, -0.5)
        self.assertEqual(result.value.upper.accuracy_difference, 0.5)
        self.assertFalse(result.value.equivalent_0_5pp)

    def test_unknown_patterns_and_extreme_assignments(self):
        records = tuple(PairedRecord(str(index), 1, 1, 1, "x") for index in range(4))
        result = unknown_sensitivity(
            records, ("0", "1", "2", "3"), auto_unknown_ids=("1", "3"),
            forced_unknown_ids=("2", "3"), bootstrap_samples=20, seed=4,
        )
        self.assertTrue(result.ok, result.message)
        self.assertEqual(dict(result.value.patterns), {
            "neither": 1, "auto_only": 1, "forced_only": 1, "both": 1,
        })
        self.assertEqual(result.value.lower.accuracy_difference, -0.5)
        self.assertEqual(result.value.upper.accuracy_difference, 0.5)

    def test_unknown_extremes_assign_correctness_for_zero_gold(self):
        records = (PairedRecord("zero", 0, 0, 0, "x"),)
        result = unknown_sensitivity(
            records, ("zero",), auto_unknown_ids=("zero",),
            forced_unknown_ids=(), bootstrap_samples=9, seed=10,
        )
        self.assertTrue(result.ok, result.message)
        self.assertEqual(result.value.lower.accuracy_difference, -1.0)
        self.assertEqual(result.value.upper.accuracy_difference, 0.0)

    def test_single_unknown_has_deterministic_extreme_interval(self):
        records = (PairedRecord("one", 1, 1, 1, "x"),)
        result = unknown_sensitivity(
            records, ("one",), auto_unknown_ids=("one",),
            forced_unknown_ids=(), bootstrap_samples=9, seed=11,
        )
        self.assertTrue(result.ok, result.message)
        self.assertEqual(result.value.lower.bootstrap_ci, (-1.0, -1.0))
        self.assertEqual(result.value.upper.bootstrap_ci, (0.0, 0.0))
        self.assertEqual(result.value.interval, (-1.0, 0.0))

    def test_no_unknown_is_exact_primary_regression(self):
        records = (
            PairedRecord("1", 1, 0, 1, "x"),
            PairedRecord("2", 0, 1, 1, "x"),
        )
        primary = paired_summary(records, ("1", "2"), bootstrap_samples=50, seed=12)
        sensitivity = unknown_sensitivity(
            records, ("1", "2"), auto_unknown_ids=(), forced_unknown_ids=(),
            bootstrap_samples=50, seed=12,
        )
        self.assertTrue(primary.ok and sensitivity.ok)
        self.assertEqual(sensitivity.value.lower, primary.value)
        self.assertEqual(sensitivity.value.upper, primary.value)
        self.assertEqual(sensitivity.value.equivalent_0_5pp, primary.value.equivalent_0_5pp)


if __name__ == "__main__":
    unittest.main()
