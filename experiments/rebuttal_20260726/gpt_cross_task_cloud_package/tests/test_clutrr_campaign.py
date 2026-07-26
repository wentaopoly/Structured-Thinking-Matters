from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import tempfile
from threading import Lock
import types
import unittest
from unittest.mock import patch

from _contract import package_module, raw_row


class CampaignContractTests(unittest.TestCase):
    def setUp(self):
        manifest = package_module("clutrr_manifest")
        item = manifest.parse_raw_row(
            raw_row(answer="grandmother"),
            source_sha256="a" * 64,
            source_row=1,
        )
        self.item = {
            **item,
            "story": "[Bea] is the mother of [Ada]. [Cia] is [Bea]'s mother.",
            "arm_order": ["Direct1", "Prose2", "Structured2", "Gold1"],
        }

    def test_arm_plan_has_exactly_six_calls_and_preserves_input_separation(self):
        campaign = package_module("clutrr_campaign")
        plans = campaign.arm_plans(self.item, model="gpt-5.6-terra")
        self.assertEqual({name: len(stages) for name, stages in plans.items()}, {
            "Direct1": 1,
            "Gold1": 1,
            "Prose2": 2,
            "Structured2": 2,
        })
        prose_t1 = plans["Prose2"][0]["input"]
        structured_t1 = plans["Structured2"][0]["input"]
        self.assertIn(self.item["story"], prose_t1)
        self.assertIn(self.item["story"], structured_t1)
        self.assertNotIn("what is the relation of", prose_t1.lower())
        self.assertNotIn("what is the relation of", structured_t1.lower())
        self.assertNotIn(self.item["story"], plans["Gold1"][0]["input"])
        self.assertEqual(
            plans["Structured2"][0]["tool_choice"],
            {"type": "function", "name": "KinshipGraph"},
        )

    def test_concurrency_is_visible_and_never_silently_clamped(self):
        campaign = package_module("clutrr_campaign")
        self.assertEqual(campaign.validate_concurrency(256), 256)
        self.assertEqual(campaign.validate_concurrency("128"), 128)
        for invalid in (0, 257, True, "64.0"):
            with self.assertRaises(ValueError, msg=repr(invalid)):
                campaign.validate_concurrency(invalid)

    def test_openai_transient_exception_names_are_fallback_eligible(self):
        campaign = package_module("clutrr_campaign")
        names = ("APITimeoutError", "APIConnectionError", "RateLimitError", "InternalServerError")
        for name in names:
            error_type = type(name, (RuntimeError,), {})
            self.assertEqual(
                campaign._error_kind(error_type("temporary endpoint failure")),
                "fallback_eligible",
            )
        self.assertEqual(
            campaign._error_kind(RuntimeError("authentication failed")),
            "global_hard_stop",
        )

    def test_endpoint_and_snapshot_reject_cleartext_queries_and_secret_like_values(self):
        campaign = package_module("clutrr_campaign")
        valid = {
            "LLM_PROXY_BASE_URL": "https://example.test/v1/",
            "LLM_PROXY_API_KEY": "secret",
            "CLUTRR_ENDPOINT_SNAPSHOT": "endpoint__20260726T120000Z__clutrr-v1",
        }
        with patch.dict(os.environ, valid, clear=False):
            self.assertEqual(campaign._environment().base_url, "https://example.test/v1")
        invalid = (
            {"LLM_PROXY_BASE_URL": "http://example.test/v1"},
            {"LLM_PROXY_BASE_URL": "https://example.test/v1?token=secret"},
            {"CLUTRR_ENDPOINT_SNAPSHOT": "snapshot?key=secret"},
        )
        for override in invalid:
            with patch.dict(os.environ, {**valid, **override}, clear=False):
                with self.assertRaises(campaign.GlobalHardStop):
                    campaign._environment()

    def test_functional_subset_is_exactly_two_per_frozen_cell(self):
        campaign = package_module("clutrr_campaign")
        items = [
            {"example_id": f"{task}-{length}-{index}", "task": task, "length": length}
            for task in (1, 4)
            for length in (5, 6, 7, 8)
            for index in range(3)
        ]
        selected = campaign.functional_subset(items)
        self.assertEqual(len(selected), 16)
        counts = {
            (task, length): sum(
                item["task"] == task and item["length"] == length for item in selected
            )
            for task in (1, 4)
            for length in (5, 6, 7, 8)
        }
        self.assertEqual(
            counts,
            {(task, length): 2 for task in (1, 4) for length in (5, 6, 7, 8)},
        )

    def test_campaign_item_key_binds_model_and_example(self):
        campaign = package_module("clutrr_campaign")
        terra = campaign.campaign_item_key("gpt-5.6-terra", self.item["example_id"])
        luna = campaign.campaign_item_key("gpt-5.6-luna", self.item["example_id"])
        self.assertNotEqual(terra, luna)
        self.assertTrue(terra.startswith("gpt-5.6-terra__"))

    def test_fake_transport_campaign_is_complete_and_resume_sends_nothing(self):
        campaign = package_module("clutrr_campaign")

        class FakeResponse:
            def __init__(self, request, response_id):
                self.output_text = (
                    "Ada is the mother of Bea."
                    if "plain-text inventory" in request["input"]
                    else '{"answer":"grandmother"}'
                )
                self._raw = {
                    "id": response_id,
                    "model": request["model"],
                    "output_text": self.output_text,
                    "output": (
                        [{
                            "type": "function_call",
                            "name": "KinshipGraph",
                            "arguments": json.dumps({
                                "nodes": ["Ada", "Bea"],
                                "edges": [{
                                    "subject": "Ada",
                                    "relation": "mother",
                                    "object": "Bea",
                                }],
                            }),
                        }]
                        if "tools" in request
                        else []
                    ),
                }

            def model_dump(self):
                return self._raw

        class FakeResponses:
            calls = 0
            lock = Lock()
            idempotency_keys: set[str] = set()

            def create(self, **request):
                with self.lock:
                    type(self).calls += 1
                    response_id = f"fake-{type(self).calls}"
                    type(self).idempotency_keys.add(
                        request["extra_headers"]["Idempotency-Key"]
                    )
                return FakeResponse(request, response_id)

        class FakeOpenAI:
            def __init__(self, **_):
                self.responses = FakeResponses()

            def __enter__(self):
                return self

            def __exit__(self, *_):
                return None

        class FakeHttpClient:
            def __init__(self, **_):
                pass

            def close(self):
                pass

        fake_openai = types.SimpleNamespace(
            DefaultHttpxClient=FakeHttpClient,
            OpenAI=FakeOpenAI,
        )
        fake_httpx = types.SimpleNamespace(Limits=lambda **values: values)
        items = [
            {
                **self.item,
                "example_id": f"clutrr-{task}-{length}-{index}",
                "task": task,
                "length": length,
            }
            for task in (1, 4)
            for length in (5, 6, 7, 8)
            for index in range(2)
        ]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps(items), encoding="utf-8")
            output = root / "run"
            environment = {
                "LLM_PROXY_BASE_URL": "https://example.test/v1",
                "LLM_PROXY_API_KEY": "secret",
                "CLUTRR_ENDPOINT_SNAPSHOT": "snapshot-1",
            }
            with patch.dict(os.environ, environment, clear=False), patch.dict(
                sys.modules,
                {"openai": fake_openai, "httpx": fake_httpx},
            ), patch("clutrr_campaign.importlib.metadata.version", return_value="test-sdk"):
                campaign.run_campaign(
                    manifest,
                    output,
                    ("gpt-5.6-terra",),
                    2,
                    "functional",
                    require_frozen=False,
                )
                first_call_count = FakeResponses.calls
                campaign.run_campaign(
                    manifest,
                    output,
                    ("gpt-5.6-terra",),
                    2,
                    "functional",
                    require_frozen=False,
                )
            self.assertEqual(first_call_count, 96)
            self.assertEqual(FakeResponses.calls, first_call_count)
            self.assertEqual(len(FakeResponses.idempotency_keys), first_call_count)
            results = json.loads((output / "results.json").read_text())
            self.assertEqual(len(results["checkpoints"]), 16)
            self.assertTrue(
                all(
                    set(checkpoint["arms"]) == set(campaign.ARMS)
                    for checkpoint in results["checkpoints"]
                )
            )
            records = json.loads((output / "records.json").read_text())
            metrics = json.loads((output / "metrics.json").read_text())
            self.assertEqual(len(records), 64)
            self.assertEqual(
                metrics["models"]["gpt-5.6-terra"]["arms"]["Structured2"]["n_primary"],
                16,
            )
            self.assertEqual(
                metrics["models"]["gpt-5.6-terra"]["structured_vs_prose"]["paired"],
                16,
            )

    def test_recovery_of_unknown_request_hard_stops_without_resending(self):
        campaign = package_module("clutrr_campaign")

        class NeverCall:
            class Responses:
                def create(self, **_):
                    raise AssertionError("unknown request must not be resent")

            responses = Responses()

        state = {
            "item_key": "gpt-5.6-terra__example-1",
            "model": "gpt-5.6-terra",
            "example": {"example_id": "example-1"},
            "arms": {
                "Direct1": {
                    "status": "running",
                    "calls": {
                        "answer": {
                            "attempts": [{"attempt": 1, "status": "started"}],
                        }
                    },
                    "events": [],
                }
            },
        }
        environment = campaign.Environment(
            "https://example.test/v1",
            "secret",
            "snapshot-1",
        )
        with tempfile.TemporaryDirectory() as directory:
            caller = campaign.Caller(
                client=NeverCall(),
                state=state,
                checkpoint=Path(directory) / "checkpoint.json",
                model="gpt-5.6-terra",
                environment=environment,
            )
            with self.assertRaises(campaign.GlobalHardStop):
                caller.call(
                    "Direct1",
                    "answer",
                    campaign._request("gpt-5.6-terra", "prompt", 8),
                )

    def test_explicit_unknown_recovery_reuses_idempotency_key(self):
        campaign = package_module("clutrr_campaign")

        class Response:
            output_text = '{"answer":"mother"}'

            def model_dump(self):
                return {
                    "id": "recovered-1",
                    "model": "gpt-5.6-terra",
                    "output_text": self.output_text,
                    "output": [],
                }

        class Client:
            class Responses:
                requests: list[dict[str, object]] = []

                def create(self, **request):
                    self.requests.append(request)
                    return Response()

            responses = Responses()

        request = campaign._request("gpt-5.6-terra", "prompt", 8)
        state = {
            "item_key": "gpt-5.6-terra__example-1",
            "model": "gpt-5.6-terra",
            "example": {"example_id": "example-1"},
            "arms": {
                "Direct1": {
                    "status": "running",
                    "calls": {
                        "answer": {
                            "attempts": [{
                                "attempt": 1,
                                "status": "unknown_request_hard_stop",
                            }],
                        }
                    },
                    "events": [],
                }
            },
        }
        with tempfile.TemporaryDirectory() as directory:
            caller = campaign.Caller(
                client=Client(),
                state=state,
                checkpoint=Path(directory) / "checkpoint.json",
                model="gpt-5.6-terra",
                environment=campaign.Environment(
                    "https://example.test/v1",
                    "secret",
                    "snapshot-1",
                ),
                retry_unknown_with_idempotency=True,
            )
            caller.call("Direct1", "answer", request)
        attempts = state["arms"]["Direct1"]["calls"]["answer"]["attempts"]
        self.assertEqual(attempts[0]["status"], "unknown_retry_authorized")
        self.assertEqual(attempts[1]["status"], "response")
        self.assertIn("Idempotency-Key", Client.responses.requests[0]["extra_headers"])

    def test_production_mode_gate_rejects_dev_as_full_and_full_without_evidence(self):
        campaign = package_module("clutrr_campaign")
        environment = campaign.Environment(
            "https://example.test/v1",
            "secret",
            "snapshot-1",
        )
        common = {
            "subset": "all",
            "models": campaign.MODELS,
            "concurrency": 256,
            "environment": environment,
            "require_frozen": True,
            "functional_results": None,
            "qualification_ladder": None,
        }
        with self.assertRaises(campaign.GlobalHardStop):
            campaign._execution_gate(
                source_provenance={"mode": "dev"},
                **common,
            )
        with self.assertRaises(campaign.GlobalHardStop):
            campaign._execution_gate(
                source_provenance={"mode": "full"},
                **common,
            )

    def test_full_gate_accepts_matching_complete_smoke_and_qualification(self):
        campaign = package_module("clutrr_campaign")
        environment = campaign.Environment(
            "https://example.test/v1",
            "secret",
            "snapshot-1",
        )
        checkpoints = [
            {
                "model": model,
                "example": {"example_id": f"example-{index}"},
                "arms": {
                    arm: {"status": "complete"}
                    for arm in campaign.ARMS
                },
            }
            for model in campaign.MODELS
            for index in range(16)
        ]
        functional = {
            "run": {
                "subset": "functional",
                "models": list(campaign.MODELS),
                "endpoint": environment.base_url,
                "endpoint_snapshot": environment.endpoint_snapshot,
                "protocol_sha256": campaign.canonical_sha256(campaign.PROTOCOL),
                "code_sha256": campaign._code_hashes(),
                "source_provenance": {"mode": "dev"},
            },
            "checkpoints": checkpoints,
        }
        selected = {
            "candidate": 256,
            "passed": True,
            "endpoint": environment.base_url,
            "endpoint_snapshot": environment.endpoint_snapshot,
            "protocol_sha256": campaign.canonical_sha256(campaign.PROTOCOL),
            "code_sha256": campaign._code_hashes(),
            "manifest_sha256": (
                "be5fc7dadc0f327515f80b4f76a9b2a8b2a6264276de76f84b8e0ad68ec43834"
            ),
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            functional_path = root / "results.json"
            ladder_path = root / "ladder.json"
            functional_path.write_text(json.dumps(functional))
            ladder_path.write_text(json.dumps({
                "selected_concurrency": 256,
                "reports": [selected],
            }))
            gate = campaign._execution_gate(
                subset="all",
                source_provenance={"mode": "full"},
                models=campaign.MODELS,
                concurrency=256,
                environment=environment,
                require_frozen=True,
                functional_results=functional_path,
                qualification_ladder=ladder_path,
            )
        self.assertEqual(gate["stage"], "full")
        self.assertEqual(gate["selected_concurrency"], 256)


if __name__ == "__main__":
    unittest.main()
