from __future__ import annotations

import copy
import hashlib
import json
import shutil
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path


PACKAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE))

from stepgame_freeze import build_freeze
from stepgame_campaign import CampaignTransientError
from stepgame_live_gate import (
    LiveGateError, _attempt_totals, _capacity_ok, _object,
    validate_qualification,
)
from stepgame_qualification import _run_qualification_unchecked, _task_protocol_outcome


MODELS = ("gpt-5.6-terra", "gpt-5.6-luna")
STAGES = ("Direct", "ProseT1", "ProseT2", "StructuredT1", "StructuredT2", "Gold")


def _write_canonical(path: Path, value: object) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _item() -> dict[str, object]:
    raw = (
        "1 Ada is to the left of Bea.\n"
        "2 What is the relation of the agent Ada to the agent Bea?\tleft\t1\n"
    )
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return {
        "id": f"stepgame:test:k4:left:{digest}",
        "split": "test",
        "hop": 4,
        "label": "left",
        "source_file": "qa4_test.txt",
        "source_file_sha256": digest,
        "raw_example_sha256": digest,
        "raw_example": raw,
        "story": [{"source": "Ada", "target": "Bea", "direction": "left", "evidence_sentence_id": 1}],
        "story_text": [{"sentence_id": 1, "text": "Ada is to the left of Bea."}],
        "question": {"source": "Ada", "target": "Bea", "text": "What is the relation of the agent Ada to the agent Bea?"},
        "answer": "left",
    }


class _Transport:
    def __init__(self) -> None:
        self._barrier = threading.Barrier(12)

    def request(self, request: dict[str, object], _key: str) -> dict[str, object]:
        self._barrier.wait(timeout=5)
        if request.get("tools"):
            graph = {
                "nodes": ["Ada", "Bea"],
                "edges": [{"source": "Ada", "target": "Bea", "direction": "left", "evidence_sentence_id": 1}],
            }
            return {
                "object": "response",
                "status": "completed",
                "model": request["model"],
                "output": [{"type": "function_call", "name": "SpatialConstraintGraph", "arguments": json.dumps(graph)}],
            }
        if "Record every explicitly stated" in str(request["input"]):
            return {"object": "response", "status": "completed", "model": request["model"], "output_text": "1: Ada is to the left of Bea."}
        return {"object": "response", "status": "completed", "model": request["model"], "output_text": '{"answer":"left"}'}


class LiveGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._temporary = tempfile.TemporaryDirectory()
        cls.root = Path(cls._temporary.name)
        cls.source_dir = cls.root / "source"
        cls.source_dir.mkdir()
        shutil.copyfile(PACKAGE / "data" / "source" / "correct.py", cls.source_dir / "correct.py")
        current = _item()
        (cls.source_dir / "qa4_test.txt").write_text(str(current["raw_example"]), encoding="utf-8")
        cls.manifest = cls.root / "manifest.json"
        _write_canonical(cls.manifest, [current])
        cls.freeze = cls.root / "freeze.json"
        cls.endpoint = "live-gate-test-snapshot"
        build_freeze(PACKAGE, cls.freeze, cls.endpoint, "2026-07-26T00:00:00Z")
        cls.artifact = cls.root / "qualification.json"
        result = _run_qualification_unchecked(
            cls.manifest,
            cls.artifact,
            _Transport(),
            candidates=(12,),
            source_dir=cls.source_dir,
            endpoint_snapshot=cls.endpoint,
            freeze_path=cls.freeze,
        )
        assert result["ok"] is True
        cls._artifact_bytes = cls.artifact.read_bytes()
        cls._audit_bytes = {
            path: path.read_bytes()
            for path in (cls.root / "qualification_requests" / "c12").glob("*.json")
        }

    @classmethod
    def tearDownClass(cls) -> None:
        cls._temporary.cleanup()

    def setUp(self) -> None:
        self._restore()

    def tearDown(self) -> None:
        self._restore()

    def _restore(self) -> None:
        self.artifact.write_bytes(self._artifact_bytes)
        for path, content in self._audit_bytes.items():
            path.write_bytes(content)

    def _validate(self) -> str:
        return validate_qualification(
            self.artifact,
            self.endpoint,
            12,
            MODELS,
            (12,),
            STAGES,
            self.manifest,
            self.source_dir,
            self.freeze,
            PACKAGE / "stepgame_qualification.py",
        )

    def _artifact_value(self) -> dict[str, object]:
        return json.loads(self.artifact.read_text(encoding="utf-8"))

    def _audit_path(self, index: int = 0) -> Path:
        return self.root / "qualification_requests" / "c12" / f"{index:04d}.json"

    def _audit_value(self, index: int = 0) -> dict[str, object]:
        return json.loads(self._audit_path(index).read_text(encoding="utf-8"))

    def test_accepts_a_real_small_qualification_artifact(self) -> None:
        digest = self._validate()
        self.assertEqual(digest, hashlib.sha256(self._artifact_bytes).hexdigest())

    def test_low_level_gate_types_and_attempt_metadata_are_fail_closed(self) -> None:
        self.assertFalse(_capacity_ok(True, 1, 1, 0, []))
        self.assertFalse(_capacity_ok(1, True, 1, 0, []))
        self.assertFalse(_capacity_ok(1, 1, 0, 0, []))
        self.assertFalse(_capacity_ok(1, 1, 1, True, []))
        nonobject = self.root / "nonobject.json"
        _write_canonical(nonobject, [])
        with self.assertRaisesRegex(LiveGateError, "object required"):
            _object(nonobject)
        with self.assertRaisesRegex(LiveGateError, "retry count"):
            _attempt_totals(self._audit_path(), [], "key")
        invalid_attempt = [{
            "latency_ms": "bad", "status": "complete", "error": None,
            "idempotency_key": "key", "task_protocol_valid": True,
            "task_protocol_error": None,
        }]
        with self.assertRaisesRegex(LiveGateError, "attempt invalid"):
            _attempt_totals(self._audit_path(), invalid_attempt, "key")
        bad_metadata = [{
            "latency_ms": 1.0, "status": "complete", "error": None,
            "idempotency_key": "key", "task_protocol_valid": "yes",
            "task_protocol_error": None,
        }]
        with self.assertRaisesRegex(LiveGateError, "task protocol metadata"):
            _attempt_totals(self._audit_path(), bad_metadata, "key")
        mismatched = [{
            "latency_ms": 1.0, "status": "complete", "error": None,
            "idempotency_key": "key", "task_protocol_valid": False,
            "task_protocol_error": None,
        }]
        with self.assertRaisesRegex(LiveGateError, "validity/error mismatch"):
            _attempt_totals(self._audit_path(), mismatched, "key")
        artifact = self._artifact_value()
        artifact["rounds"] = []
        _write_canonical(self.artifact, artifact)
        with self.assertRaisesRegex(LiveGateError, "rounds schema"):
            self._validate()

    def test_accepts_audited_task_protocol_failure_but_rejects_forged_metadata(self) -> None:
        artifact = self._artifact_value()
        audit = self._audit_value(2)
        raw_response = audit["attempts"][-1]["raw_response"]
        raw_response["output_text"] = '{"answer":"up"}'
        protocol_valid, protocol_error = _task_protocol_outcome(raw_response, _item(), str(audit["stage"]))
        if protocol_valid or protocol_error is None:
            self.fail("invalid task response unexpectedly passed")
        audit["attempts"][-1]["task_protocol_valid"] = False
        audit["attempts"][-1]["task_protocol_error"] = protocol_error
        for container in (artifact, artifact["rounds"][0]):
            container["task_protocol_failures"] = 1
            container["task_protocol_failure_rate"] = 1 / 12
        _write_canonical(self.artifact, artifact)
        _write_canonical(self._audit_path(2), audit)
        self.assertEqual(self._validate(), hashlib.sha256(self.artifact.read_bytes()).hexdigest())

        audit["attempts"][-1]["task_protocol_error"] = "forged parser evidence"
        _write_canonical(self._audit_path(2), audit)
        with self.assertRaises(LiveGateError):
            self._validate()

    def test_rejects_completed_audit_with_missing_response_status(self) -> None:
        audit = self._audit_value()
        audit["attempts"][-1]["raw_response"].pop("status")
        _write_canonical(self._audit_path(), audit)
        with self.assertRaisesRegex(LiveGateError, "completed response invalid"):
            self._validate()

    def test_accepts_audited_transient_fallback_round(self) -> None:
        class FallbackTransport(_Transport):
            def __init__(self) -> None:
                self._barrier = None
                self._lock = threading.Lock()
                self._failing_key: str | None = None

            def request(self, request: dict[str, object], key: str) -> dict[str, object]:
                with self._lock:
                    if self._failing_key is None:
                        self._failing_key = key
                    fail = key == self._failing_key
                time.sleep(0.02)
                if fail:
                    raise CampaignTransientError("http=429")
                if request.get("tools"):
                    graph = {
                        "nodes": ["Ada", "Bea"],
                        "edges": [{"source": "Ada", "target": "Bea", "direction": "left", "evidence_sentence_id": 1}],
                    }
                    return {"object": "response", "status": "completed", "model": request["model"], "output": [{"type": "function_call", "name": "SpatialConstraintGraph", "arguments": json.dumps(graph)}]}
                if "Record every explicitly stated" in str(request["input"]):
                    return {"object": "response", "status": "completed", "model": request["model"], "output_text": "1: Ada is to the left of Bea."}
                return {"object": "response", "status": "completed", "model": request["model"], "output_text": '{"answer":"left"}'}

        artifact = self.root / "fallback.json"
        result = _run_qualification_unchecked(
            self.manifest, artifact, FallbackTransport(), candidates=(24, 12),
            source_dir=self.source_dir, endpoint_snapshot=self.endpoint,
            freeze_path=self.freeze,
        )
        self.assertEqual(result["candidate"], 12)
        digest = validate_qualification(
            artifact, self.endpoint, 12, MODELS, (24, 12), STAGES,
            self.manifest, self.source_dir, self.freeze,
            PACKAGE / "stepgame_qualification.py",
        )
        self.assertEqual(digest, hashlib.sha256(artifact.read_bytes()).hexdigest())

    def test_rejects_artifact_binding_capacity_coverage_and_rates(self) -> None:
        cases = (
            ("endpoint", lambda value: value.__setitem__("endpoint_snapshot", "other")),
            ("freeze", lambda value: value.__setitem__("freeze_sha256", "0" * 64)),
            ("code", lambda value: value.__setitem__("qualification_code_sha256", "0" * 64)),
            ("capacity", lambda value: value.__setitem__("candidate", 6)),
            ("rate", lambda value: (value.__setitem__("transient_rate", 0.16), value["rounds"][0].__setitem__("transient_rate", 0.16))),
            ("nan", lambda value: (value.__setitem__("transient_rate", float("nan")), value["rounds"][0].__setitem__("transient_rate", float("nan")))),
            ("infinity", lambda value: (value.__setitem__("transient_rate", float("inf")), value["rounds"][0].__setitem__("transient_rate", float("inf")))),
            ("coverage", lambda value: value["stage_model_coverage"].__setitem__("gpt-5.6-terra:Direct", 0)),
            ("round-rate", lambda value: value["rounds"][0].__setitem__("transient_rate", 0.16)),
        )
        for name, mutate in cases:
            with self.subTest(name=name):
                value = self._artifact_value()
                mutate(value)
                _write_canonical(self.artifact, value)
                with self.assertRaises(LiveGateError):
                    self._validate()
                self._restore()

    def test_rejects_noncanonical_artifact_and_audit_json(self) -> None:
        self.artifact.write_text(json.dumps(self._artifact_value(), indent=4, sort_keys=True) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(LiveGateError, "noncanonical JSON"):
            self._validate()
        self._restore()
        audit = self._audit_path()
        audit.write_text(json.dumps(self._audit_value(), indent=4, sort_keys=True) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(LiveGateError, "noncanonical JSON"):
            self._validate()

    def test_rejects_audit_totals_request_key_and_response_protocol_tampering(self) -> None:
        def audit_totals() -> None:
            artifact = self._artifact_value()
            artifact["attempts"] = 13
            artifact["rounds"][0]["attempts"] = 13
            _write_canonical(self.artifact, artifact)

        def request() -> None:
            audit = self._audit_value()
            audit["request"] = {**audit["request"], "model": "tampered"}
            _write_canonical(self._audit_path(), audit)

        def key() -> None:
            audit = self._audit_value()
            audit["idempotency_key"] = "not-the-derived-key"
            _write_canonical(self._audit_path(), audit)

        def parser() -> None:
            audit = self._audit_value(2)
            audit["attempts"][-1]["raw_response"]["output_text"] = '{"answer":"up"}'
            _write_canonical(self._audit_path(2), audit)

        for name, mutate in (("totals", audit_totals), ("request", request), ("key", key), ("parser", parser)):
            with self.subTest(name=name):
                mutate()
                with self.assertRaises(LiveGateError):
                    self._validate()
                self._restore()

    def test_rejects_audit_file_schema_retry_and_final_status_tampering(self) -> None:
        def missing_file() -> None:
            self._audit_path(11).unlink()

        def schema() -> None:
            audit = self._audit_value()
            audit["unexpected"] = True
            _write_canonical(self._audit_path(), audit)

        def retry_status() -> None:
            audit = self._audit_value()
            complete = copy.deepcopy(audit["attempts"][-1])
            audit["attempts"] = [{"latency_ms": 1.0, "status": "complete", "error": None, "idempotency_key": audit["idempotency_key"]}, complete]
            _write_canonical(self._audit_path(), audit)

        def final_status() -> None:
            audit = self._audit_value()
            audit["attempts"][-1]["status"] = "transient"
            _write_canonical(self._audit_path(), audit)

        for name, mutate in (("missing-file", missing_file), ("schema", schema), ("retry-status", retry_status), ("final-status", final_status)):
            with self.subTest(name=name):
                mutate()
                with self.assertRaises(LiveGateError):
                    self._validate()
                self._restore()


if __name__ == "__main__":
    unittest.main()
