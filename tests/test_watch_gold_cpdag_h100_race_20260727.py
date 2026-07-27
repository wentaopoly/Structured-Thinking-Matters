import importlib.util
import io
import json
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
    def test_running_job_uses_get_only_and_never_tars_or_stops(self):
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
        self.assertEqual(result["state"], "pending")
        self.assertEqual(request.call_args.args[0].get_method(), "GET")
        remote.assert_not_called()

    def test_wrong_metadata_fails_closed_before_tar(self):
        value = job()
        value["metadata"]["race_id"] = "wrong"
        with tempfile.TemporaryDirectory() as temp:
            with patch.object(watch, "_get_job", return_value=value):
                with patch.object(watch, "_tar_stream") as remote:
                    result = watch.collect_once(
                        canonical=Path(temp) / "canonical",
                        certificate=Path(temp) / "certificate.json",
                    )
        self.assertEqual(result["state"], "invalid")
        self.assertIn("job_metadata_race_id", result["contract_errors"])
        remote.assert_not_called()

    def test_failed_job_is_invalid_and_never_tars(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch.object(
                watch, "_get_job", return_value=job("FAILED", 1)
            ), patch.object(watch, "_tar_stream") as remote:
                result = watch.collect_once(
                    canonical=Path(temp) / "canonical",
                    certificate=Path(temp) / "certificate.json",
                )
        self.assertEqual(result["state"], "invalid")
        remote.assert_not_called()

    def test_safe_tar_then_certificate_is_required(self):
        output = io.BytesIO()
        with tarfile.open(fileobj=output, mode="w") as archive:
            for name in (
                *watch.REQUIRED_RACE_ARTIFACTS,
                "frozen_plan.json",
                "results.json",
                "summary.json",
                "tier_decision.json",
            ):
                info = tarfile.TarInfo(f"./{name}")
                body = b"{}"
                info.size = len(body)
                archive.addfile(info, io.BytesIO(body))
        report = {
            "outcome_evidence": True,
            "validation_errors": [],
            "input_artifact_sha256": {"artifact": "hash"},
        }
        certificate = {
            "race_id": watch.RACE_ID,
            "stop_authorized": True,
            "validation_errors": [],
            "winner": {"submission_id": watch.H100["submission_id"]},
        }
        with tempfile.TemporaryDirectory() as temp:
            canonical = Path(temp) / "canonical"
            cert = Path(temp) / "certificate.json"
            with patch.object(watch, "_get_job", return_value=job("SUCCEEDED", 0)):
                with patch.object(watch, "_tar_stream", return_value=output.getvalue()):
                    with patch(
                        "scripts.watch_gold_cpdag_runs_20260726._validate",
                        return_value=report,
                    ), patch.object(
                        watch,
                        "_certificate_from_canonical",
                        return_value=certificate,
                    ):
                        result = watch.collect_once(
                            canonical=canonical, certificate=cert
                        )
            self.assertEqual(result["state"], "valid")
            self.assertTrue(result["stop_authorized"])
            self.assertTrue(canonical.is_dir())


if __name__ == "__main__":
    unittest.main()
