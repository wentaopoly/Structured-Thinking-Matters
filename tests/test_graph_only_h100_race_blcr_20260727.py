from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RACE_DIR = (
    ROOT
    / "experiments/rebuttal_20260726"
    / "graph_only_validity_probe_h100_race_blcr_20260727"
)


def load(name: str, relative: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


submit = load(
    "graph_only_h100_submit",
    "scripts/submit_graph_only_validity_no_premise_blcr_h100_race_20260727.py",
)
validator = load(
    "graph_only_h100_validator",
    "scripts/validate_graph_only_validity_no_premise_h100_20260727.py",
)


class GraphOnlyH100RaceTests(unittest.TestCase):
    def test_frozen_sources_are_exact_and_disjoint(self) -> None:
        sources = (
            ROOT
            / "experiments/rebuttal_20260726"
            / "graph_only_validity_probe_a100_tp1_no_premise_uat_20260726"
            / "qwen35-graph-only-no-premise-a100-tp1-uat-20260726-v3-shard0of2.graph-only-a100.launch.json",
            ROOT
            / "experiments/rebuttal_20260726"
            / "graph_only_validity_probe_a100_tp1_no_premise_blcr_20260726"
            / "qwen35-graph-only-no-premise-20260726-v2-blcr-a100-shard1of2.graph-only-blcr-a100.launch.json",
        )
        loaded = [
            submit.load_source(path, shard) for shard, path in enumerate(sources)
        ]
        self.assertEqual({value["shard_index"] for value in loaded}, {0, 1})
        self.assertTrue(
            all(
                value["frozen_source_sha256"] == submit.FROZEN_SHA256
                for value in loaded
            )
        )
        self.assertTrue(
            all(value["oracle_sha256"] == submit.REFERENCE_SHA256 for value in loaded)
        )
        self.assertTrue(
            all(value["model_revision"] == submit.MODEL_REVISION for value in loaded)
        )

    def test_bundle_attestation_rejects_duplicate_members(self) -> None:
        hashes = submit.verify_bundle(ROOT)
        with tempfile.TemporaryDirectory() as temporary:
            archive = Path(temporary) / "duplicate.zip"
            with zipfile.ZipFile(archive, "w") as handle:
                for relative in submit.REQUIRED:
                    handle.write(ROOT / relative, relative)
                handle.writestr(submit.REQUIRED[0], b"duplicate")
            with self.assertRaisesRegex(SystemExit, "unsafe or duplicate"):
                submit.attest_zip(archive, hashes)

    def test_passing_gate_binds_both_candidates_and_running_sources(self) -> None:
        gate = json.loads(
            (RACE_DIR / "submission_gate_20260726T234500Z.json").read_text()
        )
        self.assertIs(gate["passed"], True)
        self.assertEqual(gate["ray"]["gpu_used"], 2.0)
        self.assertEqual(gate["hardware"]["h100_physically_idle"], 2)
        self.assertEqual(
            {value["cluster"] for value in gate["sources"]}, {"uat", "blcr"}
        )
        self.assertTrue(all(value["running"] is True for value in gate["sources"]))
        self.assertTrue(
            all(value["submission_id_absent"] is True for value in gate["candidates"])
        )
        self.assertTrue(
            all(value["s3_prefix_empty"] is True for value in gate["candidates"])
        )

    def test_submitted_manifests_request_two_h100_shards_without_stop(self) -> None:
        manifests = [
            json.loads(path.read_text())
            for path in sorted(RACE_DIR.glob("*.launch.json"))
        ]
        self.assertEqual(len(manifests), 2)
        self.assertEqual(
            {value["request"]["shard_index"] for value in manifests}, {0, 1}
        )
        self.assertTrue(
            all(value["job"]["submit_status"] == "SUBMITTED" for value in manifests)
        )
        self.assertTrue(
            all(
                value["job"]["resources"]["accelerator_type:H100"] == 0.001
                for value in manifests
            )
        )
        self.assertTrue(
            all(
                value["race_protocol"]["automatic_loser_stop"] is False
                for value in manifests
            )
        )
        self.assertTrue(
            all(
                value["race_protocol"]["a100_stop_authorized"] is False
                for value in manifests
            )
        )
        self.assertTrue(
            all(
                "independent of answer metrics"
                in value["race_protocol"]["winner_requirement"]
                for value in manifests
            )
        )

    def test_h100_validator_is_bound_to_h100_runner(self) -> None:
        self.assertEqual(
            Path(validator.runner.__file__).name,
            "run_graph_only_validity_no_premise_h100_20260727.py",
        )
