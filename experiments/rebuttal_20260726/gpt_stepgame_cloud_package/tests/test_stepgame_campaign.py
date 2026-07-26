from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import shutil
import unittest
import urllib.error
from unittest.mock import MagicMock, patch

PACKAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE))

from stepgame_campaign import (
    CampaignError,
    CampaignHardStop,
    CampaignTransientError,
    ResponsesTransport,
    _MeasuredTransport,
    _as_item,
    _gate_item,
    _query,
    _read_json,
    _response_text,
    _run_campaign_unchecked as run_campaign,
    _story_text,
    _tool_calls,
    _validate_envelope,
    _validate_records,
    load_and_gate_manifest,
    main,
    run_campaign as public_run_campaign,
)
from stepgame_freeze import build_freeze
from stepgame_source import reconstruct_manifest_item
from stepgame_statistics import summarize_results


def freeze(root: Path, snapshot: str) -> Path:
    output = root / "freeze.json"
    build_freeze(PACKAGE, output, snapshot, "2026-07-26T00:00:00Z")
    return output


def item() -> dict[str, object]:
    raw = b"1 Ada is to the left of Bea.\n2 What is the relation of the agent Ada to the agent Bea?\tleft\t1\n"
    return {
        "id": f"stepgame:test:k4:left:{hashlib.sha256(raw).hexdigest()}", "split": "test", "hop": 4,
        "label": "left", "source_file": "qa4_test.txt",
        "source_file_sha256": hashlib.sha256(raw).hexdigest(),
        "raw_example_sha256": hashlib.sha256(raw).hexdigest(), "raw_example": raw.decode(),
        "story": [{"source": "Ada", "target": "Bea", "direction": "left", "evidence_sentence_id": 1}],
        "story_text": [{"sentence_id": 1, "text": "Ada is to the left of Bea."}],
        "question": {"source": "Ada", "target": "Bea", "text": "What is the relation of the agent Ada to the agent Bea?"},
        "answer": "left",
    }


def campaign_inputs(root: Path, count: int = 1) -> tuple[Path, Path]:
    source = root / "source"
    source.mkdir()
    shutil.copyfile(PACKAGE / "data" / "source" / "correct.py", source / "correct.py")
    raws = tuple(
        f"1 Ada{index} is to the left of Bea{index}.\n2 What is the relation of the agent Ada{index} to the agent Bea{index}?\tleft\t1\n".encode()
        for index in range(count)
    )
    source_bytes = b"".join(raws)
    source.joinpath("qa4_test.txt").write_bytes(source_bytes)
    source_digest = hashlib.sha256(source_bytes).hexdigest()
    manifest = root / "manifest.json"
    manifest.write_text(json.dumps([
        reconstruct_manifest_item(raw, "test", 4, "qa4_test.txt", source_digest, source / "correct.py")
        for raw in raws
    ]), encoding="utf-8")
    return manifest, source


def _qualification_round(candidate: int) -> dict[str, object]:
    coverage = {
        f"{model}:{stage}": 1
        for model in ("gpt-5.6-terra", "gpt-5.6-luna")
        for stage in ("Direct", "ProseT1", "ProseT2", "StructuredT1", "StructuredT2", "Gold")
    }
    return {
        "candidate": candidate,
        "logical_requests": candidate,
        "attempts": candidate,
        "transient_attempts": 0,
        "transient_rate": 0.0,
        "task_protocol_failures": 0,
        "task_protocol_failure_rate": 0.0,
        "p99_ms": 1.0,
        "highwater": candidate,
        "stage_model_coverage": coverage,
        "final_failures": [],
        "ok": True,
    }


