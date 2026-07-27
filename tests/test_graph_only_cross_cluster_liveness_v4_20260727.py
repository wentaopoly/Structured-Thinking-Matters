from __future__ import annotations

import importlib.util
import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "graph_liveness_v4",
    ROOT / "scripts/graph_only_cross_cluster_liveness_v4_20260727.py",
)
v4 = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(v4)
FINALIZER_SPEC = importlib.util.spec_from_file_location(
    "graph_finalizer_v4_test",
    ROOT / "scripts/finalize_graph_only_no_premise_race_20260727.py",
)
finalizer = importlib.util.module_from_spec(FINALIZER_SPEC)
assert FINALIZER_SPEC.loader is not None
FINALIZER_SPEC.loader.exec_module(finalizer)


class CrossClusterLivenessV4Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.temporary = tempfile.TemporaryDirectory()
        cls.evidence = Path(cls.temporary.name) / "evidence"
        shutil.copytree(v4.EVIDENCE_ROOT, cls.evidence)
        cls.uat_mapping = cls.evidence / "mappings" / (v4.UAT_MAPPING_SHA256 + ".json")
        cls.endpoint = "http://127.0.0.1:18265/api/jobs/" + v4.A100_ID
        cls.metadata = json.loads((cls.evidence / "contracts" / (v4.A100_ID + ".metadata.json")).read_text())

    @classmethod
    def tearDownClass(cls) -> None:
        cls.temporary.cleanup()

    def ray(self, status: str = "RUNNING", *, extra: bool = True) -> bytes:
        value = {
            "submission_id": v4.A100_ID,
            "status": status,
            "start_time": 1_785_000_000_000,
            "end_time": None if status in {"RUNNING", "PENDING"} else 1_785_000_001_000,
            "metadata": self.metadata,
        }
        if status not in {"RUNNING", "PENDING"}:
            value["driver_exit_code"] = 0
        if extra:
            value.update({
                "type": "SUBMISSION", "job_id": "01000000", "driver_info": {},
                "entrypoint": "python worker.py", "message": "running",
                "error_type": None, "runtime_env": {}, "driver_agent_http_address": "x",
                "unknown_future_field": {"ignored": True},
            })
        return json.dumps(value, sort_keys=True).encode()

    def response(self, raw: bytes, method_status: int = 200):
        return method_status, {"Date": format_datetime(datetime.now(timezone.utc), usegmt=True)}, raw, dict(v4.NO_CACHE_HEADERS)

    def chain(self):
        intent_result = v4.publish_observation_intent(
            evidence_root=self.evidence, uat_mapping_path=self.uat_mapping,
        )
        intent = Path(intent_result["intent_path"])
        body = self.ray()
        with patch.object(v4, "_http", side_effect=[self.response(body), self.response(body)]):
            get1_result = v4.capture_live_observation(
                evidence_root=self.evidence, intent_path=intent,
                uat_mapping_path=self.uat_mapping, endpoint=self.endpoint,
                ordinal=1, nonce="A" * 16,
            )
            get1 = Path(get1_result["observation_path"])
            get2_result = v4.capture_live_observation(
                evidence_root=self.evidence, intent_path=intent,
                uat_mapping_path=self.uat_mapping, endpoint=self.endpoint,
                ordinal=2, parent_path=get1, nonce="B" * 16,
            )
        return intent, get1, Path(get2_result["observation_path"])

    def test_dual_mapping_structural_attestation_and_intent(self) -> None:
        attestation = v4.build_structural_attestation(self.evidence)
        self.assertEqual(attestation["terminal_capture_sha256"], v4.H100_CAPTURE_SHA256)
        result = v4.publish_observation_intent(
            evidence_root=self.evidence, uat_mapping_path=self.uat_mapping,
        )
        digest, intent = v4.validate_intent(Path(result["intent_path"]), self.evidence)
        self.assertEqual(digest, result["intent_sha256"])
        self.assertEqual(intent["h100"]["mapping_sha256"], v4.BLCR_MAPPING_SHA256)
        self.assertEqual(intent["a100"]["mapping_sha256"], v4.UAT_MAPPING_SHA256)
        self.assertNotEqual(intent["h100"]["head_uid"], intent["a100"]["head_uid"])

    def test_real_ray_extra_fields_project_only_fixed_allowlist(self) -> None:
        projection = v4.project_job(self.ray(), self.metadata)
        self.assertEqual(set(projection), set(v4.PROJECTED_FIELDS))
        self.assertEqual(projection["status"], "RUNNING")
        raw = json.loads(self.ray())
        raw["metadata"]["additional_launch_attestation"] = "ignored-by-fixed-projection"
        projection_with_metadata_superset = v4.project_job(
            json.dumps(raw).encode(), self.metadata
        )
        self.assertEqual(projection_with_metadata_superset, projection)
        raw["metadata"]["runner_sha256"] = "0" * 64
        with self.assertRaisesRegex(v4.ProtocolError, "metadata_identity"):
            v4.project_job(json.dumps(raw).encode(), self.metadata)
        duplicated = self.ray().decode().replace('"status": "RUNNING"', '"status": "RUNNING", "status": "PENDING"')
        with self.assertRaisesRegex(v4.ProtocolError, "duplicate_json_key"):
            v4.project_job(duplicated.encode(), self.metadata)

    def test_exactly_running_only_and_identical_bodies_are_fresh_by_chain(self) -> None:
        intent, get1, get2 = self.chain()
        _, first = v4.validate_observation(get1, self.evidence)
        _, second = v4.validate_observation(get2, self.evidence)
        self.assertEqual(first["raw_sha256"], second["raw_sha256"])
        self.assertNotEqual(first["nonce"], second["nonce"])
        self.assertEqual(second["parent_sha256"], v4.sha256_file(get1))
        for status in ("PENDING", "SUCCEEDED", "FAILED", "STOPPED"):
            with self.subTest(status=status), patch.object(v4, "_http", return_value=self.response(self.ray(status))):
                with self.assertRaisesRegex(v4.ProtocolError, "not_exactly_running"):
                    v4.capture_live_observation(
                        evidence_root=self.evidence, intent_path=intent,
                        uat_mapping_path=self.uat_mapping, endpoint=self.endpoint,
                        ordinal=1, nonce=("C" + status) * 4,
                    )

    def test_broken_reordered_and_replayed_chain_fails(self) -> None:
        intent, get1, get2 = self.chain()
        certificate = Path(self.temporary.name) / ("valid-" + v4.sha256_file(get2)[:8] + ".json")
        result = v4.publish_certificate(
            evidence_root=self.evidence, intent_path=intent, get1_path=get1,
            get2_path=get2, certificate_path=certificate,
        )
        self.assertEqual(v4.validate_certificate(certificate, self.evidence)[0], result["certificate_sha256"])
        with self.assertRaisesRegex(v4.ProtocolError, "broken_or_replayed"):
            v4.publish_certificate(
                evidence_root=self.evidence, intent_path=intent, get1_path=get1,
                get2_path=get1, certificate_path=Path(self.temporary.name) / "replay.json",
            )
        # Cross-cluster clocks are explicitly non-authoritative.
        loaded = json.loads(certificate.read_text())
        self.assertIs(loaded["cross_cluster_clock_comparison"], False)
        self.assertNotIn("end_time", loaded["selection_rule"])

    def test_cli_certificate_publication_without_hand_edited_dicts(self) -> None:
        intent, get1, get2 = self.chain()
        certificate = Path(self.temporary.name) / ("cli-" + v4.sha256_file(get2)[:8] + ".json")
        output = io.StringIO()
        with redirect_stdout(output):
            code = v4.main([
                "publish-certificate", "--evidence-root", str(self.evidence),
                "--intent", str(intent), "--get1", str(get1), "--get2", str(get2),
                "--certificate", str(certificate),
            ])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["certificate_sha256"], v4.sha256_file(certificate))

    def test_finalizer_accepts_v4_selected_h100_and_natural_shard1(self) -> None:
        intent, get1, get2 = self.chain()
        certificate = Path(self.temporary.name) / ("finalizer-" + v4.sha256_file(get2)[:8] + ".json")
        v4.publish_certificate(
            evidence_root=self.evidence, intent_path=intent, get1_path=get1,
            get2_path=get2, certificate_path=certificate,
        )
        loaded, selected = finalizer.selected_sources(
            certificate, finalizer.DEFAULT_STATUS, finalizer.DEFAULT_COLLECTED,
            self.evidence,
        )
        self.assertEqual(loaded["schema_version"], 4)
        self.assertEqual(selected[0]["candidate"].submission_id, v4.H100_ID)
        self.assertEqual([item["candidate"].shard_index for item in selected], [0, 1])

    def test_h100_capture_and_mapping_mutation_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            evidence = Path(directory) / "evidence"
            shutil.copytree(self.evidence, evidence)
            capture = evidence / "captures" / (v4.H100_CAPTURE_SHA256 + ".json")
            capture.write_bytes(capture.read_bytes() + b" ")
            with self.assertRaisesRegex(v4.ProtocolError, "capture_content_address"):
                v4.build_structural_attestation(evidence)
        with tempfile.TemporaryDirectory() as directory:
            evidence = Path(directory) / "evidence"
            shutil.copytree(self.evidence, evidence)
            mapping = evidence / "mappings" / (v4.BLCR_MAPPING_SHA256 + ".json")
            mapping.write_bytes(mapping.read_bytes() + b" ")
            with self.assertRaisesRegex(v4.ProtocolError, "mapping_content_address"):
                v4.publish_observation_intent(
                    evidence_root=evidence,
                    uat_mapping_path=evidence / "mappings" / (v4.UAT_MAPPING_SHA256 + ".json"),
                )

    def test_dry_run_then_exact_post_and_crash_recovery(self) -> None:
        intent, get1, get2 = self.chain()
        certificate = Path(self.temporary.name) / ("stop-" + v4.sha256_file(get2)[:8] + ".json")
        v4.publish_certificate(
            evidence_root=self.evidence, intent_path=intent, get1_path=get1,
            get2_path=get2, certificate_path=certificate,
        )
        running, stopped = self.ray(), self.ray("STOPPED")
        calls = []
        def fake(url, method="GET"):
            calls.append((url, method))
            if method == "POST":
                return self.response(b'{"stopped":true}', 200)
            return self.response(running if len([x for x in calls if x[1] == "GET"]) % 2 else stopped)
        with patch.object(v4, "_http", side_effect=fake):
            dry = v4.actuate_stop(
                certificate_path=certificate, uat_mapping_path=self.uat_mapping,
                endpoint=self.endpoint, evidence_root=self.evidence,
            )
        self.assertEqual(dry["reason"], "dry_run")
        stop_intent = self.evidence / "liveness_v4" / "stop_intents" / (v4.sha256_file(certificate) + ".json")
        self.assertFalse(stop_intent.exists())
        calls.clear()
        with patch.object(v4, "_http", side_effect=fake):
            acted = v4.actuate_stop(
                certificate_path=certificate, uat_mapping_path=self.uat_mapping,
                endpoint=self.endpoint, evidence_root=self.evidence, execute=True,
            )
        self.assertTrue(acted["acted"])
        self.assertTrue(stop_intent.is_file())
        self.assertEqual([method for _url, method in calls], ["GET", "POST", "GET"])
        self.assertEqual(calls[1][0], "http://127.0.0.1:18265/api/jobs/" + v4.A100_ID + "/stop")
        self.assertTrue(any((self.evidence / "liveness_v4" / "preflight").iterdir()))
        # Crash recovery always re-GETs. If still RUNNING, the stable intent is
        # accepted and the same exact POST may be retried.
        calls.clear()
        with patch.object(v4, "_http", side_effect=[
            self.response(running), self.response(b'{"stopped":true}', 200), self.response(stopped),
        ]):
            recovered = v4.actuate_stop(
                certificate_path=certificate, uat_mapping_path=self.uat_mapping,
                endpoint=self.endpoint, evidence_root=self.evidence, execute=True,
            )
        self.assertTrue(recovered["acted"])

    def test_nonrunning_preflight_never_posts(self) -> None:
        intent, get1, get2 = self.chain()
        certificate = Path(self.temporary.name) / ("terminal-" + v4.sha256_file(get2)[:8] + ".json")
        v4.publish_certificate(
            evidence_root=self.evidence, intent_path=intent, get1_path=get1,
            get2_path=get2, certificate_path=certificate,
        )
        with patch.object(v4, "_http", return_value=self.response(self.ray("SUCCEEDED"))) as http:
            result = v4.actuate_stop(
                certificate_path=certificate, uat_mapping_path=self.uat_mapping,
                endpoint=self.endpoint, evidence_root=self.evidence, execute=True,
            )
        self.assertFalse(result["acted"])
        self.assertEqual(http.call_count, 1)

    def test_integrity_validator_source_is_result_semantics_free(self) -> None:
        source = v4.VALIDATOR.read_text().lower()
        for word in ("outcome", "prediction", "metric", "accuracy", "score", "answer"):
            self.assertNotIn(word, source)


if __name__ == "__main__":
    unittest.main()
