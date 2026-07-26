from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import shutil
import unittest

PACKAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE))

from stepgame_campaign import (
    CampaignError, CampaignHardStop, CampaignTransientError,
)
from stepgame_qualification import (
    _run_qualification_unchecked, _validate_response, _validate_task_protocol,
    run_qualification,
)
from stepgame_freeze import build_freeze


def item() -> dict[str, object]:
    raw = b"1 Ada is to the left of Bea.\n2 What is the relation of the agent Ada to the agent Bea?\tleft\t1\n"
    digest = hashlib.sha256(raw).hexdigest()
    return {
        "id": f"stepgame:test:k4:left:{digest}", "split": "test", "hop": 4,
        "label": "left", "source_file": "qa4_test.txt",
        "source_file_sha256": digest, "raw_example_sha256": digest,
        "raw_example": raw.decode(),
        "story": [{"source": "Ada", "target": "Bea", "direction": "left", "evidence_sentence_id": 1}],
        "story_text": [{"sentence_id": 1, "text": "Ada is to the left of Bea."}],
        "question": {"source": "Ada", "target": "Bea", "text": "What is the relation of the agent Ada to the agent Bea?"},
        "answer": "left",
    }


class Transport:
    def __init__(self, barrier: threading.Barrier | None = None) -> None:
        self.barrier = barrier
    def request(self, request: dict[str, object], key: str) -> dict[str, object]:
        if self.barrier is not None:
            self.barrier.wait(timeout=5)
        if request.get("tools"):
            graph = {"nodes": ["Ada", "Bea"], "edges": [{"source": "Ada", "target": "Bea", "direction": "left", "evidence_sentence_id": 1}]}
            return {"type": "response", "status": "completed", "model": request["model"], "output": [{"type": "function_call", "name": "SpatialConstraintGraph", "arguments": json.dumps(graph)}]}
        if "Record every explicitly stated" in str(request["input"]):
            return {"type": "response", "status": "completed", "model": request["model"], "output_text": "1: Ada is to the left of Bea."}
        return {"type": "response", "status": "completed", "model": request["model"], "output_text": '{"answer":"left"}'}


