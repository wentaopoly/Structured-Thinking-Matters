from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
import sys

PACKAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE))
from toolchoice_freeze import build_freeze, canonical_json_bytes
from toolchoice_live_gate import LiveGateError, _read, validate_live_gate
from toolchoice_qualification import (
    CATEGORIES,
    LIVE_LOCK_SHA256,
    REQUIRED_RUNTIME_DEPENDENCIES,
    _requests,
)


def good_artifact(freeze: Path) -> dict[str, object]:
    calibration = json.loads((PACKAGE / "manifests/qualification_64.json").read_text())
    records = []
    import hashlib
    for category, calibration_id, request, logical_id in _requests(calibration, "s"):
        records.append({"category": category, "calibration_id": calibration_id, "logical_request_id": logical_id, "request_sha256": hashlib.sha256(canonical_json_bytes(request)).hexdigest(), "audit_complete": True, "timestamps": {"started_at": 1.0, "ended_at": 2.0}, "latency_ms": 1.0, "envelope": {"model": "gpt-5.6-terra", "status": "completed", "object": "response", "response_id": "r", "usage": {"input_tokens": 1}}, "task_protocol_valid": False, "error": None, "classification": "success"})
    audit_config = {
        "sdk_version": "2.32.0",
        "httpx_version": "0.28.1",
        "max_connections": 64,
        "max_keepalive_connections": 64,
        "retries": 0,
        "timeout": 480.0,
        "base_url_host": "llm-proxy.ftai.chat",
        "lock_sha256": LIVE_LOCK_SHA256,
        "runtime_dependencies": dict(REQUIRED_RUNTIME_DEPENDENCIES),
    }
    return {"artifact_version": 3, "ok": True, "endpoint_snapshot": "s", "model": "gpt-5.6-terra", "concurrency": 64, "ready_barrier": 64, "adapter_in_flight_highwater": 64, "audit_config": audit_config, "counts": {category: 64 for category in CATEGORIES}, "failures": {"transport": 0, "http": 0, "model": 0, "completion": 0, "unknown": 0}, "records": records, "freeze_sha256": hashlib.sha256(freeze.read_bytes()).hexdigest()}


class LiveGateTests(unittest.TestCase):
    def test_rejects_noncanonical_nan_and_string_boolean_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "invalid.json"
            path.write_text('{"x": NaN}\n')
            with self.assertRaises(LiveGateError):
                _read(path)
            path.write_text('{"x":true}')
            with self.assertRaises(LiveGateError):
                _read(path)

    def test_gate_accepts_only_exact_calibration_matrix(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            freeze, qualification = root / "freeze.json", root / "qualification.json"
            build_freeze(PACKAGE, freeze, "s", "2026-07-27T00:00:00Z")
            artifact = good_artifact(freeze)
            qualification.write_bytes(canonical_json_bytes(artifact))
            self.assertEqual(len(validate_live_gate(PACKAGE, freeze, qualification, "s")), 64)
            artifact["records"][0]["logical_request_id"] = artifact["records"][1]["logical_request_id"]
            qualification.write_bytes(canonical_json_bytes(artifact))
            with self.assertRaises(LiveGateError):
                validate_live_gate(PACKAGE, freeze, qualification, "s")

    def test_gate_rejects_each_frozen_invariant(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            freeze, qualification = root / "freeze.json", root / "qualification.json"
            build_freeze(PACKAGE, freeze, "s", "2026-07-27T00:00:00Z")
            mutations = []
            for mutate in (
                lambda value: value.update(ok=False),
                lambda value: value.update(concurrency=63),
                lambda value: value["audit_config"].update(max_connections=63),
                lambda value: value["audit_config"].update(max_keepalive_connections=True),
                lambda value: value["audit_config"].update(retries=False),
                lambda value: value["audit_config"].update(timeout=True),
                lambda value: value["audit_config"].update(lock_sha256="0" * 64),
                lambda value: value["audit_config"].update(lock_sha256=True),
                lambda value: value["audit_config"].update(runtime_dependencies={"openai": "2.32.0"}),
                lambda value: value["audit_config"]["runtime_dependencies"].update(jiter=""),
                lambda value: value["audit_config"]["runtime_dependencies"].update(httpx=True),
                lambda value: value.update(ready_barrier=63),
                lambda value: value.update(freeze_sha256="bad"),
                lambda value: value["counts"].update({"Auto-T1": 63}),
                lambda value: value["failures"].update({"http": 1}),
                lambda value: value["records"].pop(),
                lambda value: value["records"][0]["timestamps"].update(started_at=True),
                lambda value: value["records"][0]["envelope"].update(model="other"),
                lambda value: value["records"][0]["envelope"].update(response_id=""),
                lambda value: value["records"][0]["envelope"].update(usage=None),
                lambda value: value["records"][0]["envelope"].update(usage=[]),
                lambda value: value["records"][0].update(classification="model"),
                lambda value: value["records"][0].update(calibration_id="foreign"),
                lambda value: value["records"][0].update(logical_request_id="foreign-logical-id"),
                lambda value: value["records"][0].update(request_sha256="0" * 64),
            ):
                artifact = good_artifact(freeze)
                mutate(artifact)
                mutations.append(artifact)
            for artifact in mutations:
                qualification.write_bytes(canonical_json_bytes(artifact))
                with self.assertRaises(LiveGateError):
                    validate_live_gate(PACKAGE, freeze, qualification, "s")
