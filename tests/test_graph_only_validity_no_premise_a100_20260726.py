import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("runner", ROOT / "scripts/run_graph_only_validity_no_premise_a100_20260726.py")
runner = importlib.util.module_from_spec(spec); assert spec.loader; spec.loader.exec_module(runner)
vspec = importlib.util.spec_from_file_location("validator", ROOT / "analysis/validate_graph_only_validity_no_premise_a100_20260726.py")
validator = importlib.util.module_from_spec(vspec); assert vspec.loader; vspec.loader.exec_module(validator)


class GraphOnlyNoPremiseA100Tests(unittest.TestCase):
    def setUp(self):
        self.original_hashes = [(module.MODEL_CONFIG_SHA256, module.MODEL_WEIGHT_INDEX_SHA256) for module in (runner, validator.runner)]

    def tearDown(self):
        for module, values in zip((runner, validator.runner), self.original_hashes):
            module.MODEL_CONFIG_SHA256, module.MODEL_WEIGHT_INDEX_SHA256 = values

    def fake_snapshot(self, root: Path) -> Path:
        snapshot = root / runner.MODEL_REVISION
        snapshot.mkdir(parents=True); (snapshot / "config.json").write_text('{"test":true}')
        (snapshot / "model.safetensors.index.json").write_text('{"weight_map":{}}')
        for module in (runner, validator.runner):
            module.MODEL_CONFIG_SHA256 = runner.sha256(snapshot / "config.json")
            module.MODEL_WEIGHT_INDEX_SHA256 = runner.sha256(snapshot / "model.safetensors.index.json")
        return snapshot

    def receipt(self, out: Path, stage: str):
        entries = [{"path": "frozen_manifest.json", "sha256": runner.sha256(out / "frozen_manifest.json"), "size_bytes": 1}]
        artifact = {"artifacts": entries, "root_sha256": runner.digest(entries)}
        artifact_path = out / "s3_receipts" / f"{stage}.artifacts.json"; runner.atomic_json(artifact_path, artifact)
        runner.atomic_json(out / "s3_receipts" / f"{stage}.json", {"stage": stage, "status": "SUCCESS", "s3_uri": "s3://test/shard", "receipt_id": "receipt-" + stage,
            "artifact_manifest_path": str(artifact_path.relative_to(out)), "artifact_manifest_sha256": runner.sha256(artifact_path),
            "artifact_root_sha256": artifact["root_sha256"], "uploaded_artifact_manifest_sha256": runner.sha256(artifact_path)})

    def make_complete_shard(self, out: Path, index: int, snapshot: Path):
        manifest = runner.prepare(out, 2, index)
        for task in manifest["tasks"]:
            runner.atomic_text(runner.cache_path(out, task["task_id"]), "reasoning\nAnswer: " + ("Yes" if task["oracle_truth"] else "No") + "\n")
        runner.finalize(out)
        runtime = {"environment": {"VLLM_USE_V1": "0", "QWEN_ENFORCE_EAGER": "1"}, "tp": 1, "gpu_util": .80,
                   "seed": 42, "temperature": .6, "top_p": .95, "max_tokens": 16384, "batch_size": 4}
        runner.atomic_json(out / "run_config.json", {"campaign": manifest["campaign"], "sharding": manifest["sharding"], "manifest_sha256": runner.sha256(out / "frozen_manifest.json"),
            "runner_sha256": runner.sha256(ROOT / "scripts/run_graph_only_validity_no_premise_a100_20260726.py"), "model": manifest["model"], "decoder": manifest["decoder"], "runtime_gate": runtime,
            "hardware": ["NVIDIA A100 80GB"], "s3_uri": "s3://test/shard", "local_model": {"resolved_snapshot": str(snapshot), "config_sha256": runner.MODEL_CONFIG_SHA256,
            "weight_index_sha256": runner.MODEL_WEIGHT_INDEX_SHA256, "download_dir": runner.APPROVED_DOWNLOAD_DIR}})
        self.receipt(out, "periodic-0048"); self.receipt(out, "final")
        runner.atomic_json(out / "run_status.json", {"status": "COMPLETE_SHARD", "expected_tasks": 288, "sharding": manifest["sharding"]})
        return manifest

    def test_two_shards_are_disjoint_96_triplets_and_no_premise(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp); m0 = runner.prepare(base / "shard0of2", 2, 0); m1 = runner.prepare(base / "shard1of2", 2, 1)
            self.assertEqual((m0["expected_triplets"], m0["expected_tasks"], m1["expected_triplets"], m1["expected_tasks"]), (96, 288, 96, 288))
            self.assertFalse(set(m0["frozen_ids"]) & set(m1["frozen_ids"]))
            self.assertEqual(sorted(m0["frozen_ids"] + m1["frozen_ids"]), runner.build_manifest()[0]["frozen_ids"])
            prompt = json.loads((base / "shard0of2" / "materialized_prompts" / f"{m0['tasks'][0]['task_id']}.json").read_text())[1]["content"]
            self.assertNotIn("Premise:", prompt)

    def test_complete_shard_is_not_outcome_evidence_and_merged_is(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); snapshot = self.fake_snapshot(root / "model")
            d0, d1 = root / "shard0of2", root / "shard1of2"; self.make_complete_shard(d0, 0, snapshot); self.make_complete_shard(d1, 1, snapshot)
            shard_report = validator.validate(d0)
            self.assertFalse(shard_report["outcome_evidence"]); self.assertTrue(shard_report["shard_complete"])
            merged = root / "merged"; merged.mkdir(); global_manifest, _ = runner.build_manifest()
            combined = {r["task_id"]: r for directory in (d0, d1) for r in json.loads((directory / "outcomes.json").read_text())["outcomes"]}
            outcomes = [combined[t["task_id"]] for t in global_manifest["tasks"]]; metrics, paired = runner.paired_metrics(outcomes)
            runner.atomic_json(merged / "frozen_manifest.json", global_manifest)
            runner.atomic_json(merged / "merge_receipt.json", {"shards": [{"path": str(d0), "manifest_sha256": runner.sha256(d0 / "frozen_manifest.json"), "outcomes_sha256": runner.sha256(d0 / "outcomes.json")}, {"path": str(d1), "manifest_sha256": runner.sha256(d1 / "frozen_manifest.json"), "outcomes_sha256": runner.sha256(d1 / "outcomes.json")} ]})
            runner.atomic_json(merged / "outcomes.json", {"outcomes": outcomes})
            runner.atomic_json(merged / "summary.json", {"status": "COMPLETE_MERGED", "outcome_evidence": True, "parse_coverage": 1.0, "paired": metrics})
            runner.atomic_json(merged / "run_status.json", {"status": "COMPLETE_MERGED"})
            self.assertTrue(validator.validate(merged)["outcome_evidence"])
            outcomes[1]["task_id"] = outcomes[0]["task_id"]; runner.atomic_json(merged / "outcomes.json", {"outcomes": outcomes})
            self.assertFalse(validator.validate(merged)["outcome_evidence"])

    def test_path_escape_and_premise_leak_fail_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); snapshot = self.fake_snapshot(root / "model"); out = root / "shard0of2"; manifest = self.make_complete_shard(out, 0, snapshot)
            outcomes = json.loads((out / "outcomes.json").read_text()); outcomes["outcomes"][0]["raw_path"] = "../outside.txt"; runner.atomic_json(out / "outcomes.json", outcomes)
            self.assertFalse(validator.validate(out)["shard_complete"])
            # An exact prompt comparison catches leakage even when task metadata is unchanged.
            prompt_path = out / "materialized_prompts" / f"{manifest['tasks'][0]['task_id']}.json"; prompt = json.loads(prompt_path.read_text()); prompt[1]["content"] += "\nPremise: forbidden"; runner.atomic_json(prompt_path, prompt)
            self.assertFalse(validator.validate(out)["shard_complete"])

    def test_runner_hash_or_receipt_root_tamper_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); snapshot = self.fake_snapshot(root / "model"); out = root / "shard0of2"; self.make_complete_shard(out, 0, snapshot)
            config = json.loads((out / "run_config.json").read_text()); config["runner_sha256"] = "bad"; runner.atomic_json(out / "run_config.json", config)
            self.assertFalse(validator.validate(out)["shard_complete"])
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); snapshot = self.fake_snapshot(root / "model"); out = root / "shard0of2"; self.make_complete_shard(out, 0, snapshot)
            receipt = out / "s3_receipts" / "final.json"; value = json.loads(receipt.read_text()); value["artifact_root_sha256"] = "bad"; runner.atomic_json(receipt, value)
            self.assertFalse(validator.validate(out)["shard_complete"])

    def test_receipt_hook_uses_python_not_zip_execute_bit(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            hook = out / "hook.py"
            hook.write_text("# hash-attested source\n")
            hook.chmod(0o644)
            args = SimpleNamespace(
                s3_uri="s3://test/campaign",
                s3_receipt_hook=str(hook),
            )
            receipt = out / "s3_receipts" / "periodic-0048.json"
            runner.atomic_json(
                receipt,
                {
                    "stage": "periodic-0048",
                    "status": "SUCCESS",
                    "s3_uri": args.s3_uri,
                    "receipt_id": "r",
                    "artifact_manifest_path": "s3_receipts/periodic-0048.artifacts.json",
                    "artifact_manifest_sha256": "a",
                    "artifact_root_sha256": "b",
                    "uploaded_artifact_manifest_sha256": "a",
                },
            )
            with patch.object(runner.subprocess, "run") as invoked:
                runner.receipt(out, "periodic-0048", args)
            invoked.assert_called_once_with(
                [sys.executable, str(hook), "periodic-0048", str(out), args.s3_uri],
                check=True,
            )


if __name__ == "__main__":
    unittest.main()