def _write_fake_qualification_audits(artifact: Path, snapshot: str, candidate: int) -> None:
    audit_dir = artifact.parent / "qualification_requests" / f"c{candidate}"
    for index in range(candidate):
        model = ("gpt-5.6-terra", "gpt-5.6-luna")[(index // 6) % 2]
        audit = {
            "candidate": candidate,
            "logical_index": index,
            "item_id": f"qualification-item-{index}",
            "model": model,
            "stage": ("Direct", "ProseT1", "ProseT2", "StructuredT1", "StructuredT2", "Gold")[index % 6],
            "endpoint_snapshot": snapshot,
            "request": {"model": model},
            "idempotency_key": f"qualification-{candidate}-{index}",
            "attempts": [{
                "latency_ms": 1.0,
                "status": "complete",
                "error": None,
                "idempotency_key": f"qualification-{candidate}-{index}",
                "task_protocol_valid": True,
                "task_protocol_error": None,
                "raw_response": {"object": "response", "status": "completed", "model": model},
            }],
        }
        path = audit_dir / f"{index:04d}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(audit, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def qualification_artifact(root: Path, snapshot: str, candidate: int = 256) -> Path:
    frozen = freeze(root, snapshot)
    artifact = root / "qualification" / "qualification.json"
    round_value = _qualification_round(candidate)
    _write_fake_qualification_audits(artifact, snapshot, candidate)
    artifact.parent.mkdir(parents=True, exist_ok=True)
    artifact.write_text(json.dumps({
        **round_value,
        "rounds": [round_value],
        "models": ["gpt-5.6-terra", "gpt-5.6-luna"],
        "protocol": "stepgame-v2",
        "code": "stepgame_qualification",
        "endpoint_snapshot": snapshot,
        "manifest_sha256": hashlib.sha256((PACKAGE / "data" / "manifests" / "stepgame_test.json").read_bytes()).hexdigest(),
        "qualification_ladder": [256, 128, 64],
        "freeze_sha256": hashlib.sha256(frozen.read_bytes()).hexdigest(),
        "qualification_code_sha256": hashlib.sha256((PACKAGE / "stepgame_qualification.py").read_bytes()).hexdigest(),
    }, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return artifact


class FakeTransport:
    def __init__(self, unknown: bool = False) -> None:
        self.calls: list[tuple[dict[str, object], str]] = []
        self.unknown = unknown

    def request(self, request: dict[str, object], idempotency_key: str) -> dict[str, object]:
        self.calls.append((request, idempotency_key))
        if self.unknown:
            raise TimeoutError("connection unknown")
        tools = request.get("tools")
        if tools:
            graph = {"nodes": ["Ada", "Bea"], "edges": [{"source": "Ada", "target": "Bea", "direction": "left", "evidence_sentence_id": 1}]}
            return {"type": "response", "status": "completed", "model": request["model"], "output": [{"type": "function_call", "name": "SpatialConstraintGraph", "arguments": json.dumps(graph)}]}
        if "Record every explicitly stated" in str(request["input"]):
            return {"type": "response", "status": "completed", "model": request["model"], "output_text": "1: Ada is to the left of Bea."}
        return {"type": "response", "status": "completed", "model": request["model"], "output_text": '{"answer":"left"}'}


class CampaignTests(unittest.TestCase):
    def test_manifest_prompt_helper_error_branches_are_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            invalid_json = root / "invalid.json"
            invalid_json.write_text("{", encoding="utf-8")
            with self.assertRaisesRegex(CampaignError, "invalid JSON"):
                _read_json(invalid_json, [])
            empty_manifest = root / "empty.json"
            empty_manifest.write_text("[]", encoding="utf-8")
            with self.assertRaisesRegex(CampaignError, "nonempty list"):
                load_and_gate_manifest(empty_manifest)
            duplicate_manifest = root / "duplicate.json"
            duplicate_manifest.write_text(json.dumps([item(), item()]), encoding="utf-8")
            with self.assertRaisesRegex(CampaignError, "duplicate item id"):
                load_and_gate_manifest(duplicate_manifest)
            valid_manifest = root / "valid.json"
            valid_manifest.write_text(json.dumps([item()]), encoding="utf-8")
            self.assertEqual(len(load_and_gate_manifest(valid_manifest)), 1)
            with self.assertRaisesRegex(CampaignError, "raw example hash"):
                _gate_item({**item(), "raw_example": "bad"}, None)
            with self.assertRaisesRegex(CampaignError, "unsafe source file"):
                _gate_item({**item(), "source_file": "../bad"}, root)
            with self.assertRaisesRegex(CampaignError, "source hash mismatch"):
                _gate_item({**item(), "source_file": "missing.txt"}, root)
            with self.assertRaisesRegex(CampaignError, "invalid graph"):
                _gate_item({**item(), "story": [{"bad": 1}]}, None)
            with self.assertRaisesRegex(CampaignError, "expected=right"):
                _gate_item({**item(), "answer": "right"}, None)
        with self.assertRaisesRegex(CampaignError, "item must be object"):
            _as_item([], 0)
        with self.assertRaisesRegex(CampaignError, "expected fields"):
            _as_item({}, 0)
        with self.assertRaisesRegex(CampaignError, "id invalid"):
            _as_item({**item(), "id": ""}, 0)
        with self.assertRaisesRegex(CampaignError, "story/question invalid"):
            _as_item({**item(), "story": "bad"}, 0)

    def test_prompt_helper_error_branches_are_fail_closed(self) -> None:
        with self.assertRaisesRegex(CampaignError, "story_text unavailable"):
            _story_text({**item(), "story_text": []})
        with self.assertRaisesRegex(CampaignError, "story_text schema"):
            _story_text({**item(), "story_text": [{"sentence_id": 1}]})
        with self.assertRaisesRegex(CampaignError, "story_text fact"):
            _story_text({**item(), "story_text": [{"sentence_id": True, "text": "fact"}]})
        duplicate = {"sentence_id": 1, "text": "same"}
        with self.assertRaisesRegex(CampaignError, "duplicate story_text"):
            _story_text({**item(), "story_text": [duplicate, duplicate]})
        with self.assertRaisesRegex(CampaignError, "question schema"):
            _query({**item(), "question": []})
        with self.assertRaisesRegex(CampaignError, "question field"):
            _query({**item(), "question": {"source": "", "target": "Bea", "text": "bad"}})
        with self.assertRaisesRegex(CampaignError, "question.text mismatch"):
            _query({**item(), "question": {"source": "Ada", "target": "Bea", "text": "bad"}})

    def test_response_output_grammar_rejects_mixed_or_hidden_content(self) -> None:
        graph_call = {
            "type": "function_call", "name": "SpatialConstraintGraph",
            "arguments": json.dumps({"nodes": ["Ada", "Bea"], "edges": []}),
        }
        reasoning = {"type": "reasoning", "summary": []}
        answer_message = {
            "type": "message",
            "content": [{"type": "output_text", "text": '{"answer":"left"}'}],
        }
        self.assertEqual(len(_tool_calls({"output": [reasoning, graph_call]}, "item")), 1)
        with self.assertRaisesRegex(CampaignError, "unexpected output item"):
            _tool_calls({"output": [graph_call, answer_message]}, "item")
        with self.assertRaisesRegex(CampaignError, "top-level output_text"):
            _tool_calls({"output": [graph_call], "output_text": "leak"}, "item")

        self.assertEqual(
            _response_text({"output": [reasoning, answer_message]}, "item", "Direct"),
            '{"answer":"left"}',
        )
        self.assertEqual(
            _response_text({"output": [answer_message], "output_text": '{"answer":"left"}'}, "item", "Direct"),
            '{"answer":"left"}',
        )
        with self.assertRaisesRegex(CampaignError, "does not match"):
            _response_text({"output": [answer_message], "output_text": '{"answer":"right"}'}, "item", "Direct")
        with self.assertRaisesRegex(CampaignError, "unexpected output item"):
            _response_text({"output": [graph_call], "output_text": '{"answer":"left"}'}, "item", "Direct")

    def test_response_output_low_level_error_branches_are_fail_closed(self) -> None:
        mixed_content = {
            "output": [{"type": "message", "content": [
                {"type": "output_text", "text": '{"answer":"left"}'},
                {"type": "refusal", "refusal": "extra"},
            ]}],
        }
        with self.assertRaisesRegex(CampaignError, "message content"):
            _response_text(mixed_content, "item", "Direct")
        with self.assertRaisesRegex(CampaignError, "raw output must"):
            _response_text({"output": "bad"}, "item", "Direct")
        with self.assertRaisesRegex(CampaignError, "top-level output_text must"):
            _response_text({"output_text": 1}, "item", "Direct")
        with self.assertRaisesRegex(CampaignError, "no text output"):
            _response_text({}, "item", "Direct")
        with self.assertRaisesRegex(CampaignError, "exactly one message"):
            _response_text({"output": [{"type": "reasoning"}]}, "item", "Direct")
        with self.assertRaisesRegex(CampaignError, "message content"):
            _response_text({"output": [{"type": "message", "content": ["bad"]}]}, "item", "Direct")
        with self.assertRaisesRegex(CampaignError, "no output list"):
            _tool_calls({}, "item")
        with self.assertRaisesRegex(CampaignError, "status=None"):
            _validate_envelope(
                {"object": "response", "model": "gpt-5.6-terra"},
                "gpt-5.6-terra", "Direct", "item",
            )

    def test_breaker_stops_before_256th_request_when_prior_transient_rate_is_high(self) -> None:
        class FrontLoadedTransientTransport:
            def __init__(self) -> None:
                self.calls = 0

            def request(self, request: dict[str, object], key: str) -> dict[str, object]:
                self.calls += 1
                if self.calls <= 100:
                    raise CampaignTransientError("http=429")
                return {"type": "response", "status": "completed", "model": "gpt-5.6-terra", "output_text": '{"answer":"left"}'}

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inner = FrontLoadedTransientTransport()
            measured = _MeasuredTransport(inner, root, root / "results.json", threading.Event())
            for index in range(100):
                with self.assertRaises(CampaignTransientError):
                    measured.request({}, f"transient-{index}")
            for index in range(155):
                measured.request({}, f"success-{index}")
            with self.assertRaises(CampaignHardStop):
                measured.request({}, "must-not-reach-inner")
            artifact = json.loads((root / "downgrade_hard_stop.json").read_text(encoding="utf-8"))
            self.assertEqual(artifact["attempts"], 256)
            self.assertGreater(artifact["transient_rate"], 0.15)
            self.assertEqual(inner.calls, 255)

    def test_public_campaign_rejects_unpinned_or_unqualified_runs_before_transport(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subset, _ = campaign_inputs(root)
            transport = FakeTransport()
            with self.assertRaisesRegex(CampaignError, "manifest_gate"):
                public_run_campaign(subset, root / "out", transport, qualification_path=root / "missing.json", endpoint_snapshot="snap", concurrency=256)
            self.assertEqual(transport.calls, [])
            pinned = PACKAGE / "data" / "manifests" / "stepgame_test.json"
            with self.assertRaisesRegex(CampaignError, "qualification_gate"):
                public_run_campaign(pinned, root / "out", transport, qualification_path=root / "missing.json", endpoint_snapshot="snap", concurrency=256)
            false = root / "false.json"
            false.write_text(json.dumps({"ok": False}, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(CampaignError, "qualification_gate"):
                public_run_campaign(pinned, root / "out", transport, qualification_path=false, endpoint_snapshot="snap", concurrency=256)
            self.assertEqual(transport.calls, [])

    def test_public_campaign_binds_valid_qualification_sha_and_rejects_concurrency_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            artifact = qualification_artifact(root, "snap")
            frozen = root / "freeze.json"
            pinned = PACKAGE / "data" / "manifests" / "stepgame_test.json"
            transport = FakeTransport()
            with self.assertRaisesRegex(CampaignError, "equal concurrency"):
                public_run_campaign(pinned, root / "out", transport, qualification_path=artifact, endpoint_snapshot="snap", concurrency=128, freeze_path=frozen)
            self.assertEqual(transport.calls, [])
            with patch("stepgame_campaign.validate_qualification", return_value=hashlib.sha256(artifact.read_bytes()).hexdigest()), patch("stepgame_campaign._run_campaign_unchecked", return_value={"records": []}) as unchecked:
                result = public_run_campaign(pinned, root / "out", transport, qualification_path=artifact, endpoint_snapshot="snap", concurrency=256, freeze_path=frozen)
            self.assertEqual(result, {"records": []})
            self.assertEqual(unchecked.call_args.kwargs["qualification_sha256"], hashlib.sha256(artifact.read_bytes()).hexdigest())
            self.assertEqual((root / "out" / "qualification_artifact.json").read_bytes(), artifact.read_bytes())

    def test_resume_rejects_different_qualification_without_overwriting_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            artifact = qualification_artifact(root, "snap")
            replacement = root / "replacement.json"
            replacement_bytes = artifact.read_bytes().replace(b'"p99_ms": 1.0', b'"p99_ms": 2.0')
            replacement.write_bytes(replacement_bytes)
            copied = root / "out" / "qualification_artifact.json"
            copied.parent.mkdir(parents=True)
            copied.write_bytes(artifact.read_bytes())
            replacement_sha = hashlib.sha256(replacement_bytes).hexdigest()
            with patch("stepgame_campaign.validate_qualification", return_value=replacement_sha), patch("stepgame_campaign._run_campaign_unchecked") as unchecked:
                with self.assertRaisesRegex(CampaignError, "existing output qualification artifact differs"):
                    public_run_campaign(
                        PACKAGE / "data" / "manifests" / "stepgame_test.json",
                        root / "out", FakeTransport(), qualification_path=replacement,
                        endpoint_snapshot="snap", concurrency=256,
                        freeze_path=root / "freeze.json",
                    )
            self.assertEqual(copied.read_bytes(), artifact.read_bytes())
            unchecked.assert_not_called()

    def test_responses_transport_environment_and_http_outcomes_are_fail_closed(self) -> None:
        with patch.dict("stepgame_campaign.os.environ", {}, clear=True):
            with self.assertRaisesRegex(CampaignError, "LLM_PROXY"):
                ResponsesTransport.from_environment()
        with patch.dict("stepgame_campaign.os.environ", {
            "LLM_PROXY_BASE_URL": "https://proxy.example/",
            "LLM_PROXY_API_KEY": "test-key",
            "STEPGAME_ENDPOINT_SNAPSHOT": "snapshot-1",
        }, clear=True):
            transport = ResponsesTransport.from_environment()
        self.assertEqual(transport.base_url, "https://proxy.example")
        self.assertEqual(transport.endpoint_snapshot, "snapshot-1")
        for invalid_url in (
            "http://proxy.example",
            "https://user@proxy.example",
            "https://proxy.example?query=1",
            "https://proxy.example/other",
            "https:///v1",
        ):
            with self.assertRaisesRegex(CampaignError, "LLM_PROXY_BASE_URL"):
                ResponsesTransport(invalid_url, "test-key", "snapshot-1")
        self.assertEqual(ResponsesTransport("https://proxy.example/v1/", "test-key", "snapshot-1").base_url, "https://proxy.example/v1")

        request = {"model": "gpt-5.6-terra", "input": "offline test"}
        for status in (429, 500):
            error = urllib.error.HTTPError("https://proxy.example/responses", status, "overload", {}, None)
            with patch("stepgame_campaign.urllib.request.urlopen", side_effect=error):
                with self.assertRaises(CampaignTransientError):
                    transport.request(request, "retry-key")
        error = urllib.error.HTTPError("https://proxy.example/responses", 400, "bad request", {}, None)
        with patch("stepgame_campaign.urllib.request.urlopen", side_effect=error):
            with self.assertRaises(CampaignError):
                transport.request(request, "bad-key")
        with patch("stepgame_campaign.urllib.request.urlopen", side_effect=urllib.error.URLError("offline")):
            with self.assertRaises(CampaignHardStop):
                transport.request(request, "unknown-key")
        response = MagicMock()
        response.read.return_value = b"[]"
        response.__enter__.return_value = response
        response.__exit__.return_value = False
        with patch("stepgame_campaign.urllib.request.urlopen", return_value=response):
            with self.assertRaisesRegex(CampaignError, "non-object"):
                transport.request(request, "non-object-key")

    def test_resume_recovery_reuses_unknown_key_and_invalid_cached_nonobject_hard_stops(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest, source = campaign_inputs(root)
            output = root / "out"
            frozen = freeze(root, "recover")
            first = FakeTransport()
            run_campaign(manifest, output, first, source_dir=source, endpoint_snapshot="recover", freeze_path=frozen)
            direct_request, direct_key = next((request, key) for request, key in first.calls if "Story:" in str(request["input"]))
            checkpoint = output / "results.json"
            checkpoint.write_text(json.dumps([
                value for value in json.loads(checkpoint.read_text(encoding="utf-8"))
                if not (value["model"] == direct_request["model"] and value["arm"] == "Direct1")
            ]), encoding="utf-8")
            unknown = {"status": "unknown", "idempotency_key": direct_key}
            (output / "responses" / f"{direct_key}.json").write_text(json.dumps(unknown), encoding="utf-8")
            with self.assertRaises(CampaignHardStop):
                run_campaign(manifest, output, FakeTransport(), source_dir=source, endpoint_snapshot="recover", freeze_path=frozen)
            resumed = FakeTransport()
            report = run_campaign(manifest, output, resumed, source_dir=source, recover_unknown=True, endpoint_snapshot="recover", freeze_path=frozen)
            self.assertEqual(report["api_calls_current"], 1)
            self.assertEqual(report["attempts_current"], 1)
            self.assertEqual(resumed.calls[0][1], direct_key)

            checkpoint.write_text(json.dumps([
                value for value in report["records"]
                if not (value["model"] == direct_request["model"] and value["arm"] == "Direct1")
            ]), encoding="utf-8")
            (output / "responses" / f"{direct_key}.json").write_text(json.dumps(["not", "an", "object"]), encoding="utf-8")
            with self.assertRaises(CampaignHardStop):
                run_campaign(manifest, output, FakeTransport(), source_dir=source, endpoint_snapshot="recover", freeze_path=frozen)
            evidence = json.loads((output / "invalid_responses" / f"{direct_key}.json").read_text(encoding="utf-8"))
            self.assertEqual(evidence["raw_response"], ["not", "an", "object"])

    def test_rejects_resume_identity_and_checkpoint_schema_or_completeness_drift(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest, source = campaign_inputs(root)
            output = root / "out"
            frozen = freeze(root, "identity")
            run_campaign(manifest, output, FakeTransport(), source_dir=source, endpoint_snapshot="identity", freeze_path=frozen)
            transport = FakeTransport()
            with self.assertRaisesRegex(CampaignError, "identity drift"):
                run_campaign(manifest, output, transport, source_dir=source, endpoint_snapshot="identity", concurrency=2, freeze_path=frozen)
            self.assertEqual(transport.calls, [])

            checkpoint = output / "results.json"
            malformed = json.loads(checkpoint.read_text(encoding="utf-8"))
            malformed[0]["unexpected"] = True
            checkpoint.write_text(json.dumps(malformed), encoding="utf-8")
            with self.assertRaisesRegex(CampaignError, "schema mismatch"):
                run_campaign(manifest, output, FakeTransport(), source_dir=source, endpoint_snapshot="identity", freeze_path=frozen)
            graph_tampered = [{key: value for key, value in row.items() if key != "unexpected"} for row in malformed]
            gold_solver = next(row for row in graph_tampered if row["arm"] == "GoldSolver")
            gold_solver["graph"] = {
                **gold_solver["graph"],
                "edges": gold_solver["graph"]["edges"] * 2,
            }
            checkpoint.write_text(json.dumps(graph_tampered), encoding="utf-8")
            with self.assertRaisesRegex(CampaignError, "graph invalid"):
                run_campaign(manifest, output, FakeTransport(), source_dir=source, endpoint_snapshot="identity", freeze_path=frozen)
            items = json.loads(manifest.read_text(encoding="utf-8"))
            valid = {f"{row['item_id']}|{row['model']}|{row['arm']}": row for row in malformed[1:]}
            with self.assertRaisesRegex(CampaignError, "completeness"):
                _validate_records(valid, items, ("gpt-5.6-terra", "gpt-5.6-luna"), require_complete=True)

    def test_protocol_failures_keep_all_six_arms_in_fixed_denominator(self) -> None:
        class MalformedTransport(FakeTransport):
            def request(self, request: dict[str, object], key: str) -> dict[str, object]:
                self.calls.append((request, key))
                if request.get("tools"):
                    return {"type": "response", "status": "completed", "model": request["model"], "output": []}
                return {"type": "response", "status": "completed", "model": request["model"], "output_text": "not a protocol answer"}

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest, source = campaign_inputs(root)
            report = run_campaign(manifest, root / "out", MalformedTransport(), source_dir=source, endpoint_snapshot="protocol-failure", freeze_path=freeze(root, "protocol-failure"))
            self.assertEqual(len(report["records"]), 12)
            failed = [row for row in report["records"] if row["arm"] != "GoldSolver"]
            self.assertTrue(all(row["status"] == "protocol_failure" for row in failed))
            statistics = summarize_results(report["records"], expected_n=1)
            self.assertEqual(statistics["models"]["gpt-5.6-terra"]["arms"]["Direct1"]["coverage"], 0.0)

    def test_structured_t2_failure_keeps_successful_solver_record(self) -> None:
        class T2MalformedTransport(FakeTransport):
            def request(self, request: dict[str, object], key: str) -> dict[str, object]:
                response = super().request(request, key)
                if not request.get("tools") and "Materialized state:" in str(request["input"]):
                    return {"type": "response", "status": "completed", "model": request["model"], "output_text": "invalid answer"}
                return response

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            current = item()
            source = root / "source"
            source.mkdir()
            shutil.copyfile(PACKAGE / "data" / "source" / "correct.py", source / "correct.py")
            source.joinpath("qa4_test.txt").write_text(str(current["raw_example"]), encoding="utf-8")
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps([current]), encoding="utf-8")
            report = run_campaign(manifest, root / "out", T2MalformedTransport(), source_dir=source, endpoint_snapshot="structured-t2", freeze_path=freeze(root, "structured-t2"))
            rows = [row for row in report["records"] if row["model"] == "gpt-5.6-terra"]
            llm = next(row for row in rows if row["arm"] == "StructuredLLM")
            solver = next(row for row in rows if row["arm"] == "StructuredSolver")
            self.assertEqual(llm["status"], "protocol_failure")
            self.assertEqual(solver["status"], "complete")
            self.assertTrue(solver["coverage"])
            self.assertTrue(solver["correct"])

    def test_campaign_main_compacts_records_without_live_transport(self) -> None:
        fake_transport = FakeTransport()
        fake_transport.endpoint_snapshot = "mock-snapshot"
        report = {"manifest": "manifest.json", "records": [{"item_id": "x"}], "api_calls": 0}
        output = io.StringIO()
        with patch("stepgame_campaign.ResponsesTransport.from_environment", return_value=fake_transport), \
             patch("stepgame_campaign.run_campaign", return_value=report) as run, \
             patch.object(sys, "argv", ["stepgame_campaign.py", "--manifest", "manifest.json", "--output-dir", "out", "--source-dir", "source", "--concurrency", "1", "--qualification-path", "qualification.json"]), \
             patch("sys.stdout", output):
            main()
        self.assertEqual(json.loads(output.getvalue())["record_count"], 1)
        self.assertEqual(run.call_args.kwargs["endpoint_snapshot"], "mock-snapshot")

    def test_four_api_arms_two_solver_records_resume_and_stable_keys(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = root / "manifest.json"
            source = root / "source"
            source.mkdir()
            shutil.copyfile(PACKAGE / "data" / "source" / "correct.py", source / "correct.py")
            source.joinpath("qa4_test.txt").write_bytes(item()["raw_example"].encode())
            manifest.write_text(json.dumps([item()]), encoding="utf-8")
            first = FakeTransport()
            path = freeze(root, "test")
            report = run_campaign(manifest, root / "out", first, models=("gpt-5.6-terra", "gpt-5.6-luna"), source_dir=source, endpoint_snapshot="test", freeze_path=path)
            self.assertEqual(report["api_calls"], 12)
            self.assertEqual(len(report["records"]), 12)
            self.assertEqual({record["arm"] for record in report["records"]}, {"Direct1", "Prose2", "StructuredLLM", "StructuredSolver", "GoldGraphLLM", "GoldSolver"})
            self.assertTrue(all(record["correct"] for record in report["records"]))
            self.assertTrue(all(record["label"] == "left" and record["hop"] == 4 for record in report["records"]))
            for record in report["records"]:
                if record["arm"] in {"Prose2", "StructuredLLM", "StructuredSolver", "GoldSolver"}:
                    self.assertEqual(record["gold_edges"], item()["story"])
                    self.assertIn("graph", record)
            self.assertTrue(all(key.startswith("stepgame-") for _, key in first.calls))
            audits = list((root / "out" / "requests").glob("*.json"))
            self.assertEqual(len(audits), 12)
            audit = json.loads(audits[0].read_text(encoding="utf-8"))
            self.assertEqual(set(audit), {"canonical_request", "raw_response", "idempotency_key"})
            self.assertNotIn("api_key", json.dumps(audit).lower())
            prompts = "\n".join(str(request["input"]) for request, _ in first.calls)
            self.assertIn("Ada is to the left of Bea.", prompts)
            self.assertNotIn("\tleft\t1", prompts)
            statistics = summarize_results(report["records"], expected_n=1)
            self.assertEqual(statistics["expected_n"], 1)
            second = FakeTransport()
            resumed = run_campaign(manifest, root / "out", second, models=("gpt-5.6-terra", "gpt-5.6-luna"), source_dir=source, endpoint_snapshot="test", freeze_path=path)
            self.assertEqual(resumed["api_calls"], 0)
            self.assertEqual(resumed["api_calls_current"], 0)
            self.assertEqual(resumed["attempts_current"], 0)
            self.assertEqual(second.calls, [])

    def test_resume_repairs_half_pairs_without_skipping_missing_solver_records(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest, source = campaign_inputs(root)
            output = root / "out"
            frozen = freeze(root, "half-pair")
            run_campaign(manifest, output, FakeTransport(), source_dir=source, endpoint_snapshot="half-pair", freeze_path=frozen)
            checkpoint = output / "results.json"
            records = json.loads(checkpoint.read_text(encoding="utf-8"))
            repaired_models = {"StructuredSolver", "GoldSolver"}
            checkpoint.write_text(json.dumps([
                record for record in records
                if not (record["model"] == "gpt-5.6-terra" and record["arm"] in repaired_models)
            ]), encoding="utf-8")
            resumed_transport = FakeTransport()
            report = run_campaign(manifest, output, resumed_transport, source_dir=source, endpoint_snapshot="half-pair", freeze_path=frozen)
            self.assertEqual(len(report["records"]), 12)
            self.assertEqual(resumed_transport.calls, [])
            repaired = [record for record in report["records"] if record["model"] == "gpt-5.6-terra" and record["arm"] in repaired_models]
            self.assertEqual({record["arm"] for record in repaired}, repaired_models)
            expected_edges = json.loads(manifest.read_text(encoding="utf-8"))[0]["story"]
            self.assertTrue(all(record["gold_edges"] == expected_edges for record in repaired))
            self.assertEqual(next(record for record in repaired if record["arm"] == "GoldSolver")["status"], "complete")

    def test_rejects_cached_wrong_model_and_preserves_raw_invalid_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest, source = campaign_inputs(root)
            output = root / "out"
            frozen = freeze(root, "invalid-cache")
            first = FakeTransport()
            run_campaign(manifest, output, first, source_dir=source, endpoint_snapshot="invalid-cache", freeze_path=frozen)
            direct_request, direct_key = next((request, key) for request, key in first.calls if "Story:" in str(request["input"]))
            (output / "responses" / f"{direct_key}.json").write_text(json.dumps({"type": "response", "model": "wrong-model", "output_text": '{"answer":"left"}'}), encoding="utf-8")
            checkpoint = output / "results.json"
            checkpoint.write_text(json.dumps([
                record for record in json.loads(checkpoint.read_text(encoding="utf-8"))
                if not (record["model"] == direct_request["model"] and record["arm"] == "Direct1")
            ]), encoding="utf-8")
            with self.assertRaises(CampaignHardStop):
                run_campaign(manifest, output, FakeTransport(), source_dir=source, endpoint_snapshot="invalid-cache", freeze_path=frozen)
            evidence = json.loads((output / "invalid_responses" / f"{direct_key}.json").read_text(encoding="utf-8"))
            self.assertEqual(evidence["raw_response"]["model"], "wrong-model")
            self.assertEqual(evidence["idempotency_key"], direct_key)
            self.assertEqual(evidence["canonical_request"], direct_request)

    def test_rejects_checkpoint_metadata_drift_before_calls(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest, source = campaign_inputs(root)
            output = root / "out"
            frozen = freeze(root, "metadata")
            run_campaign(manifest, output, FakeTransport(), source_dir=source, endpoint_snapshot="metadata", freeze_path=frozen)
            checkpoint = output / "results.json"
            records = json.loads(checkpoint.read_text(encoding="utf-8"))
            records[0] = {**records[0], "hop": 999}
            checkpoint.write_text(json.dumps(records), encoding="utf-8")
            transport = FakeTransport()
            with self.assertRaises(CampaignError):
                run_campaign(manifest, output, transport, source_dir=source, endpoint_snapshot="metadata", freeze_path=frozen)
            self.assertEqual(transport.calls, [])

    def test_campaign_cli_help_lists_required_paths_and_recovery_switch(self) -> None:
        completed = subprocess.run(
            [sys.executable, str(PACKAGE / "stepgame_campaign.py"), "--help"],
            check=True,
            cwd=PACKAGE,
            capture_output=True,
            text=True,
        )
        self.assertIn("--manifest", completed.stdout)
        self.assertIn("--output-dir", completed.stdout)
        self.assertIn("--source-dir", completed.stdout)
        self.assertIn("--concurrency", completed.stdout)
        self.assertIn("--recover-unknown", completed.stdout)
        self.assertIn("--freeze-path", completed.stdout)

    def test_unknown_request_is_a_durable_hard_stop(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = root / "manifest.json"
            source = root / "source"
            source.mkdir()
            shutil.copyfile(PACKAGE / "data" / "source" / "correct.py", source / "correct.py")
            source.joinpath("qa4_test.txt").write_bytes(item()["raw_example"].encode())
            manifest.write_text(json.dumps([item()]), encoding="utf-8")
            with self.assertRaises(CampaignHardStop):
                run_campaign(manifest, root / "out", FakeTransport(True), models=("gpt-5.6-terra", "gpt-5.6-luna"), source_dir=source, endpoint_snapshot="test", freeze_path=freeze(root, "test"))
            self.assertTrue((root / "out" / "hard_stop.json").exists())

    def test_concurrency_reports_actual_highwater_and_retries_known_429(self) -> None:
        class RetryingTransport(FakeTransport):
            def __init__(self) -> None:
                super().__init__()
                self.active = self.highwater = 0
                self.lock = threading.Lock()
                self.failed = False
            def request(self, request: dict[str, object], key: str) -> dict[str, object]:
                with self.lock:
                    self.active += 1
                    self.highwater = max(self.highwater, self.active)
                    fail = not self.failed
                    self.failed = True
                time.sleep(0.01)
                with self.lock:
                    self.active -= 1
                if fail:
                    from stepgame_campaign import CampaignTransientError
                    raise CampaignTransientError("http=429")
                return super().request(request, key)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source"
            source.mkdir()
            shutil.copyfile(PACKAGE / "data" / "source" / "correct.py", source / "correct.py")
            current = item()
            source.joinpath("qa4_test.txt").write_text(str(current["raw_example"]), encoding="utf-8")
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps([current]), encoding="utf-8")
            report = run_campaign(manifest, root / "out", RetryingTransport(), models=("gpt-5.6-terra", "gpt-5.6-luna"), source_dir=source, concurrency=2, endpoint_snapshot="s1", freeze_path=freeze(root, "s1"))
            self.assertEqual(report["highwater"], 2)
            self.assertGreater(report["attempts"], report["api_calls"])

    def test_transient_rate_hard_stops_at_runtime_before_full_campaign(self) -> None:
        class ThresholdTransport(FakeTransport):
            def __init__(self) -> None:
                super().__init__()
                self.lock = threading.Lock()
                self.attempt_number = 0
                self.transport_calls: list[str] = []

            def request(self, request: dict[str, object], key: str) -> dict[str, object]:
                with self.lock:
                    self.attempt_number += 1
                    self.transport_calls.append(key)
                    should_retry = self.attempt_number % 6 == 0
                if should_retry:
                    raise CampaignTransientError("http=429")
                return FakeTransport.request(self, request, key)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest, source = campaign_inputs(root, 100)
            transport = ThresholdTransport()
            with patch("stepgame_campaign.time.sleep"):
                with self.assertRaises(CampaignHardStop):
                    run_campaign(manifest, root / "out", transport, models=("gpt-5.6-terra", "gpt-5.6-luna"), source_dir=source, concurrency=4, endpoint_snapshot="threshold", freeze_path=freeze(root, "threshold"))
            artifact = json.loads((root / "out" / "downgrade_hard_stop.json").read_text(encoding="utf-8"))
            self.assertGreaterEqual(artifact["attempts"], 256)
            self.assertGreater(artifact["transient_rate"], 0.15)
            self.assertEqual(artifact["checkpoint"], str(root / "out" / "results.json"))
            self.assertLess(len(transport.transport_calls), 320)

    def test_early_unknown_stops_queued_cells_without_next_stage_burst(self) -> None:
        class EarlyUnknownTransport(FakeTransport):
            def __init__(self) -> None:
                super().__init__()
                self.lock = threading.Lock()
                self.unknown_sent = False
                self.attempt_number = 0
                self.transport_calls: list[str] = []

            def request(self, request: dict[str, object], key: str) -> dict[str, object]:
                with self.lock:
                    self.attempt_number += 1
                    self.transport_calls.append(key)
                    if not self.unknown_sent:
                        self.unknown_sent = True
                        raise TimeoutError("connection unknown")
                return FakeTransport.request(self, request, key)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest, source = campaign_inputs(root, 40)
            transport = EarlyUnknownTransport()
            concurrency = 4
            with self.assertRaises(CampaignHardStop):
                run_campaign(manifest, root / "out", transport, models=("gpt-5.6-terra", "gpt-5.6-luna"), source_dir=source, concurrency=concurrency, endpoint_snapshot="unknown", freeze_path=freeze(root, "unknown"))
            self.assertTrue((root / "out" / "hard_stop.json").exists())
            self.assertLessEqual(len(transport.transport_calls), concurrency)


if __name__ == "__main__":
    unittest.main()