class QualificationTests(unittest.TestCase):
    def test_task_protocol_rejects_function_call_plus_answer_message(self) -> None:
        current = item()
        graph = {
            "nodes": ["Ada", "Bea"],
            "edges": [{"source": "Ada", "target": "Bea", "direction": "left", "evidence_sentence_id": 1}],
        }
        response = {
            "object": "response",
            "status": "completed",
            "model": "gpt-5.6-terra",
            "output": [
                {"type": "reasoning", "summary": []},
                {"type": "function_call", "name": "SpatialConstraintGraph", "arguments": json.dumps(graph)},
                {"type": "message", "content": [{"type": "output_text", "text": '{"answer":"left"}'}]},
            ],
        }
        with self.assertRaises(CampaignError):
            _validate_task_protocol(response, current, "StructuredT1")

    def test_mixed_task_protocol_results_pass_capacity_and_are_audited(self) -> None:
        class MixedProtocolTransport(Transport):
            def __init__(self) -> None:
                super().__init__(threading.Barrier(12))
            def request(self, request: dict[str, object], key: str) -> dict[str, object]:
                if self.barrier is not None:
                    self.barrier.wait(timeout=5)
                if request.get("tools"):
                    graph = {"nodes": ["Ada", "Bea"], "edges": [{"source": "Ada", "target": "Bea", "direction": "left", "evidence_sentence_id": 1}]}
                    return {"object": "response", "status": "completed", "model": request["model"], "output": [{"type": "function_call", "name": "SpatialConstraintGraph", "arguments": json.dumps(graph)}]}
                if "Record every explicitly stated" in str(request["input"]):
                    return {"object": "response", "status": "completed", "model": request["model"], "output_text": "1: Ada is to the left of Bea."}
                return {"object": "response", "status": "completed", "model": request["model"], "output_text": "not valid task output"}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); current = item(); source = root / "source"; manifest = root / "manifest.json"; source.mkdir()
            shutil.copyfile(PACKAGE / "data" / "source" / "correct.py", source / "correct.py")
            source.joinpath("qa4_test.txt").write_text(str(current["raw_example"]), encoding="utf-8")
            manifest.write_text(json.dumps([current]), encoding="utf-8")
            frozen = root / "freeze.json"; build_freeze(PACKAGE, frozen, "mixed", "2026-07-26T00:00:00Z")
            artifact = _run_qualification_unchecked(manifest, root / "qualification.json", MixedProtocolTransport(), candidates=(12,), source_dir=source, endpoint_snapshot="mixed", freeze_path=frozen)
            self.assertTrue(artifact["ok"])
            self.assertEqual(artifact["final_failures"], [])
            self.assertEqual(artifact["task_protocol_failures"], 8)
            self.assertEqual(artifact["task_protocol_failure_rate"], 8 / 12)
            audits = [json.loads(path.read_text(encoding="utf-8")) for path in (root / "qualification_requests" / "c12").glob("*.json")]
            completed = [audit["attempts"][-1] for audit in audits]
            self.assertTrue(all(attempt["status"] == "complete" and "raw_response" in attempt for attempt in completed))
            self.assertEqual(sum(not attempt["task_protocol_valid"] for attempt in completed), 8)
            self.assertTrue(all(isinstance(attempt["task_protocol_error"], str) for attempt in completed if not attempt["task_protocol_valid"]))
            self.assertTrue(all(attempt["task_protocol_error"] is None for attempt in completed if attempt["task_protocol_valid"]))

    def test_cli_help_documents_package_relative_defaults_and_absolute_output(self) -> None:
        result = subprocess.run(
            [sys.executable, str(PACKAGE / "stepgame_qualification.py"), "--help"],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        for option in (
            "--manifest", "--artifact", "--source-dir", "--freeze-path",
        ):
            self.assertIn(option, result.stdout)
        self.assertNotIn("--candidates", result.stdout)
        self.assertIn(str(PACKAGE / "results" / "qualification.json"), result.stdout)
        self.assertIn(str(PACKAGE / "data" / "manifests" / "stepgame_test.json"), result.stdout)
        self.assertNotIn("stepgame_dev.json", result.stdout)
        self.assertIn("relative to package root", result.stdout)

    def test_accepts_raw_responses_object_and_retries_same_key_after_429(self) -> None:
        class RawRetryTransport(Transport):
            def __init__(self) -> None:
                super().__init__(); self.keys: list[str] = []; self.calls = 0; self.retry_key = ""; self.barrier = threading.Barrier(12)
            def request(self, request: dict[str, object], key: str) -> dict[str, object]:
                self.keys.append(key); self.calls += 1
                if self.calls == 1:
                    self.retry_key = key
                    raise CampaignTransientError("http=429")
                self.barrier.wait(timeout=5)
                if request.get("tools"):
                    graph = {"nodes": ["Ada", "Bea"], "edges": [{"source": "Ada", "target": "Bea", "direction": "left", "evidence_sentence_id": 1}]}
                    return {"object": "response", "status": "completed", "model": request["model"], "output": [{"type": "function_call", "name": "SpatialConstraintGraph", "arguments": json.dumps(graph)}]}
                if "Record every explicitly stated" in str(request["input"]):
                    return {"object": "response", "status": "completed", "model": request["model"], "output": [{"type": "message", "content": [{"type": "output_text", "text": "1: Ada is to the left of Bea."}]}]}
                return {"object": "response", "status": "completed", "model": request["model"], "output": [{"type": "message", "content": [{"type": "output_text", "text": '{"answer":"left"}'}]}]}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); current = item(); source = root / "source"; manifest = root / "manifest.json"; source.mkdir()
            shutil.copyfile(PACKAGE / "data" / "source" / "correct.py", source / "correct.py")
            source.joinpath("qa4_test.txt").write_text(str(current["raw_example"]), encoding="utf-8")
            manifest.write_text(json.dumps([current]), encoding="utf-8")
            transport = RawRetryTransport()
            frozen = root / "freeze.json"; build_freeze(PACKAGE, frozen, "snap", "2026-07-26T00:00:00Z")
            artifact = _run_qualification_unchecked(manifest, root / "qualification.json", transport, candidates=(12,), source_dir=source, endpoint_snapshot="snap", freeze_path=frozen)
            self.assertTrue(artifact["ok"])
            self.assertGreaterEqual(transport.keys.count(transport.retry_key), 2)
            audit_files = sorted((root / "qualification_requests" / "c12").glob("*.json"))
            self.assertEqual(len(audit_files), 12)
            audits = [json.loads(path.read_text(encoding="utf-8")) for path in audit_files]
            retried = [audit for audit in audits if len(audit["attempts"]) == 2]
            self.assertEqual(len(retried), 1)
            attempts = retried[0]["attempts"]
            self.assertEqual([attempt["status"] for attempt in attempts], ["transient", "complete"])
            self.assertEqual({attempt["idempotency_key"] for attempt in attempts}, {retried[0]["idempotency_key"]})
            self.assertEqual((attempts[0]["task_protocol_valid"], attempts[0]["task_protocol_error"]), (None, None))
            self.assertEqual((attempts[1]["task_protocol_valid"], attempts[1]["task_protocol_error"]), (True, None))
            self.assertIn("raw_response", attempts[1])
            self.assertNotIn("secret", json.dumps(retried[0]).lower())
            self.assertEqual(retried[0]["item_id"], current["id"])
            self.assertIn(retried[0]["model"], {"gpt-5.6-terra", "gpt-5.6-luna"})
            self.assertIn(retried[0]["stage"], {"Direct", "ProseT1", "ProseT2", "StructuredT1", "StructuredT2", "Gold"})
            self.assertEqual(retried[0]["endpoint_snapshot"], "snap")

    def test_fallback_tiers_use_disjoint_keys_and_count_exhausted_transients(self) -> None:
        class FallbackTransport(Transport):
            def __init__(self) -> None:
                super().__init__()
                self.lock = threading.Lock()
                self.failing_key: str | None = None
            def request(self, request: dict[str, object], key: str) -> dict[str, object]:
                with self.lock:
                    if self.failing_key is None:
                        self.failing_key = key
                    fail = key == self.failing_key
                time.sleep(0.02)
                if fail:
                    raise CampaignTransientError("http=429")
                return super().request(request, key)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); current = item(); source = root / "source"; manifest = root / "manifest.json"; source.mkdir()
            shutil.copyfile(PACKAGE / "data" / "source" / "correct.py", source / "correct.py")
            source.joinpath("qa4_test.txt").write_text(str(current["raw_example"]), encoding="utf-8")
            manifest.write_text(json.dumps([current]), encoding="utf-8")
            frozen = root / "freeze.json"; build_freeze(PACKAGE, frozen, "tiers", "2026-07-26T00:00:00Z")
            artifact = _run_qualification_unchecked(
                manifest, root / "qualification.json", FallbackTransport(),
                candidates=(12, 6), source_dir=source,
                endpoint_snapshot="tiers", freeze_path=frozen,
            )
            self.assertEqual(artifact["candidate"], 6)
            self.assertEqual(artifact["rounds"][0]["transient_attempts"], 3)
            tier_keys = []
            for candidate in (12, 6):
                files = sorted((root / "qualification_requests" / f"c{candidate}").glob("*.json"))
                self.assertEqual(len(files), candidate)
                tier_keys.append({
                    json.loads(path.read_text(encoding="utf-8"))["idempotency_key"]
                    for path in files
                })
            self.assertTrue(tier_keys[0].isdisjoint(tier_keys[1]))
            failed = [
                json.loads(path.read_text(encoding="utf-8"))
                for path in (root / "qualification_requests" / "c12").glob("*.json")
                if len(json.loads(path.read_text(encoding="utf-8"))["attempts"]) == 3
            ]
            self.assertEqual(len(failed), 1)
            self.assertEqual(
                {attempt["idempotency_key"] for attempt in failed[0]["attempts"]},
                {failed[0]["idempotency_key"]},
            )

    def test_rejects_noncompleted_status_and_unknown_artifact_uses_completed_highwater(self) -> None:
        current = item()
        with self.assertRaises(CampaignError):
            _validate_response({
                "object": "response",
                "status": "in_progress",
                "model": "gpt-5.6-terra",
                "output_text": '{"answer":"left"}',
            }, current, "gpt-5.6-terra", "Direct")
        with self.assertRaises(CampaignError):
            _validate_response({
                "object": "response",
                "status": "completed",
                "model": "wrong-model",
                "output_text": '{"answer":"left"}',
            }, current, "gpt-5.6-terra", "Direct")
        with self.assertRaisesRegex(CampaignError, "not completed"):
            _validate_response({
                "object": "response",
                "model": "gpt-5.6-terra",
                "output_text": '{"answer":"left"}',
            }, current, "gpt-5.6-terra", "Direct")
        class UnknownTransport(Transport):
            def request(self, request: dict[str, object], key: str) -> dict[str, object]:
                raise TimeoutError("unknown")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); source = root / "source"; manifest = root / "manifest.json"; source.mkdir()
            shutil.copyfile(PACKAGE / "data" / "source" / "correct.py", source / "correct.py")
            source.joinpath("qa4_test.txt").write_text(str(current["raw_example"]), encoding="utf-8")
            manifest.write_text(json.dumps([current]), encoding="utf-8")
            frozen = root / "freeze.json"; build_freeze(PACKAGE, frozen, "unknown", "2026-07-26T00:00:00Z")
            artifact_path = root / "qualification.json"
            with self.assertRaises(CampaignHardStop):
                _run_qualification_unchecked(
                    manifest, artifact_path, UnknownTransport(),
                    candidates=(12, 6), source_dir=source,
                    endpoint_snapshot="unknown", freeze_path=frozen,
                )
            artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
            self.assertEqual(artifact["highwater"], 0)

    def test_wrong_model_is_a_final_failure_with_null_task_protocol_audit(self) -> None:
        class WrongModelTransport(Transport):
            def request(self, request: dict[str, object], key: str) -> dict[str, object]:
                return {"object": "response", "status": "completed", "model": "wrong-model"}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); current = item(); source = root / "source"; manifest = root / "manifest.json"; source.mkdir()
            shutil.copyfile(PACKAGE / "data" / "source" / "correct.py", source / "correct.py")
            source.joinpath("qa4_test.txt").write_text(str(current["raw_example"]), encoding="utf-8")
            manifest.write_text(json.dumps([current]), encoding="utf-8")
            frozen = root / "freeze.json"; build_freeze(PACKAGE, frozen, "wrong-model", "2026-07-26T00:00:00Z")
            artifact_path = root / "qualification.json"
            with self.assertRaisesRegex(CampaignError, "global transport/envelope/model failure"):
                _run_qualification_unchecked(manifest, artifact_path, WrongModelTransport(), candidates=(12,), source_dir=source, endpoint_snapshot="wrong-model", freeze_path=frozen)
            artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
            self.assertEqual(artifact["reason"], "global_final_failure")
            audit = json.loads(next((root / "qualification_requests" / "c12").glob("*.json")).read_text(encoding="utf-8"))
            attempt = audit["attempts"][-1]
            self.assertEqual((attempt["status"], attempt["task_protocol_valid"], attempt["task_protocol_error"]), ("final", None, None))

    def test_qualification_validates_frozen_parser_and_writes_binding_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source"
            source.mkdir()
            shutil.copyfile(PACKAGE / "data" / "source" / "correct.py", source / "correct.py")
            current = item()
            source.joinpath("qa4_test.txt").write_text(str(current["raw_example"]), encoding="utf-8")
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps([current]), encoding="utf-8")
            frozen = root / "freeze.json"; build_freeze(PACKAGE, frozen, "fixed", "2026-07-26T00:00:00Z")
            artifact = _run_qualification_unchecked(manifest, root / "qualification.json", Transport(threading.Barrier(256)), candidates=(256,), source_dir=source, endpoint_snapshot="fixed", freeze_path=frozen)
            self.assertTrue(artifact["ok"])
            self.assertEqual(artifact["logical_requests"], 256)
            self.assertEqual(artifact["highwater"], 256)
            self.assertEqual(artifact["final_failures"], [])
            self.assertEqual(set(artifact["models"]), {"gpt-5.6-terra", "gpt-5.6-luna"})
            self.assertEqual(len(artifact["freeze_sha256"]), 64)
            self.assertEqual(len(artifact["qualification_code_sha256"]), 64)
            coverage = artifact["stage_model_coverage"]
            self.assertEqual(len(coverage), 12)
            self.assertTrue(all(count > 0 for count in coverage.values()))

    def test_public_wrapper_rejects_custom_ladder_and_subset_before_transport(self) -> None:
        class CountingTransport(Transport):
            def __init__(self) -> None:
                super().__init__()
                self.calls = 0
                self.endpoint_snapshot = "public"
            def request(self, request: dict[str, object], key: str) -> dict[str, object]:
                self.calls += 1
                return super().request(request, key)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subset = root / "subset.json"
            subset.write_text(json.dumps([item()]), encoding="utf-8")
            transport = CountingTransport()
            with self.assertRaisesRegex(CampaignError, "256.*128.*64"):
                run_qualification(
                    subset, root / "qualification.json", transport,
                    candidates=(12,), source_dir=root,
                    endpoint_snapshot="public",
                )
            with self.assertRaisesRegex(CampaignError, "stepgame_test.json"):
                run_qualification(
                    subset, root / "qualification.json", transport,
                    source_dir=root, endpoint_snapshot="public",
                )
            self.assertEqual(transport.calls, 0)


if __name__ == "__main__":
    unittest.main()
