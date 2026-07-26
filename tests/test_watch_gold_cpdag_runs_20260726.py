import io
import importlib.util
import json
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("gold_watch", ROOT / "scripts/watch_gold_cpdag_runs_20260726.py")
watch = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(watch)


def tar_bytes(members):
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w") as archive:
        for name, data, kind in members:
            item = tarfile.TarInfo(name)
            if kind == "symlink":
                item.type = tarfile.SYMTYPE
                item.linkname = "elsewhere"
                archive.addfile(item)
            else:
                item.size = len(data)
                archive.addfile(item, io.BytesIO(data))
    return output.getvalue()


def seed62_archive_bytes(*, seed=62, tensor_parallel_size=2, runner_exit="0"):
    frozen_ids = json.loads(
        (ROOT / "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed42/frozen_plan.json").read_text()
    )["tier_ids"]
    plan = {
        "dataset_sha256": watch.NEXTRON_SEED62_CONTRACT["dataset_sha256"],
        "oracle_sha256": watch.NEXTRON_SEED62_CONTRACT["oracle_sha256"],
        "decoder": {
            "seed": seed,
            "tensor_parallel_size": tensor_parallel_size,
            "model_revision": watch.NEXTRON_SEED62_CONTRACT["model_revision"],
        },
        "tier_id_hashes": {"128": watch.NEXTRON_SEED62_CONTRACT["tier_id_hash"]},
        "tier_ids": frozen_ids,
    }
    artifacts = [
        ("output/gold_cpdag_decomposition/frozen_plan.json", json.dumps(plan).encode(), "file"),
        ("output/gold_cpdag_decomposition/results.json", b"{}", "file"),
        ("output/gold_cpdag_decomposition/summary.json", b'{"n": 128}', "file"),
        ("output/gold_cpdag_decomposition/tier_decision.json", b"{}", "file"),
        ("runner.log", b"completed", "file"),
        ("runner_exit_code.txt", runner_exit.encode(), "file"),
    ]
    return tar_bytes(artifacts)


