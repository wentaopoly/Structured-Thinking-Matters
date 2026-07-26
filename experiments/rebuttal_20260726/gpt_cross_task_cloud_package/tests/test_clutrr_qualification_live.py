from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import tempfile
from threading import Barrier, Lock
import types
import unittest
from unittest.mock import patch

from _contract import PACKAGE_ROOT, package_module, raw_row


class LiveQualificationContractTests(unittest.TestCase):
    def setUp(self):
        manifest = package_module("clutrr_manifest")
        rows = [{**raw_row(), "id": f"source-{index:04d}"} for index in range(30)]
        self.items = manifest.build_manifest(rows, source_sha256="e" * 64)

    def test_candidate_selection_is_balanced_and_nonrepeating_within_shape(self):
        qualification = package_module("clutrr_qualification")
        selected = qualification.select_qualification_records(
            self.items,
            models=("gpt-5.6-terra", "gpt-5.6-luna"),
            candidate=256,
        )
        self.assertEqual(len(selected), 256)
        groups: dict[tuple[str, str], list[dict[str, object]]] = {}
        for record in selected:
            groups.setdefault((record["model"], record["call_type"]), []).append(record)
        self.assertEqual(len(groups), 12)
        self.assertLessEqual(max(map(len, groups.values())) - min(map(len, groups.values())), 1)
        for records in groups.values():
            identifiers = [record["base_item_id"] for record in records]
            self.assertEqual(len(identifiers), len(set(identifiers)))

    def test_all_six_live_requests_use_frozen_production_shapes(self):
        qualification = package_module("clutrr_qualification")
        manifest = package_module("clutrr_manifest")
        records = manifest.build_qualification_manifest(
            self.items[:1],
            models=("gpt-5.6-terra",),
        )
        by_id = {item["example_id"]: item for item in self.items}
        requests = {
            record["call_type"]: qualification.qualification_request(record, by_id)
            for record in records
        }
        self.assertEqual(
            set(requests),
            {
                "Direct1",
                "Gold1",
                "Prose2_T1",
                "Prose2_T2",
                "Structured2_T1",
                "Structured2_T2",
            },
        )
        self.assertIn("tools", requests["Structured2_T1"])
        self.assertNotIn("tools", requests["Structured2_T2"])
        story = self.items[0]["story"]
        self.assertIn(story, requests["Direct1"]["input"])
        self.assertIn(story, requests["Prose2_T1"]["input"])
        self.assertIn(story, requests["Structured2_T1"]["input"])
        self.assertNotIn("Story:", requests["Gold1"]["input"])
        for call_type in ("Prose2_T2", "Structured2_T2"):
            self.assertNotIn("Story:", requests[call_type]["input"])
            self.assertIn("Turn 1 state:", requests[call_type]["input"])

    def test_live_candidate_uses_real_sdk_call_overlap_accounting_with_fake_transport(self):
        qualification = package_module("clutrr_qualification")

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
            barrier = Barrier(64)
            counter = 0
            lock = Lock()

            def create(self, **request):
                self.barrier.wait(timeout=10)
                with self.lock:
                    type(self).counter += 1
                    response_id = f"q-{type(self).counter}"
                return FakeResponse(request, response_id)

        class FakeHttpClient:
            def __init__(self, **_):
                pass

            def close(self):
                pass

        class FakeOpenAI:
            def __init__(self, **_):
                self.responses = FakeResponses()

            def __enter__(self):
                return self

            def __exit__(self, *_):
                return None

        fake_openai = types.SimpleNamespace(
            DefaultHttpxClient=FakeHttpClient,
            OpenAI=FakeOpenAI,
        )
        fake_httpx = types.SimpleNamespace(Limits=lambda **values: values)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "c64"
            environment = {
                "LLM_PROXY_BASE_URL": "https://example.test/v1",
                "LLM_PROXY_API_KEY": "secret",
                "CLUTRR_ENDPOINT_SNAPSHOT": "snapshot-1",
            }
            with patch.dict(os.environ, environment, clear=False), patch.dict(
                sys.modules,
                {"openai": fake_openai, "httpx": fake_httpx},
            ):
                report = qualification.run_candidate(
                    self.items,
                    manifest_hash="f" * 64,
                    output=output,
                    candidate=64,
                )
            self.assertTrue(report["passed"])
            self.assertEqual(report["tracker_highwater"], 64)
            self.assertEqual(report["max_overlap"], 64)
            self.assertEqual(report["status_counts"], {"response": 64})
            self.assertEqual(len(list((output / "calls").glob("*.json"))), 64)

    def test_ladder_stops_at_first_pass_and_assessment_rejects_unknowns(self):
        qualification = package_module("clutrr_qualification")
        manifest = PACKAGE_ROOT / "data" / "manifests" / "clutrr_dev.json"
        passing = {
            "candidate": 256,
            "passed": True,
            "reason": "passed",
        }
        with tempfile.TemporaryDirectory() as directory, patch(
            "clutrr_qualification.run_candidate",
            return_value=passing,
        ) as run:
            selected = qualification.run_ladder(manifest, Path(directory) / "ladder")
            self.assertEqual(selected, 256)
            self.assertEqual(run.call_count, 1)
        unknown = qualification.assess_candidate(
            256,
            tracker_highwater=256,
            max_overlap=256,
            known_retry_rate=0,
            rate_error_rate=0,
            p99_seconds=1,
            event_ids=(1,),
            unknown_count=1,
        )
        self.assertEqual(unknown.reason, "unknown_request_hard_stop")
        failed = qualification.assess_candidate(
            128,
            tracker_highwater=127,
            max_overlap=127,
            known_retry_rate=0,
            rate_error_rate=0,
            p99_seconds=1,
            event_ids=(1,),
        )
        self.assertFalse(failed.passed)
        self.assertEqual(
            qualification.next_candidate(
                [256],
                package_module("clutrr_common").ErrorClass.FALLBACK_ELIGIBLE,
                (1,),
            )[0],
            128,
        )


if __name__ == "__main__":
    unittest.main()
