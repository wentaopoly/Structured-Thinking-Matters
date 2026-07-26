import importlib.util
import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "guard_superseded_full_seed_jobs_20260726.py"
SPEC = importlib.util.spec_from_file_location("superseded_guard", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)

WATCH_SCRIPT = ROOT / "scripts" / "watch_full_seed_ray_jobs.py"
WATCH_SPEC = importlib.util.spec_from_file_location("full_seed_watch", WATCH_SCRIPT)
WATCH_MODULE = importlib.util.module_from_spec(WATCH_SPEC)
assert WATCH_SPEC.loader is not None
sys.modules[WATCH_SPEC.name] = WATCH_MODULE
WATCH_SPEC.loader.exec_module(WATCH_MODULE)


class SupersededGuardTests(unittest.TestCase):
    def test_scope_is_exact_and_unique(self):
        jobs = MODULE.SUPERSEDED_JOBS
        ids = [job["submission_id"] for job in jobs]
        self.assertEqual(len(ids), 18)
        self.assertEqual(len(set(ids)), 18)
        self.assertEqual(sum(job["cluster"] == "blcr" for job in jobs), 12)
        self.assertEqual(sum(job["cluster"] == "petko" for job in jobs), 6)
        self.assertTrue(all(job["dashboard"] in {"http://127.0.0.1:18267", "http://127.0.0.1:18268"} for job in jobs))

    def test_allowlist_matches_frozen_manifests_and_excludes_authoritative_jobs(self):
        evidence_dir = (
            ROOT / "experiments" / "rebuttal_20260726" / "full_seed_matched"
        )
        origin = json.loads(
            (
                evidence_dir
                / "qwen35-attested-fullid-fc05daec-20260726-v3-blcr-head.launch.json"
            ).read_text()
        )
        petko = json.loads(
            (
                evidence_dir
                / "qwen35-attested-fullid-fc05daec-20260726-v4b-petko-h100.launch.json"
            ).read_text()
        )
        expected_blcr = {
            job["submission_id"]
            for job in origin["jobs"]
            if int(job["shard"]) in {1, 2}
        }
        expected_petko = {
            job["submission_id"]
            for job in petko["jobs"]
            if int(job["shard"]) == 2
        }
        actual_blcr = {
            job["submission_id"]
            for job in MODULE.SUPERSEDED_JOBS
            if job["cluster"] == "blcr"
        }
        actual_petko = {
            job["submission_id"]
            for job in MODULE.SUPERSEDED_JOBS
            if job["cluster"] == "petko"
        }
        authoritative = {job.submission_id for job in WATCH_MODULE.JOBS}
        self.assertEqual(actual_blcr, expected_blcr)
        self.assertEqual(actual_petko, expected_petko)
        self.assertTrue((actual_blcr | actual_petko).isdisjoint(authoritative))

    def test_enforce_stops_only_pending_or_running(self):
        calls = []

        def requester(url, method, timeout):
            calls.append((url, method, timeout))
            if method == "POST":
                return {"stopped": True}
            index = next(
                i for i, job in enumerate(MODULE.SUPERSEDED_JOBS)
                if job["submission_id"] in url
            )
            status = ("PENDING", "RUNNING", "STOPPED")[index % 3]
            return {"status": status, "driver_info": None}

        result = MODULE.inspect_once(enforce=True, timeout=2.0, requester=requester)
        expected_stops = sum(
            ("PENDING", "RUNNING", "STOPPED")[i % 3] in MODULE.STOPPABLE_STATUSES
            for i in range(18)
        )
        posts = [call for call in calls if call[1] == "POST"]
        self.assertEqual(result["counts"]["jobs"], 18)
        self.assertEqual(result["counts"]["stop_attempted"], expected_stops)
        self.assertEqual(result["counts"]["stop_accepted"], expected_stops)
        self.assertEqual(len(posts), expected_stops)
        self.assertTrue(all(call[0].endswith("/stop") for call in posts))

    def test_observe_only_never_posts(self):
        calls = []

        def requester(url, method, timeout):
            calls.append((url, method, timeout))
            return {"status": "RUNNING", "driver_info": {"id": "driver"}}

        result = MODULE.inspect_once(enforce=False, timeout=1.0, requester=requester)
        self.assertEqual(result["counts"]["stop_attempted"], 0)
        self.assertEqual(result["counts"]["drivers_present"], 18)
        self.assertTrue(all(method == "GET" for _, method, _ in calls))


if __name__ == "__main__":
    unittest.main()
