from __future__ import annotations

import os
import hashlib
import json
import re
import subprocess
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

PACKAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE))
from toolchoice_analysis import _checkpoint, run_analysis
from toolchoice_freeze import build_freeze, canonical_json_bytes
from toolchoice_qualification import CATEGORIES, _requests
from toolchoice_runner import (
    KEYCHAIN_ACCOUNT,
    KEYCHAIN_SERVICE,
    LIVE_LOCK_SHA256,
    LIVE_HTTPX_SDK,
    LIVE_OPENAI_SDK,
    LIVE_RUNTIME_DEPENDENCIES,
    MAX_UNKNOWN_CONSECUTIVE,
    MAX_UNKNOWN_TOTAL,
    GlobalHardStop,
    RunnerError,
    UnknownOutcome,
    ResponsesTransport,
    _Checkpoints,
    _HttpTracker,
    _execute_turn,
    _expected_transport_audit,
    _fingerprint,
    _is_retryable,
    _records_from_checkpoints,
    _request_with_retries,
    _restore_transport_sequence,
    _restore_fingerprints,
    _run_pair,
    _safe,
    _validate_prior_results,
    _validate_runtime_manifest,
    _write_item_artifacts,
    run_full,
    stable_idempotency_key,
)


class HttpError(Exception):
    def __init__(self, status_code: int) -> None:
        self.status_code = status_code


class RetryTransport:
    endpoint_snapshot = "s"
    def __init__(self, failures) -> None:
        self.failures = list(failures)
        self.calls = 0
    def request(self, request, key):
        self.calls += 1
        if self.failures:
            raise self.failures.pop(0)
        return {"model": "gpt-5.6-terra"}


class FullFakeTransport:
    endpoint_snapshot = "fake-full-snapshot"

    def __init__(self) -> None:
        self.calls = 0
        self.lock = __import__("threading").Lock()
        self.audit_config = _expected_transport_audit()

    def request(self, request, key):
        with self.lock:
            self.calls += 1
        if "tools" in request:
            graph = {
                "variables": ["A", "B"],
                "skeleton": ["A-B"],
                "non_adjacent": [],
                "v_structures": [],
                "directed": [],
                "undirected": ["A-B"],
            }
            return {
                "object": "response",
                "id": key,
                "model": "gpt-5.6-terra",
                "status": "completed",
                "usage": {"input_tokens": 1, "output_tokens": 1},
                "output": [
                    {
                        "type": "function_call",
                        "name": "CausalAnalysis",
                        "status": "completed",
                        "call_id": key,
                        "arguments": json.dumps(graph),
                    }
                ],
            }
        return {
            "object": "response",
            "id": key,
            "model": "gpt-5.6-terra",
            "status": "completed",
            "usage": {"input_tokens": 1, "output_tokens": 1},
            "output_text": "Answer: No",
        }


def write_qualification(path: Path, freeze: Path, snapshot: str) -> str:
    calibration = json.loads((PACKAGE / "manifests/qualification_64.json").read_text())
    records = []
    for category, calibration_id, request, logical_id in _requests(calibration, snapshot):
        records.append({
            "category": category,
            "calibration_id": calibration_id,
            "logical_request_id": logical_id,
            "request_sha256": hashlib.sha256(canonical_json_bytes(request)).hexdigest(),
            "audit_complete": True,
            "timestamps": {"started_at": 1.0, "ended_at": 2.0},
            "latency_ms": 1000.0,
            "envelope": {"model": "gpt-5.6-terra", "status": "completed", "object": "response", "response_id": logical_id, "usage": {"input_tokens": 1}},
            "task_protocol_valid": False,
            "error": None,
            "classification": "success",
        })
    artifact = {
        "artifact_version": 3, "ok": True, "endpoint_snapshot": snapshot,
        "model": "gpt-5.6-terra", "concurrency": 64, "ready_barrier": 64,
        "adapter_in_flight_highwater": 64,
        "audit_config": _expected_transport_audit(),
        "counts": {category: 64 for category in CATEGORIES},
        "failures": {"transport": 0, "http": 0, "model": 0, "completion": 0, "unknown": 0},
        "records": records,
        "freeze_sha256": hashlib.sha256(freeze.read_bytes()).hexdigest(),
    }
    path.write_bytes(canonical_json_bytes(artifact))
    return hashlib.sha256(path.read_bytes()).hexdigest()


