from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from _contract import package_module, raw_row


class FakeResponse:
    def __init__(self, text: str = "", tool_arguments: str | None = None):
        self.id = "fake-response"
        self.model = "fake-model"
        self.output_text = text
        self.output = [] if tool_arguments is None else [
            {"type": "function_call", "name": "KinshipGraph", "arguments": tool_arguments}
        ]

    def model_dump(self):
        return {"id": self.id, "model": self.model, "output_text": self.output_text, "output": self.output}


class FakeResponses:
    def __init__(self, responses: list[FakeResponse]):
        self._responses = list(responses)
        self.calls: list[dict[str, object]] = []

    def create(self, **request):
        self.calls.append(request)
        if not self._responses:
            raise AssertionError("unexpected fake Responses request")
        return self._responses.pop(0)


class FakeClient:
    def __init__(self, responses: list[FakeResponse]):
        self.responses = FakeResponses(responses)


VALID_GRAPH = json.dumps(
    {"nodes": ["Ada", "Bea", "Cia"], "edges": [
        {"subject": "Ada", "relation": "mother", "object": "Bea"},
        {"subject": "Bea", "relation": "mother", "object": "Cia"},
    ]},
    separators=(",", ":"),
)


class RunnerIntegrationContractTests(unittest.TestCase):
    def setUp(self):
        manifest = package_module("clutrr_manifest")
        self.item = manifest.parse_raw_row(raw_row(answer="grandmother"), source_sha256="a" * 64, source_row=1)

    def test_fake_responses_integration_covers_direct_prose_structured_and_gold(self):
        runner = package_module("clutrr_runner")
        cases = {
            "Direct1": [FakeResponse('{"answer":"grandmother"}')],
            "Gold1": [FakeResponse('{"answer":"grandmother"}')],
            "Prose2": [FakeResponse(VALID_GRAPH), FakeResponse('{"answer":"grandmother"}')],
            "Structured2": [FakeResponse(tool_arguments=VALID_GRAPH), FakeResponse('{"answer":"grandmother"}')],
        }
        for arm, responses in cases.items():
            client = FakeClient(responses)
            result = runner.run_item(self.item, arm=arm, client=client, model="fake-model", max_attempts=1)
            self.assertEqual(result["outcome"], "correct", arm)
            self.assertEqual(result["prediction"], "grandmother", arm)
            self.assertEqual(len(client.responses.calls), 2 if arm.endswith("2") else 1)
            if arm == "Structured2":
                self.assertEqual(client.responses.calls[0]["tool_choice"], {"type": "function", "name": "KinshipGraph"})

    def test_invalid_t1_blocks_t2_without_sending_a_second_request(self):
        runner = package_module("clutrr_runner")
        client = FakeClient([FakeResponse("not JSON")])
        result = runner.run_item(self.item, arm="Prose2", client=client, model="fake-model", max_attempts=1)
        self.assertEqual(result["outcome"], "incorrect")
        self.assertEqual(result["failure_class"], "item_protocol_incorrect")
        self.assertEqual(result["turns"]["2"]["status"], "blocked")
        self.assertEqual(len(client.responses.calls), 1)

    def test_item_protocol_failure_is_incorrect_and_primary_metrics_keep_all_item_denominators(self):
        validate = package_module("clutrr_validate")
        metrics = package_module("clutrr_metrics")
        records = [
            {"example_id": "a", "arm": "Direct1", "gold": "grandmother", "prediction": "grandmother", "outcome": "correct"},
            {"example_id": "b", "arm": "Direct1", "gold": "grandmother", "prediction": None, "outcome": "incorrect", "failure_class": "item_protocol_incorrect"},
        ]
        validated = validate.validate_records(records)
        self.assertEqual(validated["incorrect_protocol_items"], ["b"])
        summary = metrics.primary_metrics(validated["records"])
        self.assertEqual(summary["n_primary"], 2)
        self.assertEqual(summary["n_correct"], 1)
        self.assertEqual(summary["accuracy"], 0.5)

    def test_tiny_runner_validator_metrics_archive_path_is_offline_and_auditable(self):
        runner = package_module("clutrr_runner")
        validate = package_module("clutrr_validate")
        metrics = package_module("clutrr_metrics")
        client = FakeClient([FakeResponse('{"answer":"grandmother"}')])
        with tempfile.TemporaryDirectory() as directory:
            result = runner.run_item(self.item, arm="Direct1", client=client, model="fake-model", max_attempts=1)
            report = validate.validate_records([result])
            summary = metrics.primary_metrics(report["records"])
            archive = metrics.archive_report(Path(directory), records=report["records"], metrics=summary)
            self.assertTrue(archive.exists())
            archived = json.loads(archive.read_text())
            self.assertEqual(archived["metrics"]["n_primary"], 1)
            self.assertEqual(archived["records"][0]["example_id"], self.item["example_id"])

    def test_full_3840_logical_calls_are_claimed_only_when_every_t1_succeeds(self):
        runner = package_module("clutrr_runner")
        item_ids = [f"item-{index:04d}" for index in range(640)]
        all_success = {item_id: {"Prose2_T1": "success", "Structured2_T1": "success"} for item_id in item_ids}
        blocked = dict(all_success)
        blocked["item-0000"] = {"Prose2_T1": "item_protocol_incorrect", "Structured2_T1": "success"}
        complete = runner.logical_call_accounting(item_ids, t1_outcomes=all_success)
        incomplete = runner.logical_call_accounting(item_ids, t1_outcomes=blocked)
        self.assertEqual(complete["planned_logical_calls"], 3840)
        self.assertEqual(complete["blocked_calls"], 0)
        self.assertEqual(incomplete["planned_logical_calls"], 3839)
        self.assertEqual(incomplete["blocked_calls"], 1)

    def test_attempt_and_retry_accounting_is_explicit(self):
        runner = package_module("clutrr_runner")
        accounting = runner.attempt_accounting([
            {"logical_call_id": "a", "attempt": 1, "status": "unknown"},
            {"logical_call_id": "a", "attempt": 2, "status": "success"},
            {"logical_call_id": "b", "attempt": 1, "status": "item_protocol_incorrect"},
            {"logical_call_id": "c", "attempt": 0, "status": "blocked"},
        ])
        self.assertEqual(accounting, {"logical_calls": 3, "attempts_sent": 3, "retries": 1, "blocked": 1, "terminal_success": 1, "terminal_incorrect": 1})


if __name__ == "__main__":
    unittest.main()
