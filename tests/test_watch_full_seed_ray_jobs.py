import base64
import csv
import gzip
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/watch_full_seed_ray_jobs.py"
SPEC = importlib.util.spec_from_file_location("watch_full_seed_ray_jobs", SCRIPT)
watcher = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules[SPEC.name] = watcher
SPEC.loader.exec_module(watcher)


class WatchFullSeedRayJobsTests(unittest.TestCase):
    def test_authoritative_matrix_is_complete_and_read_only_ids_are_exact(self):
        self.assertEqual(len(watcher.JOBS), 24)
        self.assertEqual({job.shard for job in watcher.JOBS}, {0, 1, 2, 3})
        self.assertEqual(
            len({(job.method, job.seed, job.shard) for job in watcher.JOBS}),
            24,
        )
        self.assertEqual(
            {job.submission_id for job in watcher.JOBS if job.shard == 3},
            {
                f"raysubmit_Q35H100S03V5C{arm}{seed}"
                for arm in ("B", "S")
                for seed in (42, 52, 62)
            },
        )
        self.assertEqual(
            {
                job.submission_id
                for job in watcher.JOBS
                if job.shard == 2 and job.seed == 42
            },
            {"raysubmit_syp6HBdE9n6Jz3LG", "raysubmit_qmijcw6vv3A6X6XK"},
        )
        self.assertFalse(
            {
                "raysubmit_jG8gqHyd1NBp52NC",
                "raysubmit_GAYa7zxB8wtUzdg7",
            }
            & {job.submission_id for job in watcher.JOBS}
        )

    def test_validation_accepts_matching_payload_and_rejects_rowwise_drift(self):
        spec = next(job for job in watcher.JOBS if job.submission_id == "raysubmit_NWLgNz3gqNxEJHSA")
        shard = {"records": 2, "labels": [0, 1], "num_variables": [2, 3], "sha256": "shard-hash"}
        job = {
            "status": "SUCCEEDED", "submission_id": spec.submission_id, "driver_exit_code": 0,
            "metadata": {"campaign": spec.campaign, "accelerator": "H100",
                         "method": spec.method, "seed": "42", "shard": "00", "model_revision": watcher.MODEL_REVISION,
                         "dataset_sha256": watcher.FULL_DATASET_SHA256, "shard_sha256": "shard-hash"},
        }
        compact = {"labels": [0, 1], "predictions": [0, 1], "num_variables": [2, 3]}
        encoded = base64.b64encode(gzip.compress(json.dumps(compact).encode())).decode()
        evaluation = {
            "evaluation": {"n_samples": 2, "accuracy": 1.0},
            "metadata": {"method": spec.method, "seed": 42, "dataset": watcher.DATASET_NAME,
                         "dataset_path": "datasets/corr2cause_shards/attested_fullid_weighted4/shard_00.csv", "n_samples": 2,
                         "model": {"model_revision": watcher.MODEL_REVISION}},
        }
        logs = "\n".join(("S3_SYNC_SUMMARY_BEGIN", json.dumps({"reason": "periodic", "error_count": 1}), "S3_SYNC_SUMMARY_END",
                            "FINAL_EVALUATION_JSON_BEGIN", json.dumps(evaluation), "FINAL_EVALUATION_JSON_END",
                            "FINAL_COMPACT_PREDICTIONS_GZ_B64_BEGIN", encoded, "FINAL_COMPACT_PREDICTIONS_GZ_B64_END",
                            "S3_SYNC_SUMMARY_BEGIN", json.dumps({"reason": "success_final", "error_count": 0}), "S3_SYNC_SUMMARY_END"))
        _, _, errors, _ = watcher._validate_completed_job(spec, job, logs, shard)
        self.assertEqual(errors, [])
        compact["num_variables"] = [2, 99]
        encoded = base64.b64encode(gzip.compress(json.dumps(compact).encode())).decode()
        bad_logs = logs.replace(logs.split("FINAL_COMPACT_PREDICTIONS_GZ_B64_BEGIN\n", 1)[1].split("\nFINAL_COMPACT", 1)[0], encoded)
        _, _, errors, _ = watcher._validate_completed_job(spec, job, bad_logs, shard)
        self.assertTrue(any("num_variables" in error for error in errors))
        job["metadata"]["campaign"] = "wrong-campaign"
        _, _, errors, _ = watcher._validate_completed_job(spec, job, logs, shard)
        self.assertTrue(any("campaign" in error for error in errors))

    def test_load_shards_counts_csv_records_not_physical_lines(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for shard in range(4):
                with (root / f"shard_{shard:02d}.csv").open("w", newline="") as handle:
                    writer = csv.DictWriter(handle, fieldnames=("input", "label", "num_variables"))
                    writer.writeheader()
                    for index in range(291 if shard >= 2 else 290):
                        writer.writerow({"input": "one\ntwo", "label": index % 2, "num_variables": 2})
            shards = watcher.load_shards(root)
        self.assertEqual(sum(item["records"] for item in shards.values()), 1162)
        self.assertEqual(shards[3]["records"], 291)

    def test_invalid_succeeded_fetch_does_not_overwrite_canonical_evidence(self):
        spec = next(job for job in watcher.JOBS if job.submission_id == "raysubmit_NWLgNz3gqNxEJHSA")
        shard = {"records": 2, "labels": [0, 1], "num_variables": [2, 3], "sha256": "shard-hash"}
        job = {
            "status": "SUCCEEDED",
            "submission_id": spec.submission_id,
            "driver_exit_code": 0,
            "metadata": {
                "campaign": spec.campaign,
                "accelerator": "H100",
                "method": spec.method,
                "seed": "42",
                "shard": "00",
                "model_revision": watcher.MODEL_REVISION,
                "dataset_sha256": watcher.FULL_DATASET_SHA256,
                "shard_sha256": "shard-hash",
            },
        }
        with tempfile.TemporaryDirectory() as temp:
            collected = Path(temp)
            canonical = collected / spec.cluster / spec.submission_id / "job.log"
            canonical.parent.mkdir(parents=True)
            canonical.write_text("known-good")
            with (
                mock.patch.object(watcher, "COLLECTED_DIR", collected),
                mock.patch.object(watcher, "_fetch_json", return_value=job),
                mock.patch.object(watcher, "_fetch_logs", return_value="truncated"),
            ):
                record = watcher.collect_one(spec, {spec.shard: shard}, timeout=1)
            self.assertEqual(record["validation_state"], "invalid")
            self.assertEqual(canonical.read_text(), "known-good")

    def test_valid_canonical_cache_avoids_remote_log_download(self):
        spec = next(job for job in watcher.JOBS if job.submission_id == "raysubmit_NWLgNz3gqNxEJHSA")
        shard = {"records": 2, "labels": [0, 1], "num_variables": [2, 3], "sha256": "shard-hash"}
        job = {
            "status": "SUCCEEDED",
            "submission_id": spec.submission_id,
            "driver_exit_code": 0,
            "metadata": {
                "campaign": spec.campaign,
                "accelerator": "H100",
                "method": spec.method,
                "seed": "42",
                "shard": "00",
                "model_revision": watcher.MODEL_REVISION,
                "dataset_sha256": watcher.FULL_DATASET_SHA256,
                "shard_sha256": "shard-hash",
            },
        }
        compact = {"labels": [0, 1], "predictions": [0, 1], "num_variables": [2, 3]}
        encoded = base64.b64encode(gzip.compress(json.dumps(compact).encode())).decode()
        evaluation = {
            "evaluation": {"n_samples": 2, "accuracy": 1.0, "f1_yes": 1.0},
            "metadata": {
                "method": spec.method,
                "seed": 42,
                "dataset": watcher.DATASET_NAME,
                "dataset_path": "datasets/corr2cause_shards/attested_fullid_weighted4/shard_00.csv",
                "n_samples": 2,
                "model": {"model_revision": watcher.MODEL_REVISION},
            },
        }
        logs = "\n".join((
            "FINAL_EVALUATION_JSON_BEGIN", json.dumps(evaluation), "FINAL_EVALUATION_JSON_END",
            "FINAL_COMPACT_PREDICTIONS_GZ_B64_BEGIN", encoded,
            "FINAL_COMPACT_PREDICTIONS_GZ_B64_END",
            "S3_SYNC_SUMMARY_BEGIN", json.dumps({"reason": "success_final", "error_count": 0}),
            "S3_SYNC_SUMMARY_END",
        ))
        with tempfile.TemporaryDirectory() as temp:
            collected = Path(temp)
            canonical = collected / spec.cluster / spec.submission_id / "job.log"
            canonical.parent.mkdir(parents=True)
            canonical.write_text(logs)
            with (
                mock.patch.object(watcher, "COLLECTED_DIR", collected),
                mock.patch.object(watcher, "_fetch_json", return_value=job),
                mock.patch.object(watcher, "_fetch_logs") as fetch_logs,
            ):
                record = watcher.collect_one(spec, {spec.shard: shard}, timeout=1)
            fetch_logs.assert_not_called()
            self.assertEqual(record["validation_state"], "valid")
            self.assertEqual(record["collection_source"], "cached_canonical")


if __name__ == "__main__":
    unittest.main()