class GoldCollectorTests(unittest.TestCase):
    def test_path_traversal_and_symlink_are_rejected_before_writes(self):
        for members in [
            [("../escape", b"x", "file")],
            [("run/link", b"", "symlink")],
        ]:
            with self.subTest(members=members), tempfile.TemporaryDirectory() as temp:
                with tarfile.open(fileobj=io.BytesIO(tar_bytes(members)), mode="r:") as archive:
                    with self.assertRaises(ValueError):
                        watch.extract_tar_safely(archive, Path(temp) / "out")
                self.assertFalse((Path(temp) / "out" / "run").exists())

    def test_zero_byte_nextron_tar_is_pending(self):
        with tempfile.TemporaryDirectory() as temp:
            archive = Path(temp) / "waiting.tar"
            archive.touch()
            result = watch.collect_nextron(archive, Path(temp) / "canonical")
            self.assertEqual(result["state"], "pending")

    def test_absent_seed62_tar_is_pending_and_incomplete_archive_is_running(self):
        with tempfile.TemporaryDirectory() as temp:
            archive = Path(temp) / "waiting.tar"
            controller_log = Path(temp) / "controller.log"
            with patch.object(watch, "NEXTRON_SEED62_CONTROLLER_LOG", controller_log):
                self.assertEqual(watch.collect_nextron_seed62(archive, Path(temp) / "canonical")["state"], "pending")
                controller_log.write_text("runner_pid=123")
                archive.write_bytes(tar_bytes([("runner.log", b"still running", "file")]))
                self.assertEqual(watch.collect_nextron_seed62(archive, Path(temp) / "canonical")["state"], "running")

    def test_complete_seed62_tar_is_strictly_validated_and_published(self):
        report = {"outcome_evidence": True, "validation_errors": [], "input_artifact_sha256": {"artifact": "hash"}}
        with tempfile.TemporaryDirectory() as temp:
            archive = Path(temp) / "complete.tar"
            archive.write_bytes(seed62_archive_bytes())
            canonical = Path(temp) / "canonical"
            with patch.object(watch, "_validate", return_value=report):
                result = watch.collect_nextron_seed62(archive, canonical)
            self.assertEqual(result["state"], "valid")
            self.assertEqual(result["artifact_hashes"], {"artifact": "hash"})
            self.assertTrue(all((canonical / name).is_file() for name in watch.ARTIFACTS))

    def test_seed62_rejects_wrong_seed_or_tensor_parallel_size(self):
        report = {"outcome_evidence": True, "validation_errors": [], "input_artifact_sha256": {}}
        for changed in ({"seed": 42}, {"tensor_parallel_size": 1}):
            with self.subTest(changed=changed), tempfile.TemporaryDirectory() as temp:
                archive = Path(temp) / "complete.tar"
                archive.write_bytes(seed62_archive_bytes(**changed))
                canonical = Path(temp) / "canonical"
                with patch.object(watch, "_validate", return_value=report):
                    result = watch.collect_nextron_seed62(archive, canonical)
                self.assertEqual(result["state"], "invalid")
                self.assertFalse(canonical.exists())
                self.assertTrue(result["validation_errors"])

    def test_seed62_rejects_nonzero_runner_exit_before_publication(self):
        with tempfile.TemporaryDirectory() as temp:
            archive = Path(temp) / "failed.tar"
            archive.write_bytes(seed62_archive_bytes(runner_exit="7"))
            canonical = Path(temp) / "canonical"
            result = watch.collect_nextron_seed62(archive, canonical)
            self.assertEqual(result["state"], "invalid")
            self.assertIn("runner_exit_code_not_zero:7", result["error"])
            self.assertFalse(canonical.exists())

    def test_invalid_candidate_does_not_replace_valid_canonical(self):
        with tempfile.TemporaryDirectory() as temp:
            canonical = Path(temp) / "canonical"
            canonical.mkdir()
            (canonical / "sentinel").write_text("keep")
            candidate = Path(temp) / "candidate"
            candidate.mkdir()
            with patch.object(watch, "_validate", return_value={"outcome_evidence": False, "validation_errors": ["bad"]}):
                state, _ = watch._publish_candidate(candidate, canonical)
            self.assertEqual(state, "invalid")
            self.assertEqual((canonical / "sentinel").read_text(), "keep")

    def test_valid_tar_is_atomically_published(self):
        artifacts = [(f"run/{name}", b"{}", "file") for name in watch.ARTIFACTS]
        report = {"outcome_evidence": True, "validation_errors": [], "input_artifact_sha256": {"a": "b"}}
        with tempfile.TemporaryDirectory() as temp:
            canonical = Path(temp) / "canonical"
            with tarfile.open(fileobj=io.BytesIO(tar_bytes(artifacts)), mode="r:") as archive:
                with patch.object(watch, "_validate", return_value=report):
                    state, found = watch._collect_archive(archive, canonical)
            self.assertEqual(state, "valid")
            self.assertEqual(found, report)
            self.assertTrue(all((canonical / name).is_file() for name in watch.ARTIFACTS))

    def test_valid_cache_does_not_open_or_download_archive(self):
        report = {"outcome_evidence": True, "validation_errors": [], "input_artifact_sha256": {}}
        with tempfile.TemporaryDirectory() as temp:
            canonical = Path(temp) / "canonical"
            canonical.mkdir()
            archive = Path(temp) / "bad.tar"
            archive.write_bytes(b"not a tar")
            with patch.object(watch, "_validate", return_value=report), patch.object(watch.tarfile, "open", side_effect=AssertionError("must not open")):
                result = watch.collect_nextron(archive, canonical)
            self.assertEqual(result["state"], "valid")
            self.assertEqual(result["source"], "cache")

    def test_broken_canonical_is_preserved_and_reported(self):
        with tempfile.TemporaryDirectory() as temp:
            canonical = Path(temp) / "canonical"
            canonical.mkdir()
            archive = Path(temp) / "waiting.tar"
            archive.touch()
            with patch.object(watch, "_validate", side_effect=ValueError("bad cached artifacts")):
                result = watch.collect_nextron(archive, canonical)
            self.assertEqual(result["state"], "pending")
            self.assertTrue(canonical.is_dir())

    def test_uat_uses_http_get_only_and_no_kubectl_until_success(self):
        response = Mock()
        response.read.return_value = b'{"status":"RUNNING","driver_exit_code":null}'
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        with tempfile.TemporaryDirectory() as temp:
            with patch.object(watch, "urlopen", return_value=response) as request, patch.object(watch.subprocess, "run") as kubectl:
                result = watch.collect_uat(enabled=True, canonical=Path(temp) / "canonical")
        self.assertEqual(result["state"], "pending")
        self.assertEqual(request.call_args.args[0].get_method(), "GET")
        kubectl.assert_not_called()


if __name__ == "__main__":
    unittest.main()
