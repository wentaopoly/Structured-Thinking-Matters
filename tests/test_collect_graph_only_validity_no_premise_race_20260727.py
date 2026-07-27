from __future__ import annotations

import importlib.util
import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import unittest
import datetime as dt
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "graph_only_terminal_collector",
    ROOT / "scripts/collect_graph_only_validity_no_premise_race_20260727.py",
)
collector = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(collector)

RAY_EPOCH_MS = 1_780_000_000_000
evidence = collector.evidence


def mapping() -> dict:
    return {
        "schema_version": evidence.CONTROL_MAPPING_SCHEMA_VERSION,
        "logical_cluster": "test", "kubeconfig_sha256": "a" * 64,
        "k8s_context": "ctx", "k8s_namespace": "ns",
        "head_target": {"kind": "Pod", "name": "head", "uid": "uid"},
        "ray": {"version": "2", "git_commit": "g", "session_start_ms": RAY_EPOCH_MS - 1_000},
        "remote_dashboard_port": 8265, "local_dashboard_port": 18265, "port_forward_pid": 7,
        "process_start_identity": "p:7", "socket_identity": "s:7", "invocation_sha256": "b" * 64,
        "observed_utc": "2026-07-27T00:00:00.000000Z",
    }


def terminal(candidate, end_time: int) -> dict:
    metadata = {"campaign": candidate.campaign, "accelerator": candidate.accelerator,
                "logical_shard": f"shard{candidate.shard_index}of2", "tensor_parallel_size": "1",
                "model_revision": candidate.model_revision, "runner_sha256": candidate.runner_sha256}
    if candidate.terminal_s3_prefix is not None:
        metadata["s3_prefix"] = candidate.terminal_s3_prefix
    return {
        "status": "SUCCEEDED", "driver_exit_code": 0,
        "submission_id": candidate.submission_id,
        "start_time": RAY_EPOCH_MS - 1_000,
        "end_time": RAY_EPOCH_MS + end_time,
        "metadata": metadata,
    }


def archive_bytes(candidate) -> bytes:
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w") as archive:
        payloads = {
            "frozen_manifest.json": json.dumps({"sharding": {"num_shards": 2, "shard_index": candidate.shard_index}}).encode(),
            "run_config.json": json.dumps({"s3_uri": candidate.s3_uri}).encode(),
        }
        for name, body in payloads.items():
            info = tarfile.TarInfo(name); info.size = len(body)
            archive.addfile(info, io.BytesIO(body))
    return output.getvalue()


def admit_candidate(root: Path, candidate, end_time: int, *, archive: bytes | None = None,
                    raw_mutate=None, tar_mutate=None) -> None:
    """Create exactly the immutable evidence consumed by the graph collector."""
    selected = collector._candidate_selected_metadata(candidate)
    raw = {"submission_id": candidate.submission_id, "status": "SUCCEEDED", "driver_exit_code": 0,
           "start_time": RAY_EPOCH_MS - 1_000, "end_time": RAY_EPOCH_MS + end_time,
           "metadata": selected}
    if raw_mutate:
        raw_mutate(raw)
    frozen = mapping()
    admission = evidence.capture_terminal(
        root, frozen, candidate.submission_id, "local/terminal", {"local/terminal"}, selected,
        lambda *_args: frozen,
        lambda _endpoint: (200, {"content-type": "application/json"}, evidence.canonical_json_bytes(raw)),
        now=dt.datetime(2026, 7, 27, tzinfo=dt.timezone.utc),
    )
    data = archive if archive is not None else archive_bytes(candidate)
    source = {"kind": "kubectl", "pod_uid": candidate.submission_id,
              "immutable_path": "/frozen", "command_identity": "tar-v1"}
    evidence.admit_tar(
        root, evidence.canonical_hash(frozen), candidate.submission_id, admission["capture_sha256"], source, data,
        lambda submission, capture, received, manifest: (
            submission == candidate.submission_id and capture == admission["capture_sha256"] and received == source),
    )
    if tar_mutate:
        path = root / "tar_admissions" / (evidence.sha256_hex(candidate.submission_id.encode()) + ".json")
        value = json.loads(path.read_text()); tar_mutate(value); path.write_bytes(evidence.canonical_json_bytes(value))


