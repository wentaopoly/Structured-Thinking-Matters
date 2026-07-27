import csv
import hashlib
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "analysis/aggregate_full_seed_matched_20260726.py"
SPEC = importlib.util.spec_from_file_location("full_seed_aggregate", SCRIPT)
aggregate = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules[SPEC.name] = aggregate
SPEC.loader.exec_module(aggregate)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class AggregateFullSeedTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.old = {name: getattr(aggregate, name) for name in ("METHODS", "SEEDS", "N_TOTAL", "DATASET_SHA256", "JOBS")}
        self._make_data()

    def tearDown(self):
        for name, value in self.old.items():
            setattr(aggregate, name, value)
        self.temp.cleanup()

    def _make_data(self, ids=(0, 1, 2, 3)):
        data = self.root / "datasets/corr2cause"
        shards = self.root / "datasets/corr2cause_shards/attested_fullid_weighted4"
        data.mkdir(parents=True, exist_ok=True); shards.mkdir(parents=True, exist_ok=True)
        labels = [0, 1, 0, 1]
        with (data / "test.csv").open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=("input", "label", "num_variables", "template")); writer.writeheader()
            for index, label in enumerate(labels): writer.writerow({"input": str(index), "label": label, "num_variables": 2, "template": "x"})
        for shard, index in enumerate(ids):
            with (shards / f"shard_{shard:02d}.csv").open("w", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=("input", "label", "num_variables", "orig_index")); writer.writeheader()
                writer.writerow({"input": str(index), "label": labels[index], "num_variables": 2, "orig_index": index})
        aggregate.N_TOTAL = 4
        aggregate.DATASET_SHA256 = sha(data / "test.csv")

    def _configure(self, seeds=(42,), methods=("baseline_enhanced", "structured_enhanced")):
        aggregate.METHODS, aggregate.SEEDS = methods, seeds
        aggregate.JOBS = {}
        for seed in seeds:
            for method in methods:
                for shard in range(4):
                    job = f"job-{method}-{seed}-{shard}"
                    aggregate.JOBS[job] = {
                        "cluster": "test",
                        "campaign": "test-campaign",
                        "method": method,
                        "seed": seed,
                        "shard": shard,
                    }

    def _write_job(self, job, predictions=None, bad_label=False, status_method=None):
        spec = aggregate.JOBS[job]; shard = spec["shard"]
        frozen_path = self.root / "datasets/corr2cause_shards/attested_fullid_weighted4" / f"shard_{shard:02d}.csv"
        with frozen_path.open() as handle: frozen = next(csv.DictReader(handle))
        label = int(frozen["label"])
        job_dir = self.root / "experiments/rebuttal_20260726/full_seed_matched/collected/test" / job
        job_dir.mkdir(parents=True, exist_ok=True)
        prediction = label if predictions is None else predictions[shard]
        compact = {"labels": [1 - label if bad_label else label], "predictions": [prediction], "num_variables": [2]}
        status = {
            "status": "SUCCEEDED",
            "driver_exit_code": 0,
            "submission_id": job,
            "metadata": {
                "campaign": spec["campaign"],
                "accelerator": "H100",
                "method": status_method or spec["method"],
                "seed": str(spec["seed"]),
                "shard": f"{shard:02d}",
                "model_revision": aggregate.MODEL_REVISION,
                "dataset_sha256": aggregate.DATASET_SHA256,
                "shard_sha256": sha(frozen_path),
            },
        }
        final = {
            "evaluation": {"n_samples": 1, "accuracy": float(prediction == label)},
            "metadata": {
                "method": spec["method"],
                "seed": spec["seed"],
                "dataset": aggregate.DATASET_NAME,
                "dataset_path": f"datasets/corr2cause_shards/attested_fullid_weighted4/shard_{shard:02d}.csv",
                "model": {"model_revision": aggregate.MODEL_REVISION},
            },
        }
        summary = {"validation_state": "valid", "job_id": job}
        (job_dir / "status.txt").write_text(json.dumps(status))
        for name, payload in (("compact_predictions.json", compact), ("status.json", status), ("final_evaluation.json", final), ("summary.json", summary)):
            (job_dir / name).write_text(json.dumps(payload))

    def test_production_job_map_uses_authoritative_uat_seed52_62_successors(self):
        expected = {
            "raysubmit_bHk66ULZRw14wUDj": ("baseline_enhanced", 52),
            "raysubmit_bah67x46QGw1gRYA": ("structured_enhanced", 52),
            "raysubmit_brip1ACFQZ3F9vjD": ("baseline_enhanced", 62),
            "raysubmit_ueQuJK5pTbq1x1fb": ("structured_enhanced", 62),
        }
        for job_id, (method, seed) in expected.items():
            spec = self.old["JOBS"][job_id]
            self.assertEqual(spec["cluster"], "uat")
            self.assertEqual(spec["shard"], 2)
            self.assertEqual(spec["method"], method)
            self.assertEqual(spec["seed"], seed)
            self.assertEqual(
                spec["campaign"],
                "qwen35-attested-fullid-fc05daec-20260726-v7-uat-h100-reclaim-s02s5262",
            )
        self.assertEqual(len(self.old["JOBS"]), 24)

    def test_production_job_map_uses_seed42_structured_shard0_replacement(self):
        replacement = self.old["JOBS"]["raysubmit_Q35H100REC42S00V10"]
        self.assertEqual(replacement["cluster"], "blcr")
        self.assertEqual(replacement["shard"], 0)
        self.assertEqual(replacement["method"], "structured_enhanced")
        self.assertEqual(replacement["seed"], 42)
        self.assertEqual(
            replacement["campaign"],
            "qwen35-attested-fullid-fc05daec-20260726-v10-"
            "blcr-h100-failed-recovery-s42s00",
        )
        self.assertNotIn("raysubmit_rDdrn1AKYzU1KZir", self.old["JOBS"])

    def test_production_job_map_uses_seed52_structured_shard3_replacement(self):
        replacement = self.old["JOBS"]["raysubmit_Q35H100REC52S03V11"]
        self.assertEqual(replacement["cluster"], "uat")
        self.assertEqual(replacement["shard"], 3)
        self.assertEqual(replacement["method"], "structured_enhanced")
        self.assertEqual(replacement["seed"], 52)
        self.assertEqual(
            replacement["campaign"],
            "qwen35-attested-fullid-fc05daec-20260726-v11-"
            "uat-h100-failed-recovery-s52s03",
        )
        self.assertNotIn("raysubmit_Q35H100S03V5CS52", self.old["JOBS"])

    def test_production_job_map_uses_seed52_baseline_shard3_replacement(self):
        replacement = self.old["JOBS"]["raysubmit_Q35H100RECB52S03V12"]
        self.assertEqual(replacement["cluster"], "uat")
        self.assertEqual(replacement["shard"], 3)
        self.assertEqual(replacement["method"], "baseline_enhanced")
        self.assertEqual(replacement["seed"], 52)
        self.assertEqual(
            replacement["campaign"],
            "qwen35-attested-fullid-fc05daec-20260726-v12-"
            "uat-h100-failed-recovery-b52s03",
        )
        self.assertNotIn("raysubmit_Q35H100S03V5CB52", self.old["JOBS"])

    def test_production_job_map_uses_seed52_baseline_shard0_replacement(self):
        replacement = self.old["JOBS"]["raysubmit_Q35H100RECB52S00V13"]
        self.assertEqual(replacement["cluster"], "blcr")
        self.assertEqual(replacement["shard"], 0)
        self.assertEqual(replacement["method"], "baseline_enhanced")
        self.assertEqual(replacement["seed"], 52)
        self.assertEqual(
            replacement["campaign"],
            "qwen35-attested-fullid-fc05daec-20260726-v13-"
            "blcr-h100-failed-recovery-b52s00",
        )
        self.assertNotIn("raysubmit_cnwkPgkMsD3cruyn", self.old["JOBS"])

    def test_production_job_map_uses_seed62_baseline_shard0_replacement(self):
        replacement = self.old["JOBS"]["raysubmit_Q35H100RECB62S00V15"]
        self.assertEqual(replacement["cluster"], "blcr")
        self.assertEqual(replacement["shard"], 0)
        self.assertEqual(replacement["method"], "baseline_enhanced")
        self.assertEqual(replacement["seed"], 62)
        self.assertEqual(
            replacement["campaign"],
            "qwen35-attested-fullid-fc05daec-20260726-v15-"
            "blcr-h100-gccfix-b62s00",
        )
        self.assertNotIn("raysubmit_hcJAtyDfBtSUj7ap", self.old["JOBS"])

    def test_production_job_map_uses_seed62_structured_shard3_replacement(self):
        replacement = self.old["JOBS"]["raysubmit_Q35H100REC62S03V16"]
        self.assertEqual(replacement["cluster"], "uat")
        self.assertEqual(replacement["shard"], 3)
        self.assertEqual(replacement["method"], "structured_enhanced")
        self.assertEqual(replacement["seed"], 62)
        self.assertEqual(
            replacement["campaign"],
            "qwen35-attested-fullid-fc05daec-20260727-v16-"
            "uat-h100-recovery-s62s03",
        )
        self.assertNotIn("raysubmit_Q35H100S03V5CS62", self.old["JOBS"])

    def _live(self, job_ids, overrides=None):
        overrides = overrides or {}
        records = []
        for job in job_ids:
            spec = aggregate.JOBS[job]
            record = {
                "submission_id": job,
                "cluster": spec["cluster"],
                "campaign": spec["campaign"],
                "method": spec["method"],
                "seed": spec["seed"],
                "shard": spec["shard"],
                "ray_status": "SUCCEEDED",
                "driver_exit_code": 0,
                "validation_state": "valid",
                "validation_errors": [],
            }
            record.update(overrides.get(job, {})); records.append(record)
        collected = self.root / "experiments/rebuttal_20260726/full_seed_matched/collected"
        collected.mkdir(parents=True, exist_ok=True)
        frozen = self.root / "datasets/corr2cause_shards/attested_fullid_weighted4"
        shard_attestation = {str(shard): {"records": 1, "sha256": sha(frozen / f"shard_{shard:02d}.csv")} for shard in range(4)}
        payload = {"expected": {"model_revision": aggregate.MODEL_REVISION, "dataset_sha256": aggregate.DATASET_SHA256, "unique_shard_records": 4, "shards": shard_attestation}, "jobs": records}
        (collected / "live_collection_status.json").write_text(json.dumps(payload))

    def test_current_partial_status_does_not_publish_full_outcome(self):
        self._configure()
        job = next(iter(aggregate.JOBS)); self._write_job(job); self._live([job])
        result = aggregate.build_aggregate(self.root)
        self.assertFalse(result["outcome_evidence"])
        self.assertFalse(result["arms"]["baseline_enhanced/seed=42"]["complete"])
        self.assertGreater(len(result["missing_keys"]), 0)

    def test_four_shards_reconstruct_metrics_from_predictions(self):
        self._configure(methods=("baseline_enhanced",))
        jobs = list(aggregate.JOBS)
        for job in jobs: self._write_job(job, predictions=[0, 1, 1, 0])
        self._live(jobs)
        result = aggregate.build_aggregate(self.root)
        arm = result["arms"]["baseline_enhanced/seed=42"]
        self.assertTrue(result["outcome_evidence"])
        self.assertTrue(arm["complete"])
        self.assertEqual(arm["metrics"]["confusion"], {"tn": 1, "fp": 1, "fn": 1, "tp": 1})
        self.assertEqual(arm["metrics"]["prediction_distribution"], {"no": 2, "yes": 2})
        self.assertEqual(arm["metrics"]["macro_f1"], 0.5)

    def test_duplicate_or_missing_frozen_id_fails_closed(self):
        self._make_data(ids=(0, 1, 1, 3)); self._configure(methods=("baseline_enhanced",))
        jobs = list(aggregate.JOBS)
        for job in jobs: self._write_job(job)
        self._live(jobs)
        result = aggregate.build_aggregate(self.root)
        self.assertFalse(result["outcome_evidence"])
        self.assertTrue(result["validation_errors"])

    def test_label_mismatch_and_method_mix_are_rejected(self):
        self._configure(methods=("baseline_enhanced",))
        jobs = list(aggregate.JOBS)
        for job in jobs: self._write_job(job)
        self._write_job(jobs[0], bad_label=True)
        self._live(jobs, {jobs[1]: {"method": "structured_enhanced"}})
        result = aggregate.build_aggregate(self.root)
        arm = result["arms"]["baseline_enhanced/seed=42"]
        self.assertFalse(result["outcome_evidence"])
        self.assertEqual(len(arm["invalid_shards"]), 2)

    def test_three_seed_summary_requires_all_three_seeds(self):
        self._configure(seeds=(42, 52, 62))
        # Fully attest two seeds only; no three-seed summary may be emitted.
        jobs = [job for job, spec in aggregate.JOBS.items() if spec["seed"] in (42, 52)]
        for job in jobs: self._write_job(job)
        self._live(jobs)
        result = aggregate.build_aggregate(self.root)
        self.assertFalse(result["outcome_evidence"])
        self.assertFalse(result["three_seed_summary"]["complete"])
        self.assertNotIn("structured_minus_baseline", result["three_seed_summary"])

    def test_complete_three_seed_matrix_emits_seed_summary_and_pairs(self):
        self._configure(seeds=(42, 52, 62))
        jobs = list(aggregate.JOBS)
        for job in jobs:
            self._write_job(job)
        self._live(jobs)
        result = aggregate.build_aggregate(self.root)
        self.assertTrue(result["outcome_evidence"])
        self.assertTrue(result["three_seed_summary"]["complete"])
        self.assertEqual(set(result["matched_by_seed"]), {"42", "52", "62"})
        self.assertEqual(
            result["three_seed_summary"]["structured_minus_baseline"]["yes_f1"]["mean"],
            0.0,
        )

    def test_duplicate_json_key_and_missing_prediction_fail_closed(self):
        duplicate = self.root / "duplicate.json"
        duplicate.write_text('{"x": 1, "x": 2}')
        with self.assertRaises(aggregate.ValidationError):
            aggregate.load_json(duplicate)

        self._configure(methods=("baseline_enhanced",))
        jobs = list(aggregate.JOBS)
        for job in jobs:
            self._write_job(job)
        compact = (
            self.root
            / "experiments/rebuttal_20260726/full_seed_matched/collected/test"
            / jobs[0]
            / "compact_predictions.json"
        )
        payload = json.loads(compact.read_text())
        payload["predictions"] = []
        compact.write_text(json.dumps(payload))
        self._live(jobs)
        result = aggregate.build_aggregate(self.root)
        self.assertFalse(result["outcome_evidence"])
        self.assertTrue(result["arms"]["baseline_enhanced/seed=42"]["invalid_shards"])

    def test_invalid_candidate_cannot_overwrite_valid_canonical(self):
        output = self.root / "aggregate.json"
        valid = {"outcome_evidence": True, "sentinel": "good"}
        output.write_text(json.dumps(valid))
        self.assertFalse(aggregate.publish({"outcome_evidence": False, "sentinel": "bad"}, output))
        self.assertEqual(json.loads(output.read_text()), valid)


if __name__ == "__main__":
    unittest.main()