class RunnerTests(unittest.TestCase):
    def test_key_is_stable_and_redacts_credential_reasoning_and_encrypted_content(self) -> None:
        request = {"model": "gpt-5.6-terra", "headers": {"Authorization": "secret"}, "reasoning": {"encrypted_content": "hidden"}, "usage": {"input_tokens": 3}}
        first = stable_idempotency_key("s", "i", "Auto", 1, request)
        second = stable_idempotency_key("s", "i", "Auto", 1, {**request, "headers": {"Authorization": "other"}})
        self.assertEqual(first, second)
        changed_reasoning = stable_idempotency_key(
            "s", "i", "Auto", 1, {**request, "reasoning": {"effort": "low"}}
        )
        self.assertNotEqual(first, changed_reasoning)
        safe = _safe(request)
        self.assertEqual(safe["usage"]["input_tokens"], 3)
        self.assertEqual(safe["reasoning"], "[REDACTED]")
        self.assertNotIn("secret", repr(safe))

    def test_retry_only_qualifying_429_and_never_replays_5xx(self) -> None:
        attempts = []
        response = _request_with_retries(
            RetryTransport([HttpError(429)]),
            _HttpTracker(retry_budget=1),
            {"x": 1},
            "same-key",
            attempts,
        )
        self.assertEqual(response["model"], "gpt-5.6-terra")
        self.assertEqual(len(attempts), 2)
        self.assertTrue(_is_retryable(HttpError(429)))
        self.assertFalse(_is_retryable(HttpError(500)))
        self.assertFalse(_is_retryable(HttpError(400)))
        transport = RetryTransport([HttpError(503)])
        with self.assertRaises(UnknownOutcome):
            _request_with_retries(
                transport,
                _HttpTracker(retry_budget=1),
                {"x": 1},
                "same-key",
                [],
            )
        self.assertEqual(transport.calls, 1)

    def test_retry_budget_is_reserved_before_second_submission(self) -> None:
        transport = RetryTransport([HttpError(429)])
        with self.assertRaises(GlobalHardStop):
            _request_with_retries(
                transport,
                _HttpTracker(retry_budget=0),
                {"x": 1},
                "same-key",
                [],
            )
        self.assertEqual(transport.calls, 1)

    def test_started_checkpoint_hard_stops_resume_and_duplicate_is_rejected(self) -> None:
        identity = {"snapshot": "s"}
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            checkpoints = _Checkpoints(directory, identity)
            checkpoints.start("item:Auto:T1", "item", "Auto", 1, "key")
            with self.assertRaises(RunnerError):
                _Checkpoints(directory, identity)
            checkpoints.finish("item:Auto:T1", {"attempts": []})
            restored = _Checkpoints(directory, identity)
            self.assertIsNotNone(restored.terminal("item:Auto:T1"))
            with self.assertRaises(RunnerError):
                restored.start("item:Auto:T1", "item", "Auto", 1, "key")

    def test_successful_terminal_resume_does_not_resubmit(self) -> None:
        transport = RetryTransport([])
        with tempfile.TemporaryDirectory() as temporary:
            checkpoints = _Checkpoints(Path(temporary), {"snapshot": "s"})
            first = _execute_turn(
                transport,
                _HttpTracker(),
                checkpoints,
                {"example_id": "item"},
                "Auto",
                1,
                "s",
                {"model": "gpt-5.6-terra"},
                lambda response: True,
            )
            second = _execute_turn(
                transport,
                _HttpTracker(),
                checkpoints,
                {"example_id": "item"},
                "Auto",
                1,
                "s",
                {"model": "gpt-5.6-terra"},
                lambda response: True,
            )
            self.assertEqual(first, second)
            self.assertEqual(len(first["result"]["attempts"]), 1)
            self.assertEqual(transport.calls, 1)

    def test_unknown_terminal_is_detectable_and_never_replayable(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            checkpoints = _Checkpoints(Path(temporary), {"snapshot": "s"})
            checkpoints.start("item:Forced:T2", "item", "Forced", 2, "key")
            terminal = {"ordinal": 1, "outcome": "unknown"}
            checkpoints.finish(
                "item:Forced:T2",
                {
                    "unknown": True,
                    "attempts": [{"attempt": 1, "transport_terminal": terminal}],
                    "transport_terminal": terminal,
                },
            )
            restored = _Checkpoints(Path(temporary), {"snapshot": "s"})
            tracker = _HttpTracker()
            _restore_transport_sequence(restored, tracker)
            self.assertFalse(restored.has_blocking_terminal())
            self.assertIsNotNone(restored.terminal("item:Forced:T2"))
            self.assertEqual((tracker.unknown_total, tracker.unknown_consecutive), (1, 1))

    def test_resume_rejects_real_attempt_without_transport_terminal(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            checkpoints = _Checkpoints(Path(temporary), {"snapshot": "s"})
            checkpoints.start("item:Forced:T2", "item", "Forced", 2, "key")
            checkpoints.finish(
                "item:Forced:T2",
                {"unknown": True, "attempts": [{"attempt": 1}]},
            )
            with self.assertRaisesRegex(RunnerError, "transport terminal"):
                _restore_transport_sequence(checkpoints, _HttpTracker())

    def test_connection_error_is_nonblocking_unknown_and_resume_does_not_resubmit(self) -> None:
        transport = RetryTransport([ConnectionError("offline")])
        with tempfile.TemporaryDirectory() as temporary:
            checkpoints = _Checkpoints(Path(temporary), {"snapshot": "s"})
            tracker = _HttpTracker()
            first = _execute_turn(
                transport, tracker, checkpoints, {"example_id": "item"}, "Auto", 1,
                "s", {"model": "gpt-5.6-terra"}, lambda response: True,
            )
            second = _execute_turn(
                transport, tracker, checkpoints, {"example_id": "item"}, "Auto", 1,
                "s", {"model": "gpt-5.6-terra"}, lambda response: True,
            )
        result = first["result"]
        self.assertEqual(first, second)
        self.assertTrue(result["unknown"])
        self.assertFalse(tracker.reason())
        self.assertEqual(transport.calls, 1)
        self.assertEqual(result["transport_terminal"], {"ordinal": 1, "outcome": "unknown"})
        self.assertEqual(result["attempts"][-1]["transport_terminal"], result["transport_terminal"])

    def test_post_response_global_stop_is_transport_success(self) -> None:
        transport = RetryTransport([])
        with tempfile.TemporaryDirectory() as temporary:
            checkpoints = _Checkpoints(Path(temporary), {"snapshot": "s"})
            with self.assertRaises(GlobalHardStop):
                _execute_turn(
                    transport, _HttpTracker(), checkpoints,
                    {"example_id": "item"}, "Auto", 1, "s",
                    {"model": "gpt-5.6-terra"},
                    lambda _response: (_ for _ in ()).throw(
                        GlobalHardStop("stage=envelope: drift")
                    ),
                )
            result = checkpoints.terminal("item:Auto:T1")["result"]
        self.assertEqual(result["transport_terminal"]["outcome"], "success")
        self.assertTrue(result["global_hard_stop"])

    def test_unknown_threshold_stops_after_persisting_and_blocks_future_transport(self) -> None:
        transport = RetryTransport([ConnectionError("offline")] * MAX_UNKNOWN_CONSECUTIVE)
        with tempfile.TemporaryDirectory() as temporary:
            checkpoints = _Checkpoints(Path(temporary), {"snapshot": "s"})
            tracker = _HttpTracker()
            for index in range(MAX_UNKNOWN_CONSECUTIVE - 1):
                result = _execute_turn(
                    transport, tracker, checkpoints, {"example_id": f"item-{index}"}, "Auto", 1,
                    "s", {"model": "gpt-5.6-terra"}, lambda response: True,
                )
                self.assertTrue(result["result"]["unknown"])
            with self.assertRaises(GlobalHardStop):
                _execute_turn(
                    transport, tracker, checkpoints, {"example_id": "last"}, "Auto", 1,
                    "s", {"model": "gpt-5.6-terra"}, lambda response: True,
                )
            last = checkpoints.terminal("last:Auto:T1")
            self.assertTrue(last["result"]["global_hard_stop"])
            self.assertEqual(last["result"]["transport_terminal"]["ordinal"], MAX_UNKNOWN_CONSECUTIVE)
            calls = transport.calls
            with self.assertRaises(GlobalHardStop):
                _execute_turn(
                    transport, tracker, checkpoints, {"example_id": "blocked"}, "Auto", 1,
                    "s", {"model": "gpt-5.6-terra"}, lambda response: True,
                )
        self.assertEqual(transport.calls, calls)

    def test_total_unknown_threshold_survives_success_resets(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            checkpoints = _Checkpoints(Path(temporary), {"snapshot": "s"})
            tracker = _HttpTracker()
            for index in range(MAX_UNKNOWN_TOTAL - 1):
                _execute_turn(RetryTransport([ConnectionError("offline")]), tracker, checkpoints, {"example_id": f"unknown-{index}"}, "Auto", 1, "s", {"model": "gpt-5.6-terra"}, lambda response: True)
                _execute_turn(RetryTransport([]), tracker, checkpoints, {"example_id": f"success-{index}"}, "Auto", 1, "s", {"model": "gpt-5.6-terra"}, lambda response: True)
            with self.assertRaises(GlobalHardStop):
                _execute_turn(RetryTransport([ConnectionError("offline")]), tracker, checkpoints, {"example_id": "total-last"}, "Auto", 1, "s", {"model": "gpt-5.6-terra"}, lambda response: True)
            result = checkpoints.terminal("total-last:Auto:T1")["result"]
        self.assertEqual(result["transport_terminal"]["outcome"], "unknown")
        self.assertTrue(result["global_hard_stop"])

    def test_unknown_t1_suppresses_only_its_t2(self) -> None:
        unknown = {"unknown": True, "attempts": [{"started_at": 1.0}]}
        valid = {"attempts": [{"started_at": 1.0}]}
        with patch("toolchoice_runner._turn1", side_effect=lambda *_args: (unknown, None, None) if _args[4] == "Auto" else (valid, {"name": "call"}, "")), patch("toolchoice_runner._turn2", return_value={}) as turn2:
            record = _run_pair(RetryTransport([]), _HttpTracker(), object(), {"example_id": "item", "interleaving_order": "SB"}, "s")
        turn2.assert_called_once()
        self.assertEqual(turn2.call_args.args[4], "Forced")
        self.assertIsNone(record["arms"]["Auto"]["turn2"])

    def test_ordinal_resume_uses_ordinal_not_terminal_time_and_rejects_gaps(self) -> None:
        identity = {"snapshot": "s"}
        with tempfile.TemporaryDirectory() as temporary:
            checkpoints = _Checkpoints(Path(temporary), identity)
            for ordinal, logical, outcome in ((2, "two:Auto:T1", "success"), (1, "one:Auto:T1", "unknown")):
                item = logical.split(":")[0]
                checkpoints.start(logical, item, "Auto", 1, logical)
                terminal = {"ordinal": ordinal, "outcome": outcome}
                checkpoints.finish(logical, {"attempts": [{"transport_terminal": terminal}], "transport_terminal": terminal})
            restored = _HttpTracker()
            _restore_transport_sequence(checkpoints, restored)
            self.assertEqual(restored.next_ordinal, 2)
            self.assertEqual(restored.unknown_total, 1)
            payload = json.loads(next(Path(temporary).glob("*.json")).read_text())
            payload["result"]["transport_terminal"]["ordinal"] = 3
            Path(next(Path(temporary).glob("*.json"))).write_text(json.dumps(payload))
            with self.assertRaisesRegex(RunnerError, "ordinal"):
                _restore_transport_sequence(_Checkpoints(Path(temporary), identity), _HttpTracker())

    def test_resume_rejects_reached_unknown_threshold_without_stop_flag(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            checkpoints = _Checkpoints(Path(temporary), {"snapshot": "s"})
            for ordinal in range(1, MAX_UNKNOWN_CONSECUTIVE + 1):
                logical = f"item-{ordinal}:Auto:T1"
                terminal = {"ordinal": ordinal, "outcome": "unknown"}
                checkpoints.start(logical, f"item-{ordinal}", "Auto", 1, logical)
                checkpoints.finish(
                    logical,
                    {
                        "unknown": True,
                        "attempts": [{"transport_terminal": terminal}],
                        "transport_terminal": terminal,
                    },
                )
            with self.assertRaisesRegex(RunnerError, "unknown 阈值"):
                _restore_transport_sequence(checkpoints, _HttpTracker())

    def test_global_hard_stop_terminal_blocks_resume(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            checkpoints = _Checkpoints(Path(temporary), {"snapshot": "s"})
            checkpoints.start("item:Auto:T1", "item", "Auto", 1, "key")
            checkpoints.finish(
                "item:Auto:T1",
                {"global_hard_stop": True, "attempts": [{"attempt": 1}]},
            )
            restored = _Checkpoints(Path(temporary), {"snapshot": "s"})
            self.assertTrue(restored.has_blocking_terminal())

    def test_derived_item_artifact_matches_analysis_schema(self) -> None:
        identity = {"snapshot": "s"}
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            checkpoints = _Checkpoints(root / "requests", identity)
            for index, arm in enumerate(("Auto", "Forced")):
                first = f"item:{arm}:T1"
                checkpoints.start(first, "item", arm, 1, first)
                checkpoints.finish(
                    first,
                    {
                        "logical_request_id": first,
                        "request_hash": first,
                        "attempts": [{"started_at": 1.0 + index}],
                        "response": {"status": "completed", "model": "gpt-5.6-terra"},
                        "protocol_error": None,
                        "validation": {"call": {"name": "CausalAnalysis"}, "fingerprint": ""},
                    },
                )
                second = f"item:{arm}:T2"
                checkpoints.start(second, "item", arm, 2, second)
                checkpoints.finish(
                    second,
                    {
                        "logical_request_id": second,
                        "request_hash": second,
                        "attempts": [{"started_at": 3.0 + index}],
                        "response": {"status": "completed", "model": "gpt-5.6-terra"},
                        "protocol_error": None,
                        "validation": True,
                    },
                )
            records = _records_from_checkpoints(
                ({"example_id": "item", "interleaving_order": "SB"},), checkpoints
            )
            self.assertEqual(records[0]["arms"]["Auto"]["pair_start_delta_seconds"], 1.0)
            _write_item_artifacts(root / "items", identity, records)
            stored = __import__("json").loads((root / "items/item.json").read_text())
            self.assertEqual(
                set(stored),
                {"identity", "status", "item_id", "submission_order", "arms"},
            )
            self.assertEqual(_checkpoint(root / "items/item.json", "item")["item_id"], "item")

    def test_keychain_fallback_never_surfaces_password(self) -> None:
        completed = subprocess.CompletedProcess(["security"], 0, "keychain-secret\n", "")
        with patch.dict(os.environ, {"TOOLCHOICE_ENDPOINT_SNAPSHOT": "s"}, clear=True), patch("toolchoice_runner.subprocess.run", return_value=completed) as run, patch.object(ResponsesTransport, "__init__", return_value=None) as init:
            ResponsesTransport.from_environment()
            run.assert_called_once_with(["security", "find-generic-password", "-s", KEYCHAIN_SERVICE, "-a", KEYCHAIN_ACCOUNT, "-w"], check=False, capture_output=True, text=True)
            self.assertEqual(init.call_args.args[1], "keychain-secret")

    def test_credentials_fail_closed_and_environment_path_is_explicit(self) -> None:
        with patch.dict(
            os.environ,
            {"LLM_PROXY_API_KEY": "environment-secret", "TOOLCHOICE_ENDPOINT_SNAPSHOT": "s"},
            clear=True,
        ), patch.object(ResponsesTransport, "__init__", return_value=None) as init:
            ResponsesTransport.from_environment()
            self.assertEqual(init.call_args.args[1:], ("environment-secret", "s"))
        with patch.dict(os.environ, {}, clear=True), patch(
            "toolchoice_runner.subprocess.run", side_effect=OSError("no keychain")
        ):
            with self.assertRaisesRegex(RunnerError, "Keychain"):
                ResponsesTransport.from_environment()
        with patch.dict(os.environ, {"LLM_PROXY_API_KEY": "key"}, clear=True):
            with self.assertRaisesRegex(RunnerError, "snapshot"):
                ResponsesTransport.from_environment()

    def test_transport_materializes_output_text_and_rejects_nonmapping(self) -> None:
        class Response:
            output_text = "Answer: No"

            def model_dump(self):
                return {"status": "completed"}

        transport = object.__new__(ResponsesTransport)
        transport.client = types.SimpleNamespace(
            responses=types.SimpleNamespace(create=lambda **_kwargs: Response())
        )
        value = transport.request({"model": "m"}, "key")
        self.assertEqual(value["output_text"], "Answer: No")
        transport.client.responses.create = lambda **_kwargs: types.SimpleNamespace(
            model_dump=lambda: [],
            output_text=None,
        )
        with self.assertRaisesRegex(RunnerError, "非对象"):
            transport.request({"model": "m"}, "key")

    def test_tracker_stop_fingerprint_and_cap_fail_closed(self) -> None:
        tracker = _HttpTracker(retry_budget=1)
        tracker.observe_fingerprint("fingerprint")
        tracker.observe_fingerprint("fingerprint")
        with self.assertRaises(GlobalHardStop):
            tracker.observe_fingerprint("changed")
        unavailable = _HttpTracker()
        unavailable.observe_fingerprint("")
        with self.assertRaises(GlobalHardStop):
            unavailable.observe_fingerprint("now-present")
        stopped = _HttpTracker()
        stopped.hard_stop("stop")
        stopped.hard_stop("ignored")
        self.assertEqual(stopped.reason(), "stop")
        with self.assertRaises(GlobalHardStop):
            stopped.raise_if_stopped()
        with self.assertRaises(GlobalHardStop):
            stopped.request(RetryTransport([]), {}, "key")
        capped = _HttpTracker()
        capped.active = 64
        with self.assertRaisesRegex(GlobalHardStop, "超过 64"):
            capped.request(RetryTransport([]), {}, "key")

    def test_prior_results_rejects_minimal_or_noncanonical_terminal_files(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.assertIsNone(_validate_prior_results(root))
            path = root / "results.json"
            path.write_bytes(canonical_json_bytes({"ok": False, "reason": "smoke_complete_not_full_result"}))
            with self.assertRaisesRegex(RunnerError, "smoke results schema drift"):
                _validate_prior_results(root)
            path.write_bytes(canonical_json_bytes({"ok": True}))
            with self.assertRaisesRegex(RunnerError, "success results schema drift"):
                _validate_prior_results(root)
            path.write_bytes(canonical_json_bytes({"ok": False, "reason": "failed"}))
            with self.assertRaisesRegex(RunnerError, "禁止自动继续"):
                _validate_prior_results(root)
            path.write_text('{"ok":true}')
            with self.assertRaisesRegex(RunnerError, "canonical"):
                _validate_prior_results(root)

    def test_base_url_rejects_nonexact_host_path_port_and_credentials(self) -> None:
        for url in (
            "http://llm-proxy.ftai.chat/v1",
            "https://u:p@llm-proxy.ftai.chat/v1",
            "https://different-host.example/v1",
            "https://llm-proxy.ftai.chat/v2",
            "https://llm-proxy.ftai.chat:443/v1",
            "https://llm-proxy.ftai.chat/v1?x=1",
            "https://llm-proxy.ftai.chat/v1#x",
        ):
            with self.assertRaises(RunnerError):
                ResponsesTransport(url, "k", "s")

    def test_live_dependency_lock_is_complete_and_digest_pinned(self) -> None:
        requirements = (PACKAGE / "requirements-live.txt").read_text()
        lock = PACKAGE / "requirements-live-lock.txt"
        self.assertIn(f"openai=={LIVE_OPENAI_SDK}", requirements)
        self.assertIn(f"httpx=={LIVE_HTTPX_SDK}", requirements)
        self.assertEqual(requirements.count("--hash=sha256:"), 2)
        self.assertEqual(hashlib.sha256(lock.read_bytes()).hexdigest(), LIVE_LOCK_SHA256)
        locked = lock.read_text()
        locked_versions = dict(re.findall(r"^([a-z0-9-]+)==([^ \\\\\n]+)", locked, re.MULTILINE))
        self.assertEqual(dict(LIVE_RUNTIME_DEPENDENCIES), locked_versions)
        for package, version in LIVE_RUNTIME_DEPENDENCIES.items():
            self.assertIn(f"{package}=={version}", locked)
        self.assertGreater(locked.count("--hash=sha256:"), 16)

    def test_transport_injects_exact_httpx_limits_and_audit_config(self) -> None:
        captured = {}

        class FakeLimits:
            def __init__(self, **kwargs):
                captured["limits"] = kwargs

        class FakeClient:
            def __init__(self, **kwargs):
                captured["http_client_kwargs"] = kwargs
                captured["http_client"] = self

        class FakeOpenAI:
            def __init__(self, **kwargs):
                captured["openai"] = kwargs

        fake_httpx = types.SimpleNamespace(Client=FakeClient, Limits=FakeLimits)
        fake_openai = types.SimpleNamespace(OpenAI=FakeOpenAI)
        versions = dict(LIVE_RUNTIME_DEPENDENCIES)
        with patch.dict(sys.modules, {"httpx": fake_httpx, "openai": fake_openai}), patch(
            "importlib.metadata.version", side_effect=lambda package: versions[package]
        ):
            transport = ResponsesTransport(
                "https://llm-proxy.ftai.chat/v1", "key", "snapshot"
            )
        self.assertEqual(
            captured["limits"],
            {"max_connections": 64, "max_keepalive_connections": 64},
        )
        self.assertIs(captured["openai"]["http_client"], captured["http_client"])
        self.assertEqual(transport.audit_config["max_connections"], 64)
        self.assertEqual(transport.audit_config["max_keepalive_connections"], 64)
        self.assertEqual(transport.audit_config["sdk_version"], LIVE_OPENAI_SDK)
        self.assertEqual(transport.audit_config["httpx_version"], LIVE_HTTPX_SDK)
        self.assertEqual(transport.audit_config["lock_sha256"], LIVE_LOCK_SHA256)
        self.assertEqual(
            transport.audit_config["runtime_dependencies"],
            dict(LIVE_RUNTIME_DEPENDENCIES),
        )

    def test_start_gap_hard_stops_shared_tracker_before_turn2(self) -> None:
        tracker = _HttpTracker()
        transport = RetryTransport([])
        checkpoints = object()

        def turn1(_transport, _tracker, _checkpoints, _item, arm, _snapshot):
            started = 1.0 if arm == "Auto" else 7.0
            return ({"attempts": [{"started_at": started}]}, {"name": "call"}, "")

        with patch("toolchoice_runner._turn1", side_effect=turn1), self.assertRaisesRegex(
            GlobalHardStop, "开始间隔"
        ):
            _run_pair(
                transport,
                tracker,
                checkpoints,
                {"example_id": "item", "interleaving_order": "SB"},
                "snapshot",
            )
        calls = transport.calls
        self.assertIn("开始间隔", tracker.reason())
        with self.assertRaises(GlobalHardStop):
            tracker.request(transport, {}, "blocked")
        self.assertEqual(transport.calls, calls)

    def test_semantic_failure_fingerprint_is_restored_and_drift_stops(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            checkpoints = _Checkpoints(Path(temporary), {"snapshot": "s"})
            checkpoints.start("item:Auto:T1", "item", "Auto", 1, "key")
            checkpoints.finish(
                "item:Auto:T1",
                {
                    "attempts": [{"started_at": 1.0}],
                    "response": {
                        "model": "gpt-5.6-terra",
                        "system_fingerprint": "old",
                    },
                    "protocol_error": "stage=turn1: semantic invalid",
                },
            )
            tracker = _HttpTracker()
            _restore_fingerprints(checkpoints, tracker)
            with self.assertRaisesRegex(GlobalHardStop, "fingerprint 变化"):
                tracker.observe_fingerprint("new")
        with self.assertRaisesRegex(GlobalHardStop, "fingerprint 非法"):
            _fingerprint({"system_fingerprint": 3})

    def test_runtime_manifest_must_be_exact_frozen_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            copied = Path(temporary) / "manifest.jsonl"
            copied.write_bytes(
                (PACKAGE / "manifests/corr2cause_full.jsonl").read_bytes()
            )
            with self.assertRaises(RunnerError):
                _validate_runtime_manifest(copied, PACKAGE)
        _validate_runtime_manifest(
            PACKAGE / "manifests/corr2cause_full.jsonl",
            PACKAGE,
        )

    def test_full_fake_campaign_and_resume_are_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            freeze, qualification = root / "freeze.json", root / "qualification.json"
            output = root / "campaign"
            build_freeze(PACKAGE, freeze, "fake-full-snapshot", "2026-07-27T00:00:00Z")
            qualification_sha = write_qualification(
                qualification, freeze, "fake-full-snapshot"
            )
            transport = FullFakeTransport()
            result = run_full(
                PACKAGE / "manifests/corr2cause_full.jsonl",
                output,
                transport,
                freeze,
                qualification,
            )
            self.assertTrue(result["ok"])
            self.assertEqual(len(result["records"]), 1162)
            self.assertEqual(len(tuple((output / "items").glob("*.json"))), 1162)
            self.assertEqual(
                json.loads((output / "run_identity.json").read_text())[
                    "qualification_sha256"
                ],
                qualification_sha,
            )
            report = run_analysis(
                PACKAGE / "manifests/corr2cause_full.jsonl",
                output / "items",
                root / "statistics",
                freeze=freeze,
                run_identity=output / "run_identity.json",
                results=output / "results.json",
                bootstrap_samples=20,
            )
            self.assertEqual(report["primary"]["n"], 1162)
            self.assertEqual(
                report["analysis"]["request_hash_binding"]["status"],
                "fully_recomputed",
            )
            calls = transport.calls
            resumed = run_full(
                PACKAGE / "manifests/corr2cause_full.jsonl",
                output,
                transport,
                freeze,
                qualification,
            )
            self.assertTrue(resumed["ok"])
            self.assertEqual(transport.calls, calls)

    def test_full_runner_cannot_bypass_live_gate(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            freeze = root / "freeze.json"
            build_freeze(PACKAGE, freeze, "fake-full-snapshot", "2026-07-27T00:00:00Z")
            with self.assertRaises(RunnerError):
                run_full(
                    PACKAGE / "manifests/corr2cause_full.jsonl",
                    root / "campaign",
                    FullFakeTransport(),
                    freeze,
                    root / "missing-qualification.json",
                )

    def test_full_runner_rejects_transport_drift_before_output_or_http(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            freeze, qualification = root / "freeze.json", root / "qualification.json"
            output = root / "campaign"
            build_freeze(PACKAGE, freeze, "fake-full-snapshot", "2026-07-27T00:00:00Z")
            write_qualification(qualification, freeze, "fake-full-snapshot")
            transport = FullFakeTransport()
            transport.audit_config = {
                **transport.audit_config,
                "base_url_host": "different-host.example",
            }
            with self.assertRaisesRegex(RunnerError, "transport.*漂移"):
                run_full(
                    PACKAGE / "manifests/corr2cause_full.jsonl",
                    output,
                    transport,
                    freeze,
                    qualification,
                )
            self.assertEqual(transport.calls, 0)
            self.assertFalse(output.exists())

    def test_full_runner_acquires_process_lock_before_live_work(self) -> None:
        transport = FullFakeTransport()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with patch(
                "toolchoice_runner.exclusive_run_lock",
                side_effect=RuntimeError("locked"),
            ), self.assertRaisesRegex(RuntimeError, "locked"):
                run_full(
                    PACKAGE / "manifests/corr2cause_full.jsonl",
                    root / "campaign",
                    transport,
                    root / "freeze.json",
                    root / "qualification.json",
                )
            self.assertEqual(transport.calls, 0)
