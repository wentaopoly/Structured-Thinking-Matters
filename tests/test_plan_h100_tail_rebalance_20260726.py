import importlib.util
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/plan_h100_tail_rebalance_20260726.py"
SPEC = importlib.util.spec_from_file_location("tail_rebalance", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def job(method, seed, shard, submission_id, *, status="PENDING", cluster="blcr"):
    return {
        "campaign": "campaign",
        "cluster": cluster,
        "driver_exit_code": None,
        "method": method,
        "ray_status": status,
        "seed": seed,
        "shard": shard,
        "submission_id": submission_id,
        "validation_state": "not_collectable",
    }


class TailRebalancePlannerTests(unittest.TestCase):
    def fixture(self):
        live = {
            "jobs": [
                job("structured_enhanced", 42, 0, "structured42s0"),
                job("baseline_enhanced", 42, 3, "baseline42s3"),
                job("baseline_enhanced", 52, 0, "baseline52s0"),
                job(
                    "structured_enhanced",
                    52,
                    3,
                    "running-is-ineligible",
                    status="RUNNING",
                ),
                job(
                    "baseline_enhanced",
                    62,
                    3,
                    "other-cluster-is-ineligible",
                    cluster="petko",
                ),
            ]
        }
        aggregate = {
            "missing_keys": [
                "structured_enhanced/seed=42/shard=0",
                "baseline_enhanced/seed=42/shard=3",
                "baseline_enhanced/seed=52/shard=0",
            ],
            "arms": {
                "structured_enhanced/seed=42": {"missing_shards": [0]},
                "baseline_enhanced/seed=42": {"missing_shards": [3]},
                "baseline_enhanced/seed=52": {"missing_shards": [0, 3]},
                "structured_enhanced/seed=52": {
                    "missing_shards": [0, 1, 2, 3]
                },
            },
        }
        return live, aggregate

    def test_ranks_shard03_arm_completer_first(self):
        live, aggregate = self.fixture()
        rows = MODULE.candidate_rows(live, aggregate)
        self.assertEqual(rows[0]["submission_id"], "baseline42s3")
        self.assertTrue(rows[0]["completes_arm"])
        self.assertTrue(rows[0]["paired_seed_one_shard_each"])
        self.assertEqual(rows[0]["rank"], 1)

    def test_filters_running_other_cluster_and_nonmissing(self):
        live, aggregate = self.fixture()
        rows = MODULE.candidate_rows(live, aggregate)
        self.assertEqual(
            {row["submission_id"] for row in rows},
            {"structured42s0", "baseline42s3", "baseline52s0"},
        )

    def test_zero_free_h100_is_fail_closed(self):
        live, aggregate = self.fixture()
        plan = MODULE.build_plan(
            live, aggregate, target_cluster="UAT", target_free_h100=0
        )
        self.assertEqual(
            plan["decision"], "WAIT_FOR_TARGET_H100_AND_RUN_ALL_LIVE_GATES"
        )
        self.assertFalse(plan["gates"]["target_capacity"]["passed"])
        self.assertFalse(plan["ready_to_submit"])
        self.assertEqual(plan["mutating_capabilities"], [])

    def test_free_h100_still_does_not_authorize_submission(self):
        live, aggregate = self.fixture()
        plan = MODULE.build_plan(
            live, aggregate, target_cluster="UAT", target_free_h100=1
        )
        self.assertTrue(plan["gates"]["target_capacity"]["passed"])
        self.assertFalse(
            plan["gates"]["mandatory_live_pre_stop_checks"]["passed"]
        )
        self.assertFalse(plan["ready_to_submit"])
        self.assertEqual(plan["decision"], "RUN_LIVE_GATES_BEFORE_ANY_STOP")


if __name__ == "__main__":
    unittest.main()
