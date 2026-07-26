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


def seed62_rescue_archive_bytes(*, manifest=None, manifest_bytes=None):
    frozen_ids = json.loads(
        (ROOT / "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed42/frozen_plan.json").read_text()
    )["tier_ids"]
    plan = {
        "dataset_sha256": watch.NEXTRON_SEED62_CONTRACT["dataset_sha256"],
        "oracle_sha256": watch.NEXTRON_SEED62_CONTRACT["oracle_sha256"],
        "decoder": {
            "seed": 62,
            "tensor_parallel_size": 2,
            "model_revision": watch.NEXTRON_SEED62_CONTRACT["model_revision"],
        },
        "tier_id_hashes": {"128": watch.NEXTRON_SEED62_CONTRACT["tier_id_hash"]},
        "tier_ids": frozen_ids,
    }
    manifest = manifest if manifest is not None else {
        **watch.NEXTRON_SEED62_TRANSPORT_SALVAGE_MANIFEST,
        "terminal_artifacts_required_before_stream": list(watch.ARTIFACTS),
    }
    manifest_bytes = manifest_bytes if manifest_bytes is not None else json.dumps(manifest).encode()
    artifacts = [
        ("output/gold_cpdag_decomposition/frozen_plan.json", json.dumps(plan).encode(), "file"),
        ("output/gold_cpdag_decomposition/results.json", b"{}", "file"),
        ("output/gold_cpdag_decomposition/summary.json", b'{"n": 128}', "file"),
        ("output/gold_cpdag_decomposition/tier_decision.json", b"{}", "file"),
        ("runner.log", b"runner output", "file"),
        (watch.NEXTRON_SEED62_TRANSPORT_SALVAGE_MANIFEST_NAME, manifest_bytes, "file"),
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
            rescue_tar = Path(temp) / "rescue.tar"
            rescue_log = Path(temp) / "rescue.log"
            with patch.object(watch, "NEXTRON_SEED62_CONTROLLER_LOG", controller_log), patch.object(watch, "NEXTRON_SEED62_RESCUE_TAR", rescue_tar), patch.object(watch, "NEXTRON_SEED62_RESCUE_LOG", rescue_log):
                self.assertEqual(watch.collect_nextron_seed62(archive, Path(temp) / "canonical")["state"], "pending")
                controller_log.write_text("runner_pid=123")
                archive.write_bytes(tar_bytes([("runner.log", b"still running", "file")]))
                self.assertEqual(watch.collect_nextron_seed62(archive, Path(temp) / "canonical")["state"], "running")

    def test_seed62_zero_rescue_is_pending_or_running_with_transport_salvage_reason(self):
        with tempfile.TemporaryDirectory() as temp:
            primary = Path(temp) / "primary.tar"
            rescue = Path(temp) / "rescue.tar"
            rescue_log = Path(temp) / "rescue.log"
            rescue.touch()
            with patch.object(watch, "NEXTRON_SEED62_RESCUE_TAR", rescue), patch.object(watch, "NEXTRON_SEED62_RESCUE_LOG", rescue_log):
                result = watch.collect_nextron_seed62(primary, Path(temp) / "canonical")
                self.assertEqual(result["state"], "pending")
                self.assertIn("transport_salvage_primary_tar_absent_rescue_tar_zero_bytes", result["reason"])
                rescue_log.write_text("rescue supervisor active")
                result = watch.collect_nextron_seed62(primary, Path(temp) / "canonical")
                self.assertEqual(result["state"], "running")

    def test_seed62_valid_rescue_publishes_manifest_with_source_boundary(self):
        report = {"outcome_evidence": True, "validation_errors": [], "input_artifact_sha256": {"artifact": "hash"}}
        with tempfile.TemporaryDirectory() as temp:
            primary = Path(temp) / "primary.tar"
            rescue = Path(temp) / "rescue.tar"
            rescue.write_bytes(seed62_rescue_archive_bytes())
            canonical = Path(temp) / "canonical"
            with patch.object(watch, "NEXTRON_SEED62_RESCUE_TAR", rescue), patch.object(watch, "_validate", return_value=report):
                result = watch.collect_nextron_seed62(primary, canonical)
            self.assertEqual(result["state"], "valid")
            self.assertEqual(result["source"], "nextron_seed62_transport_salvage_tar")
            self.assertFalse(result["direct_runner_exit_status_available"])
            self.assertTrue((canonical / "runner.log").is_file())
            self.assertTrue((canonical / watch.NEXTRON_SEED62_TRANSPORT_SALVAGE_MANIFEST_NAME).is_file())

    def test_seed62_rescue_rejects_malformed_or_wrong_manifest(self):
        bad_manifests = [b"not json", {**watch.NEXTRON_SEED62_TRANSPORT_SALVAGE_MANIFEST, "runner_pid": 1, "terminal_artifacts_required_before_stream": list(watch.ARTIFACTS)}]
        with tempfile.TemporaryDirectory() as temp:
            for index, bad_manifest in enumerate(bad_manifests):
                with self.subTest(bad_manifest=bad_manifest):
                    primary = Path(temp) / f"primary-{index}.tar"
                    rescue = Path(temp) / f"rescue-{index}.tar"
                    if isinstance(bad_manifest, bytes):
                        rescue.write_bytes(seed62_rescue_archive_bytes(manifest_bytes=bad_manifest))
                    else:
                        rescue.write_bytes(seed62_rescue_archive_bytes(manifest=bad_manifest))
                    canonical = Path(temp) / f"canonical-{index}"
                    with patch.object(watch, "NEXTRON_SEED62_RESCUE_TAR", rescue):
                        result = watch.collect_nextron_seed62(primary, canonical)
                    self.assertEqual(result["state"], "invalid")
                    self.assertEqual(result["source"], "nextron_seed62_transport_salvage_tar")
                    self.assertFalse(canonical.exists())

    def test_seed62_primary_direct_exit_tar_is_preferred_over_rescue(self):
        report = {"outcome_evidence": True, "validation_errors": [], "input_artifact_sha256": {}}
        with tempfile.TemporaryDirectory() as temp:
            primary = Path(temp) / "primary.tar"
            rescue = Path(temp) / "rescue.tar"
            primary.write_bytes(seed62_archive_bytes())
            rescue.write_bytes(seed62_rescue_archive_bytes())
            canonical = Path(temp) / "canonical"
            with patch.object(watch, "NEXTRON_SEED62_RESCUE_TAR", rescue), patch.object(watch, "_validate", return_value=report):
                result = watch.collect_nextron_seed62(primary, canonical)
            self.assertEqual(result["source"], "nextron_seed62_tar")
            self.assertFalse((canonical / watch.NEXTRON_SEED62_TRANSPORT_SALVAGE_MANIFEST_NAME).exists())

    def test_seed62_invalid_rescue_candidate_does_not_overwrite_canonical(self):
        invalid = {"outcome_evidence": False, "validation_errors": ["bad"]}
        with tempfile.TemporaryDirectory() as temp:
            primary = Path(temp) / "primary.tar"
            rescue = Path(temp) / "rescue.tar"
            rescue.write_bytes(seed62_rescue_archive_bytes())
            canonical = Path(temp) / "canonical"
            canonical.mkdir()
            (canonical / "sentinel").write_text("keep")
            with patch.object(watch, "NEXTRON_SEED62_RESCUE_TAR", rescue), patch.object(watch, "_validate", return_value=invalid):
                result = watch.collect_nextron_seed62(primary, canonical)
            self.assertEqual(result["state"], "invalid")
            self.assertEqual((canonical / "sentinel").read_text(), "keep")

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