def winner_results(candidates) -> dict:
    return {
        item.submission_id: {
            "state": "valid",
            "terminal_time": RAY_EPOCH_MS + index + 1,
            "staging_hashes": {
                "mapping_sha256": f"{index + 1:064x}",
                "terminal_admission_sha256": f"{index + 2:064x}",
                "terminal_capture_sha256": f"{index + 3:064x}",
                "raw_terminal_sha256": f"{index + 4:064x}",
                "tar_admission_sha256": f"{index + 5:064x}",
                "raw_tar_sha256": f"{index + 6:064x}",
                "tar_manifest_root_sha256": f"{index + 7:064x}",
                "tar_source_sha256": f"{index + 8:064x}",
            },
            "artifact_hashes": {"summary.json": f"{index + 9:064x}"},
            "report": {"shard_complete": True, "validation_errors": []},
        }
        for index, item in enumerate(candidates)
    }


class GraphOnlyTerminalCollectionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.candidates = collector.load_candidates()
        self.validator = SimpleNamespace(validate_shard=lambda _root, require_complete: {"shard_complete": True, "validation_errors": []})

    def _portable_runner(self):
        return SimpleNamespace(
            MODEL_REVISION="fc05daec18b0a78c049392ed2e771dde82bdf654",
            MODEL_CONFIG_SHA256="f8d190c5b89c1521220f935d2567a587d6e291ed69066a45a106560b05a2174c",
            MODEL_WEIGHT_INDEX_SHA256="b3737e9d00bda0e37f0b873629d98bf9b407bef35735b9193c23d9844bcc96a6",
            APPROVED_DOWNLOAD_DIR="/tmp/qwen35-attested-hf-cache",
        )

    def _portable_artifacts(self, root: Path, candidate, local_model: dict) -> None:
        policy = collector._postterminal_policy()["portable_model_attestation"]
        model = policy["model"]
        frozen = {
            "campaign": candidate.campaign,
            "sharding": {"num_shards": 2, "shard_index": candidate.shard_index},
            "model": {"id": model["id"], "revision": model["revision"],
                      "config_sha256": model["config_sha256"], "weight_index_sha256": model["weight_index_sha256"]},
            "decoder": {"seed": 42, "temperature": .6, "top_p": .95, "max_tokens": 16384,
                        "batch_size": 4, "tensor_parallel_size": 1, "gpu_memory_utilization": .80,
                        "enforce_eager": True, "vllm_use_v1": "0"},
            "frozen_source": "/remote/runtime/" + str(collector.FROZEN_SOURCE_SUFFIX),
            "frozen_source_sha256": collector.FROZEN_SOURCE_SHA256,
            "reference_probe": "/remote/runtime/" + str(collector.REFERENCE_PROBE_SUFFIX),
            "reference_probe_sha256": collector.REFERENCE_PROBE_SHA256,
        }
        (root / "frozen_manifest.json").write_text(json.dumps(frozen))
        runner_path = ROOT / ("scripts/run_graph_only_validity_no_premise_a100_20260726.py"
                              if candidate.accelerator == "A100" else "scripts/run_graph_only_validity_no_premise_h100_20260727.py")
        config = {"campaign": candidate.campaign, "sharding": frozen["sharding"],
                  "manifest_sha256": collector._sha256(root / "frozen_manifest.json"),
                  "runner_sha256": collector._sha256(runner_path), "model": frozen["model"],
                  "decoder": frozen["decoder"], "runtime_gate": policy["runtime_gate"],
                  "s3_uri": candidate.s3_uri, "local_model": local_model}
        (root / "run_config.json").write_text(json.dumps(config))
        launch = collector._load_json(candidate.launch, "test_launch")
        metadata = launch["job"]["metadata"]
        bootstrap = {"model_id": model["id"], "model_revision": model["revision"],
                     "config_sha256": model["config_sha256"], "weight_index_sha256": model["weight_index_sha256"],
                     "resolved_snapshot": local_model["resolved_snapshot"], "download_performed": False,
                     "runner_sha256": collector._sha256(runner_path),
                     "receipt_hook_sha256": metadata["receipt_hook_sha256"]}
        name = "blcr_h100_bootstrap_attestation.json" if candidate.accelerator == "H100" else "blcr_bootstrap_attestation.json"
        (root / name).write_text(json.dumps(bootstrap))

    def _portable_manifest(self, root: Path, candidate) -> tuple[dict, SimpleNamespace]:
        """A small deterministic runner model for the V2 path-only check."""
        local_source = str(ROOT / collector.FROZEN_SOURCE_SUFFIX)
        local_probe = str(ROOT / collector.REFERENCE_PROBE_SUFFIX)
        global_manifest = {"frozen_source": local_source, "reference_probe": local_probe, "unchanged": {"x": 1}}
        expected = {"frozen_source": local_source, "reference_probe": local_probe,
                    "frozen_source_sha256": collector.FROZEN_SOURCE_SHA256,
                    "reference_probe_sha256": collector.REFERENCE_PROBE_SHA256,
                    "tasks": [{"task_id": "fixed", "prompt_sha256": "pinned"}],
                    "sharding": {"num_shards": 2, "shard_index": candidate.shard_index,
                                 "global_manifest_sha256": collector._json_digest(global_manifest)}}
        actual = json.loads(json.dumps(expected))
        actual["frozen_source"] = "/remote/zip_root/" + str(collector.FROZEN_SOURCE_SUFFIX)
        actual["reference_probe"] = "/remote/zip_root/" + str(collector.REFERENCE_PROBE_SUFFIX)
        remote_global = dict(global_manifest, frozen_source=actual["frozen_source"], reference_probe=actual["reference_probe"])
        actual["sharding"]["global_manifest_sha256"] = collector._json_digest(remote_global)
        (root / "frozen_manifest.json").write_text(json.dumps(actual))
        runner = SimpleNamespace(
            shard_manifest=lambda count, shard: (expected, {}),
            build_manifest=lambda: (global_manifest, {}),
            digest=collector._json_digest,
        )
        return actual, runner

    def test_manifest_contract_is_exactly_two_racers_per_nonoverlapping_shard(self) -> None:
        self.assertEqual(len(self.candidates), 4)
        self.assertEqual({item.shard_index for item in self.candidates}, {0, 1})
        self.assertTrue(all(sum(other.shard_index == item.shard_index for other in self.candidates) == 2 for item in self.candidates))
        self.assertEqual(len({item.submission_id for item in self.candidates}), 4)

    def test_script_is_directly_invocable_from_repository_root(self) -> None:
        result = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts/collect_graph_only_validity_no_premise_race_20260727.py"),
                "--help",
            ],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("--evidence-root", result.stdout)

    def test_h100_launch_filenames_and_hash_mapping_are_pinned(self) -> None:
        actual = {path.name: collector._sha256(path) for path in collector.RACE_DIR.glob("*.launch.json")}
        self.assertEqual(actual, collector.H100_LAUNCH_HASHES)
        tampered = dict(collector.H100_LAUNCH_HASHES)
        tampered[next(iter(tampered))] = "0" * 64
        with patch.object(collector, "H100_LAUNCH_HASHES", tampered):
            with self.assertRaisesRegex(ValueError, "h100_launch_hash_mismatch"):
                collector.load_candidates()

    def test_both_validator_sources_are_pinned(self) -> None:
        self.assertEqual(collector._sha256(ROOT / "analysis/validate_graph_only_validity_no_premise_a100_20260726.py"), collector.A100_VALIDATOR_SHA256)
        self.assertEqual(collector._sha256(ROOT / "scripts/validate_graph_only_validity_no_premise_h100_20260727.py"), collector.H100_VALIDATOR_SHA256)

    def test_h100_wrapper_also_rejects_base_validator_drift(self) -> None:
        actual_sha256 = collector._sha256
        base = ROOT / "analysis/validate_graph_only_validity_no_premise_a100_20260726.py"

        def drift(path: Path) -> str:
            return "0" * 64 if path == base else actual_sha256(path)

        with patch.object(collector, "_sha256", side_effect=drift):
            with self.assertRaisesRegex(RuntimeError, "a100_validator_hash_mismatch"):
                collector._validator("H100")

    def test_h100_wrapper_rejects_preterminal_amendment_drift(self) -> None:
        actual_sha256 = collector._sha256

        def drift(path: Path) -> str:
            return "0" * 64 if path == collector.H100_AMENDMENT else actual_sha256(path)

        with patch.object(collector, "_sha256", side_effect=drift):
            with self.assertRaisesRegex(RuntimeError, "h100_validator_amendment_hash_mismatch"):
                collector._validator("H100")

    def test_strict_json_rejects_nonfinite_constants_and_duplicate_keys(self) -> None:
        cases = {
            "nan": '{"value": NaN}',
            "infinity": '{"value": Infinity}',
            "negative_infinity": '{"value": -Infinity}',
            "duplicate": '{"value": 1, "value": 2}',
        }
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "capture.json"
            for name, body in cases.items():
                with self.subTest(case=name):
                    path.write_text(body)
                    with self.assertRaises(ValueError):
                        collector._load_json(path, "capture")

    def test_projected_terminal_requires_native_epoch_ms_integer_fields(self) -> None:
        candidate = self.candidates[0]
        malformed = {
            "missing_start": lambda value: value.pop("start_time_ms"),
            "missing_end": lambda value: value.pop("end_time_ms"),
            "float_start": lambda value: value.__setitem__("start_time_ms", float(RAY_EPOCH_MS)),
            "float_end": lambda value: value.__setitem__("end_time_ms", float(RAY_EPOCH_MS)),
            "seconds_start": lambda value: value.__setitem__("start_time_ms", 1_780_000_000),
            "seconds_end": lambda value: value.__setitem__("end_time_ms", 1_780_000_000),
            "bool_start": lambda value: value.__setitem__("start_time_ms", True),
            "start_after_end": lambda value: value.__setitem__("start_time_ms", value["end_time_ms"] + 1),
        }
        for name, mutate in malformed.items():
            with self.subTest(case=name):
                value = {"schema_version": evidence.TERMINAL_SCHEMA_VERSION,
                         "submission_id": candidate.submission_id,
                         "selected_metadata": collector._candidate_selected_metadata(candidate),
                         "status": "SUCCEEDED", "native_driver_exit": 0,
                         "start_time_ms": RAY_EPOCH_MS, "end_time_ms": RAY_EPOCH_MS + 1}
                mutate(value)
                with self.assertRaises(evidence.EvidenceError):
                    evidence.validate_projected_terminal(value)

    def test_raw_terminal_tampering_is_invalid_before_artifact_validation(self) -> None:
        candidate = self.candidates[0]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); admit_candidate(root, candidate, 1)
            admission = json.loads((root / "admissions" / (evidence.sha256_hex(candidate.submission_id.encode()) + ".json")).read_text())
            raw = root / "raw" / (admission["raw_sha256"] + ".json")
            raw.write_text('{"bad":NaN}')
            with patch.object(collector, "_validator", return_value=self.validator) as validator:
                result = collector.collect_candidate(candidate, root, root / "stored")
        self.assertEqual(result["state"], "invalid")
        self.assertIn("content-addressed file hash mismatch", result["error"])
        validator.assert_not_called()

    def test_first_valid_terminal_candidate_wins_without_metric_access(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); stored = root / "stored"
            # H100 wins shard 0; source A100 wins shard 1.  Archive bodies have no outcome data.
            times = {item.submission_id: (10 if item.accelerator == "H100" and item.shard_index == 0 else 20 if item.shard_index == 0 else 10 if item.accelerator == "A100" else 20) for item in self.candidates}
            for item in self.candidates:
                admit_candidate(root, item, times[item.submission_id])
            with patch.object(collector, "_validator", return_value=self.validator):
                status = collector.run_once(evidence_root=root, collected=stored, status_path=root / "status.json", certificate_path=root / "certificate.json")
            winners = status["winner_certificate"]["winners"]
            self.assertEqual(winners["0"]["accelerator"], "H100")
            self.assertEqual(winners["1"]["accelerator"], "A100")
            self.assertTrue(status["winner_certificate"]["complete"])
            self.assertFalse(status["automatic_loser_stop"])
            self.assertFalse(status["credentials_accessed"])
            self.assertEqual(status["collector_sha256"], collector._sha256(collector.COLLECTOR_PATH))
            self.assertEqual(status["postterminal_portability_policy_sha256"], collector._sha256(collector.POSTTERMINAL_POLICY))
            self.assertEqual(status["prior_portability_audit_sha256"], collector.PRIOR_PORTABILITY_AUDIT_SHA256)
            self.assertEqual(status["winner_certificate"]["collector_sha256"], status["collector_sha256"])
            for winner in winners.values():
                evidence = winner["evidence"]
                self.assertEqual(evidence["base_validator_sha256"], collector.A100_VALIDATOR_SHA256)
                self.assertEqual(evidence["h100_preterminal_amendment_sha256"], collector.H100_AMENDMENT_SHA256)
                self.assertIn("launch_sha256", evidence)
                self.assertIn("terminal_admission_sha256", evidence)
                self.assertIn("terminal_capture_sha256", evidence)
                self.assertIn("raw_terminal_sha256", evidence)
                self.assertIn("tar_admission_sha256", evidence)
                self.assertIn("raw_tar_sha256", evidence)
                self.assertIn("artifact_tree_sha256", evidence)
                self.assertIn("validation_report_sha256", evidence)
            for item in status["candidates"]:
                self.assertIn("terminal_admission_sha256", item["collection"]["staging_hashes"])
                self.assertIn("terminal_capture_sha256", item["collection"]["staging_hashes"])
                self.assertIn("tar_admission_sha256", item["collection"]["staging_hashes"])
            selection = collector._winner_certificate.__code__.co_names
            self.assertNotIn("outcomes", selection)
            self.assertNotIn("summary", selection)

    def test_missing_admission_and_tampered_raw_tar_fail_closed_before_validation(self) -> None:
        candidate = self.candidates[0]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with patch.object(collector, "_validator", return_value=self.validator) as validator:
                result = collector.collect_candidate(candidate, root, root / "stored")
            self.assertEqual(result["state"], "pending")
            validator.assert_not_called()

    def test_admission_binding_and_raw_tar_tampering_fail_closed(self) -> None:
        candidate = self.candidates[0]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); admit_candidate(root, candidate, 10)
            terminal_path = root / "admissions" / (evidence.sha256_hex(candidate.submission_id.encode()) + ".json")
            bad = json.loads(terminal_path.read_text()); bad["submission_id"] = "wrong"
            terminal_path.write_bytes(evidence.canonical_json_bytes(bad))
            with patch.object(collector, "_validator", return_value=self.validator) as validator:
                result = collector.collect_candidate(candidate, root, root / "stored")
            self.assertEqual(result["state"], "invalid")
            self.assertIn("terminal_admission_identity", result["error"])
            validator.assert_not_called()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); admit_candidate(root, candidate, 10)
            tar_admission = json.loads((root / "tar_admissions" / (evidence.sha256_hex(candidate.submission_id.encode()) + ".json")).read_text())
            (root / "raw_tar" / (tar_admission["tar_sha256"] + ".tar")).write_bytes(b"tampered")
            with patch.object(collector, "_validator", return_value=self.validator) as validator:
                result = collector.collect_candidate(candidate, root, root / "stored")
            self.assertEqual(result["state"], "invalid")
            self.assertIn("content-addressed file hash mismatch", result["error"])
            validator.assert_not_called()

    def test_conflicting_terminal_or_tar_admission_marker_blocks_selection(self) -> None:
        candidate = self.candidates[0]
        for category in ("terminal", "tar"):
            with self.subTest(category=category), tempfile.TemporaryDirectory() as temp:
                root = Path(temp); admit_candidate(root, candidate, 10)
                name = evidence.sha256_hex(candidate.submission_id.encode()) + "." + ("f" * 64) + ".json"
                marker = root / "conflicts" / category / name
                marker.parent.mkdir(parents=True); marker.write_text("{}")
                with patch.object(collector, "_validator", return_value=self.validator) as validator:
                    result = collector.collect_candidate(candidate, root, root / "stored")
                self.assertEqual(result["state"], "invalid")
                self.assertIn("admission_conflict_present", result["error"])
                validator.assert_not_called()

    def test_cached_canonical_requires_current_immutable_admissions(self) -> None:
        candidate = self.candidates[0]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); stored = root / "stored"; admit_candidate(root, candidate, 10)
            with patch.object(collector, "_validator", return_value=self.validator):
                first = collector.collect_candidate(candidate, root, stored)
                self.assertEqual(first["state"], "valid")
                admission = root / "admissions" / (evidence.sha256_hex(candidate.submission_id.encode()) + ".json")
                admission.unlink()
                cached = collector.collect_candidate(candidate, root, stored)
            self.assertEqual(cached["state"], "pending")

    def test_terminal_s3_prefix_is_required_only_when_frozen_in_launch_metadata(self) -> None:
        blcr = next(item for item in self.candidates if item.accelerator == "A100" and item.shard_index == 1)
        self.assertIsNone(blcr.terminal_s3_prefix)
        self.assertEqual(collector._terminal_errors(terminal(blcr, 1), blcr), [])
        prefix_bound = [item for item in self.candidates if item.terminal_s3_prefix is not None]
        self.assertEqual(len(prefix_bound), 3)  # UAT A100 plus both H100 racers.
        for candidate in prefix_bound:
            with self.subTest(candidate=candidate.submission_id):
                value = terminal(candidate, 1); del value["metadata"]["s3_prefix"]
                self.assertIn("ray_metadata_s3_prefix_mismatch", collector._terminal_errors(value, candidate))

    def test_cached_canonical_is_revalidated_and_never_replaced(self) -> None:
        candidate = self.candidates[0]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); canonical = root / "stored" / candidate.campaign
            admit_candidate(root, candidate, 1)
            canonical.mkdir(parents=True)
            (canonical / "frozen_manifest.json").write_text(json.dumps({"sharding": {"num_shards": 2, "shard_index": candidate.shard_index}}))
            (canonical / "run_config.json").write_text(json.dumps({"s3_uri": "s3://wrong"}))
            with patch.object(collector, "_validator", return_value=self.validator):
                result = collector.collect_candidate(candidate, root, root / "stored")
            self.assertEqual(result["state"], "invalid")
            self.assertIn("artifact_candidate_identity_mismatch", result["report"]["validation_errors"])

    def test_cached_special_filesystem_node_is_rejected_before_validator(self) -> None:
        candidate = self.candidates[0]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); canonical = root / "stored" / candidate.campaign
            canonical.mkdir(parents=True)
            os.mkfifo(canonical / "unexpected.pipe")
            with patch.object(collector, "_validator", return_value=self.validator) as validator:
                report = collector._validate_artifacts(canonical, candidate)
        self.assertFalse(report["shard_complete"])
        self.assertEqual(report["validation_errors"], ["canonical_not_plain_directory"])
        validator.assert_not_called()

    def test_portable_recorded_model_attestation_replaces_only_the_remote_path_error(self) -> None:
        candidate = next(item for item in self.candidates if item.accelerator == "H100")
        runner = self._portable_runner()
        local_model = {"resolved_snapshot": "/remote/cache/" + runner.MODEL_REVISION,
                       "config_sha256": runner.MODEL_CONFIG_SHA256,
                       "weight_index_sha256": runner.MODEL_WEIGHT_INDEX_SHA256,
                       "download_dir": runner.APPROVED_DOWNLOAD_DIR}
        fake = SimpleNamespace(runner=runner, validate_shard=lambda _root, require_complete: {"shard_complete": False, "validation_errors": ["resolved_local_model_attestation_failure"]})
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); self._portable_artifacts(root, candidate, local_model)
            with patch.object(collector, "_validator", return_value=fake):
                report = collector._validate_artifacts(root, candidate)
        self.assertTrue(report["shard_complete"])
        self.assertEqual(report["validation_errors"], [])
        self.assertTrue(report["portable_attestation"]["model"]["accepted"])

    def test_manifest_portability_is_symmetric_and_allows_only_two_paths_and_digest(self) -> None:
        for candidate in self.candidates:
            with self.subTest(candidate=candidate.submission_id), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                actual, runner = self._portable_manifest(root, candidate)
                self.assertEqual(collector._portable_manifest_errors(root, candidate, SimpleNamespace(runner=runner)), [])
                cases = {
                    "wrong_suffix": lambda value: value.__setitem__("frozen_source", "/remote/not-approved.json"),
                    "different_root": lambda value: value.__setitem__("reference_probe", "/other/zip_root/" + str(collector.REFERENCE_PROBE_SUFFIX)),
                    "source_hash": lambda value: value.__setitem__("frozen_source_sha256", "0" * 64),
                    "global_hash": lambda value: value["sharding"].__setitem__("global_manifest_sha256", "0" * 64),
                    "task_drift": lambda value: value["tasks"][0].__setitem__("task_id", "drift"),
                    "prompt_drift": lambda value: value["tasks"][0].__setitem__("prompt_sha256", "drift"),
                }
                for name, mutate in cases.items():
                    with self.subTest(case=name):
                        bad = json.loads(json.dumps(actual)); mutate(bad)
                        (root / "frozen_manifest.json").write_text(json.dumps(bad))
                        self.assertNotEqual(collector._portable_manifest_errors(root, candidate, SimpleNamespace(runner=runner)), [])

    def test_portable_model_baseline_rejects_required_field_omissions_and_mutations(self) -> None:
        candidate = next(item for item in self.candidates if item.accelerator == "H100")
        runner = self._portable_runner()
        baseline = {"resolved_snapshot": "/remote/cache/" + runner.MODEL_REVISION,
                    "config_sha256": runner.MODEL_CONFIG_SHA256,
                    "weight_index_sha256": runner.MODEL_WEIGHT_INDEX_SHA256,
                    "download_dir": runner.APPROVED_DOWNLOAD_DIR}
        for field in tuple(baseline):
            with self.subTest(local_model_missing=field), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                self._portable_artifacts(root, candidate, baseline)
                # Remove after helper construction so the bootstrap remains a valid control.
                config = json.loads((root / "run_config.json").read_text()); del config["local_model"][field]
                (root / "run_config.json").write_text(json.dumps(config))
                self.assertNotEqual(collector._portable_model_attestation_errors(root, candidate, SimpleNamespace(runner=runner)), [])
        for file_name, key, bad in (
            ("run_config.json", "runner_sha256", "0" * 64),
            ("blcr_h100_bootstrap_attestation.json", "download_performed", True),
            ("blcr_h100_bootstrap_attestation.json", "config_sha256", "0" * 64),
            ("blcr_h100_bootstrap_attestation.json", "weight_index_sha256", "0" * 64),
        ):
            with self.subTest(file=file_name, key=key), tempfile.TemporaryDirectory() as temp:
                root = Path(temp); self._portable_artifacts(root, candidate, baseline)
                value = json.loads((root / file_name).read_text()); value[key] = bad
                (root / file_name).write_text(json.dumps(value))
                self.assertNotEqual(collector._portable_model_attestation_errors(root, candidate, SimpleNamespace(runner=runner)), [])

    def test_portable_model_baseline_accepts_all_four_roles_without_tokenizer_digest(self) -> None:
        runner = self._portable_runner()
        for candidate in self.candidates:
            with self.subTest(candidate=candidate.submission_id), tempfile.TemporaryDirectory() as temp:
                local = {"resolved_snapshot": "/remote/cache/" + runner.MODEL_REVISION,
                         "config_sha256": runner.MODEL_CONFIG_SHA256,
                         "weight_index_sha256": runner.MODEL_WEIGHT_INDEX_SHA256,
                         "download_dir": runner.APPROVED_DOWNLOAD_DIR}
                self._portable_artifacts(Path(temp), candidate, local)
                self.assertEqual(collector._portable_model_attestation_errors(Path(temp), candidate, SimpleNamespace(runner=runner)), [])

    def test_portable_attestation_rejects_wrong_fields_and_combined_validator_errors(self) -> None:
        candidate = next(item for item in self.candidates if item.accelerator == "H100")
        runner = self._portable_runner()
        base = {"resolved_snapshot": "/remote/cache/" + runner.MODEL_REVISION,
                "config_sha256": runner.MODEL_CONFIG_SHA256,
                "weight_index_sha256": runner.MODEL_WEIGHT_INDEX_SHA256,
                "download_dir": runner.APPROVED_DOWNLOAD_DIR}
        failure_cases = (("resolved_snapshot", "/relative/wrong"), ("config_sha256", "bad"), ("download_dir", "/wrong"))
        fake = SimpleNamespace(runner=runner, validate_shard=lambda _root, require_complete: {"shard_complete": False, "validation_errors": ["resolved_local_model_attestation_failure"]})
        for field, value in failure_cases:
            with self.subTest(field=field), tempfile.TemporaryDirectory() as temp:
                local_model = dict(base); local_model[field] = value
                root = Path(temp); self._portable_artifacts(root, candidate, local_model)
                with patch.object(collector, "_validator", return_value=fake):
                    report = collector._validate_artifacts(root, candidate)
                self.assertFalse(report["shard_complete"])
                self.assertIn("resolved_local_model_attestation_failure", report["validation_errors"])
                self.assertIn("portable_attestation", report)
        combined = SimpleNamespace(runner=runner, validate_shard=lambda _root, require_complete: {"shard_complete": False, "validation_errors": ["resolved_local_model_attestation_failure", "another_validator_failure"]})
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); self._portable_artifacts(root, candidate, base)
            with patch.object(collector, "_validator", return_value=combined):
                report = collector._validate_artifacts(root, candidate)
        self.assertFalse(report["shard_complete"])
        self.assertEqual(report["validation_errors"], ["another_validator_failure"])
        self.assertTrue(report["portable_attestation"]["model"]["accepted"])

    def test_cached_certificate_requires_exact_current_reselection(self) -> None:
        results = winner_results(self.candidates)
        with tempfile.TemporaryDirectory() as temp:
            certificate = Path(temp) / "certificate.json"
            initial = collector._winner_certificate(self.candidates, results, certificate)
            self.assertTrue(initial["complete"])
            results[self.candidates[0].submission_id]["terminal_time"] = RAY_EPOCH_MS + 999
            before = certificate.read_text()
            stale = collector._winner_certificate(self.candidates, results, certificate)
            self.assertEqual(certificate.read_text(), before)
        self.assertEqual(stale["state"], "invalid")
        self.assertIn("cached_winner_certificate_invalid", stale["validation_errors"])

    def test_closed_selection_waits_for_both_terminal_validations(self) -> None:
        results = winner_results(self.candidates)
        blocked = next(item for item in self.candidates if item.shard_index == 0 and item.accelerator == "H100")
        for state in ("pending", "invalid"):
            with self.subTest(counterpart_state=state), tempfile.TemporaryDirectory() as temp:
                current = json.loads(json.dumps(results))
                current[blocked.submission_id]["state"] = state
                certificate = collector._winner_certificate(self.candidates, current, Path(temp) / "certificate.json")
                self.assertFalse(certificate["complete"])
                self.assertNotIn("0", certificate["winners"])
                self.assertFalse((Path(temp) / "certificate.json").exists())

    def test_closed_selection_orders_two_terminal_candidates_and_ties_by_submission_id(self) -> None:
        for h100_time, a100_time in ((1, 2), (2, 1), (7, 7)):
            with self.subTest(h100_time=h100_time, a100_time=a100_time), tempfile.TemporaryDirectory() as temp:
                results = winner_results(self.candidates)
                a100 = next(item for item in self.candidates if item.shard_index == 1 and item.accelerator == "A100")
                h100 = next(item for item in self.candidates if item.shard_index == 1 and item.accelerator == "H100")
                results[a100.submission_id]["terminal_time"] = RAY_EPOCH_MS + a100_time
                results[h100.submission_id]["terminal_time"] = RAY_EPOCH_MS + h100_time
                certificate = collector._winner_certificate(self.candidates, results, Path(temp) / "certificate.json")
                expected = min((a100, h100), key=lambda item: (results[item.submission_id]["terminal_time"], item.submission_id))
                self.assertEqual(certificate["winners"]["1"]["submission_id"], expected.submission_id)
                self.assertEqual(certificate["schema_version"], 4)
                self.assertIn("postterminal_portability_policy_sha256", certificate)
                self.assertIn("prior_portability_audit_sha256", certificate)
                self.assertEqual(set(certificate["candidate_evidence"]), {item.submission_id for item in self.candidates})

    def test_cached_certificate_rejects_collector_hash_tampering(self) -> None:
        results = winner_results(self.candidates)
        with tempfile.TemporaryDirectory() as temp:
            certificate = Path(temp) / "certificate.json"
            initial = collector._winner_certificate(self.candidates, results, certificate)
            self.assertTrue(initial["complete"])
            value = json.loads(certificate.read_text())
            value["collector_sha256"] = "0" * 64
            certificate.write_text(json.dumps(value))
            stale = collector._winner_certificate(self.candidates, results, certificate)
        self.assertEqual(stale["state"], "invalid")
        self.assertIn("cached_winner_certificate_invalid", stale["validation_errors"])

    def test_cached_certificate_rejects_each_provenance_binding_tamper(self) -> None:
        results = winner_results(self.candidates)
        fields = (
            "launch_sha256",
            "mapping_sha256",
            "terminal_admission_sha256",
            "terminal_capture_sha256",
            "raw_terminal_sha256",
            "tar_admission_sha256",
            "raw_tar_sha256",
            "tar_manifest_root_sha256",
            "tar_source_sha256",
            "artifact_tree_sha256",
            "validation_report_sha256",
            "base_validator_sha256",
            "applied_validator_sha256",
            "h100_preterminal_amendment_sha256",
        )
        with tempfile.TemporaryDirectory() as temp:
            certificate = Path(temp) / "certificate.json"
            initial = collector._winner_certificate(self.candidates, results, certificate)
            self.assertTrue(initial["complete"])
            for field in fields:
                with self.subTest(field=field):
                    value = json.loads(certificate.read_text())
                    value["winners"]["0"]["evidence"][field] = "0" * 64
                    certificate.write_text(json.dumps(value))
                    stale = collector._winner_certificate(self.candidates, results, certificate)
                    self.assertEqual(stale["state"], "invalid")
                    self.assertIn("cached_winner_certificate_invalid", stale["validation_errors"])
                    collector._atomic_json(certificate, initial)

    def test_atomic_json_refuses_nan_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                collector._atomic_json(Path(temp) / "status.json", {"number": float("nan")})


if __name__ == "__main__":
    unittest.main()
