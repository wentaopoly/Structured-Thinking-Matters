from __future__ import annotations

import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

PACKAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE))
from toolchoice_freeze import build_freeze
from toolchoice_qualification import (
    CATEGORIES,
    CONCURRENCY,
    PER_CATEGORY,
    QualificationError,
    LIVE_LOCK_SHA256,
    REQUIRED_RUNTIME_DEPENDENCIES,
    _exception_classification,
    _audit_config,
    _predecessor,
    _requests,
    _response_classification,
    run_qualification,
)


def valid_audit_config() -> dict[str, object]:
    return {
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


class BarrierTransport:
    endpoint_snapshot = "qualification-snapshot"
    audit_config = valid_audit_config()
    def __init__(self, call: dict[str, object]) -> None:
        self.call, self.lock, self.ready = call, threading.Lock(), 0
        self.gate = threading.Event()
    def request(self, request, idempotency_key):
        with self.lock:
            self.ready += 1
            if self.ready == CONCURRENCY:
                self.gate.set()
        self.gate.wait(5)
        if any(item.get("type") == "function_call_output" for item in request["input"]):
            return {"object": "response", "id": idempotency_key, "model": "gpt-5.6-terra", "status": "completed", "usage": {"input_tokens": 7}, "output_text": "intentionally malformed"}
        return {"object": "response", "id": idempotency_key, "model": "gpt-5.6-terra", "status": "completed", "usage": {"input_tokens": 7}, "output": [self.call]}


class QualificationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.items = json.loads((PACKAGE / "manifests/qualification_64.json").read_text())

    def test_builds_exactly_four_times_sixty_four_unique_requests(self) -> None:
        requests = _requests(self.items, "s")
        self.assertEqual(CONCURRENCY, 64)
        self.assertEqual(len(requests), len(CATEGORIES) * PER_CATEGORY)
        self.assertEqual({category: sum(value[0] == category for value in requests) for category in CATEGORIES}, {category: PER_CATEGORY for category in CATEGORIES})
        self.assertEqual(len({entry[3] for entry in requests}), len(CATEGORIES) * PER_CATEGORY)

    def test_turn2_keeps_frozen_output_item_unnested_for_all_arms(self) -> None:
        requests = _requests(self.items, "s")
        for category, calibration_id, request, _logical_id in requests:
            if not category.endswith("T2"):
                continue
            predecessor = next(item["qualification_predecessor"] for item in self.items if item["id"] == calibration_id)
            self.assertEqual(request["input"][-1], predecessor["function_call_output"])

    def test_missing_audit_config_fails_before_dispatch(self) -> None:
        class NoAuditTransport:
            endpoint_snapshot = "qualification-snapshot"

            def request(self, request, idempotency_key):
                raise AssertionError("不应调用 transport")

        with tempfile.TemporaryDirectory() as temporary:
            freeze = Path(temporary) / "freeze.json"
            build_freeze(PACKAGE, freeze, "qualification-snapshot", "2026-07-27T00:00:00Z")
            with self.assertRaises(QualificationError):
                run_qualification(self.items, Path(temporary) / "qualification.json", NoAuditTransport(), freeze)

    def test_qualification_acquires_process_lock_before_dispatch(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            freeze = root / "freeze.json"
            build_freeze(
                PACKAGE,
                freeze,
                "qualification-snapshot",
                "2026-07-27T00:00:00Z",
            )
            call = self.items[0]["qualification_predecessor"]["function_call"]
            transport = BarrierTransport(call)
            with patch(
                "toolchoice_qualification.exclusive_run_lock",
                side_effect=RuntimeError("locked"),
            ), self.assertRaisesRegex(RuntimeError, "locked"):
                run_qualification(
                    self.items,
                    root / "qualification.json",
                    transport,
                    freeze,
                )
            self.assertEqual(transport.ready, 0)

    def test_existing_qualification_fails_before_http_and_keeps_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            freeze, artifact = root / "freeze.json", root / "qualification.json"
            build_freeze(
                PACKAGE,
                freeze,
                "qualification-snapshot",
                "2026-07-27T00:00:00Z",
            )
            artifact.write_bytes(b"old-failed-qualification")
            call = self.items[0]["qualification_predecessor"]["function_call"]
            transport = BarrierTransport(call)
            with self.assertRaises(QualificationError):
                run_qualification(self.items, artifact, transport, freeze)
            self.assertEqual(transport.ready, 0)
            self.assertEqual(artifact.read_bytes(), b"old-failed-qualification")

    def test_audit_config_rejects_boolean_numeric_fields(self) -> None:
        class AuditTransport:
            audit_config: dict[str, object] = {}

        valid = valid_audit_config()
        for key, invalid in (
            ("max_connections", True),
            ("max_keepalive_connections", False),
            ("retries", False),
            ("timeout", True),
        ):
            with self.subTest(key=key):
                transport = AuditTransport()
                transport.audit_config = {**valid, key: invalid}
                with self.assertRaises(QualificationError):
                    _audit_config(transport)

    def test_audit_config_rejects_lock_and_runtime_dependency_drift(self) -> None:
        class AuditTransport:
            audit_config: dict[str, object] = {}

        for key, invalid in (
            ("lock_sha256", "0" * 64),
            ("lock_sha256", True),
            ("runtime_dependencies", {"openai": "2.32.0"}),
            ("runtime_dependencies", {**REQUIRED_RUNTIME_DEPENDENCIES, "jiter": ""}),
            ("runtime_dependencies", {**REQUIRED_RUNTIME_DEPENDENCIES, "httpx": True}),
        ):
            with self.subTest(key=key, invalid=invalid):
                transport = AuditTransport()
                transport.audit_config = {**valid_audit_config(), key: invalid}
                with self.assertRaises(QualificationError):
                    _audit_config(transport)

    def test_barrier_artifact_is_bounded_and_protocol_does_not_gate(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            freeze, artifact = Path(temporary) / "freeze.json", Path(temporary) / "qualification.json"
            build_freeze(PACKAGE, freeze, "qualification-snapshot", "2026-07-27T00:00:00Z")
            call = self.items[0]["qualification_predecessor"]["function_call"]
            result = run_qualification(self.items, artifact, BarrierTransport(call), freeze)
            self.assertTrue(result["ok"])
            self.assertEqual(result["adapter_in_flight_highwater"], CONCURRENCY)
            self.assertEqual(result["ready_barrier"], CONCURRENCY)
            self.assertEqual(result["audit_config"]["max_connections"], CONCURRENCY)
            self.assertEqual(len(result["records"]), len(CATEGORIES) * PER_CATEGORY)
            self.assertTrue(all(set(record) == {"category", "calibration_id", "logical_request_id", "request_sha256", "audit_complete", "timestamps", "latency_ms", "envelope", "task_protocol_valid", "error", "classification"} for record in result["records"]))
            self.assertTrue(any(record["task_protocol_valid"] is False for record in result["records"]))

    def test_nonunique_calibration_is_rejected_before_network(self) -> None:
        bad = [dict(item) for item in self.items]
        bad[1]["id"] = bad[0]["id"]
        with self.assertRaises(QualificationError):
            _requests(bad, "s")

    def test_terminal_classifications_are_orthogonal(self) -> None:
        self.assertEqual(
            _response_classification(
                {"model": "gpt-5.6-terra", "status": "completed", "object": "response"}
            ),
            "success",
        )
        self.assertEqual(
            _response_classification(
                {"model": "other", "status": "completed", "object": "response"}
            ),
            "model",
        )
        self.assertEqual(
            _response_classification(
                {"model": "gpt-5.6-terra", "status": "incomplete", "object": "response"}
            ),
            "completion",
        )
        http_error = type("HttpError", (Exception,), {"status_code": 503})()
        self.assertEqual(_exception_classification(http_error)[0], "http")
        self.assertEqual(_exception_classification(TimeoutError())[0], "unknown")
        self.assertEqual(_exception_classification(ConnectionError())[0], "transport")
        with self.assertRaises(QualificationError):
            _predecessor({})
        with self.assertRaises(QualificationError):
            _predecessor({"qualification_predecessor": {"function_call": None}})
