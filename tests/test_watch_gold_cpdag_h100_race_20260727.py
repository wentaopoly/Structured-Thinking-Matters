import importlib.util
import io
import json
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "h100_race_watch",
    ROOT / "scripts/watch_gold_cpdag_h100_race_20260727.py",
)
watch = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(watch)


def job(status="RUNNING", exit_code=None):
    return {
        "status": status,
        "driver_exit_code": exit_code,
        "metadata": {
            "campaign": watch.H100["campaign"],
            "race_id": watch.RACE_ID,
            "accelerator": "H100",
            "tensor_parallel_size": "1",
        },
    }


class H100RaceCollectorTests(unittest.TestCase):
    def test_direct_script_help_works_from_repo_root(self):
        completed = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts/watch_gold_cpdag_h100_race_20260727.py"),
                "--help",
            ],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("--interval-seconds", completed.stdout)

    def test_every_invocation_is_disabled_without_network_tar_or_stop(self):
        response = Mock()
        response.read.return_value = json.dumps(job()).encode()
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        with tempfile.TemporaryDirectory() as temp:
            with patch.object(watch, "urlopen", return_value=response) as request:
                with patch.object(watch.subprocess, "run") as remote:
                    result = watch.collect_once(
                        canonical=Path(temp) / "canonical",
                        certificate=Path(temp) / "certificate.json",
                    )
        self.assertEqual(result["state"], "disabled")
        self.assertFalse(result["winner_authority"])
        request.assert_not_called()
        remote.assert_not_called()

    def test_wrong_metadata_cannot_reenable_old_watcher(self):
        value = job()
        value["metadata"]["race_id"] = "wrong"
        with tempfile.TemporaryDirectory() as temp:
            with patch.object(watch, "_get_job", return_value=value):
                with patch.object(watch, "_tar_stream") as remote:
                    result = watch.collect_once(
                        canonical=Path(temp) / "canonical",
                        certificate=Path(temp) / "certificate.json",
                    )
        self.assertEqual(result["state"], "disabled")
        remote.assert_not_called()

    def test_failed_job_cannot_reenable_old_watcher(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch.object(
                watch, "_get_job", return_value=job("FAILED", 1)
            ), patch.object(watch, "_tar_stream") as remote:
                result = watch.collect_once(
                    canonical=Path(temp) / "canonical",
                    certificate=Path(temp) / "certificate.json",
                )
        self.assertEqual(result["state"], "disabled")
        remote.assert_not_called()

    def test_cache_and_certificate_paths_are_never_touched_or_mutated(self):
        with tempfile.TemporaryDirectory() as temp:
            canonical = Path(temp) / "canonical"
            cert = Path(temp) / "certificate.json"
            canonical.mkdir()
            (canonical / "old").write_text("preserve")
            cert.write_text("preserve")
            with patch.object(watch, "_canonical_cache") as cache, patch.object(
                watch, "_certificate_from_canonical"
            ) as certificate, patch.object(watch, "_tar_stream") as tar:
                result = watch.collect_once(canonical=canonical, certificate=cert)
            self.assertEqual(result["state"], "disabled")
            cache.assert_not_called(); certificate.assert_not_called(); tar.assert_not_called()
            self.assertEqual((canonical / "old").read_text(), "preserve")
            self.assertEqual(cert.read_text(), "preserve")

    def test_run_once_does_not_update_legacy_status(self):
        with tempfile.TemporaryDirectory() as temp:
            status = Path(temp) / "legacy.json"
            status.write_text("preserve")
            with patch.object(watch, "STATUS_PATH", status):
                result = watch.run_once()
            self.assertEqual(result["h100"]["state"], "disabled")
            self.assertEqual(status.read_text(), "preserve")


if __name__ == "__main__":
    unittest.main()
