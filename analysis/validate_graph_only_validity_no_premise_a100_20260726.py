#!/usr/bin/env python3
"""Fail-closed shard and merged-evidence validator for the no-premise UAT."""
from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("runner", ROOT / "scripts/run_graph_only_validity_no_premise_a100_20260726.py")
runner = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(runner)


def contained(root: Path, relative: str | None, required_prefix: str) -> Path | None:
    if not relative:
        return None
    path = Path(relative)
    if path.is_absolute() or not path.parts or path.parts[0] != required_prefix:
        return None
    try:
        target = (root / path).resolve()
        target.relative_to(root.resolve())
    except ValueError:
        return None
    return target


def receipt_valid(root: Path, value: dict, expected_uri: str) -> bool:
    if value.get("status") != "SUCCESS" or value.get("s3_uri") != expected_uri or not value.get("receipt_id"):
        return False
    manifest_path = contained(root, value.get("artifact_manifest_path"), "s3_receipts")
    if manifest_path is None or not manifest_path.is_file() or runner.sha256(manifest_path) != value.get("artifact_manifest_sha256"):
        return False
    try:
        artifact_manifest = json.loads(manifest_path.read_text())
        entries = artifact_manifest["artifacts"]
        return (isinstance(entries, list) and bool(entries) and artifact_manifest.get("root_sha256") == value.get("artifact_root_sha256")
                and runner.digest(entries) == value.get("artifact_root_sha256")
                and value.get("uploaded_artifact_manifest_sha256") == value.get("artifact_manifest_sha256"))
    except Exception:
        return False


def validate_shard(out: Path, *, require_complete: bool = False) -> dict:
    errors: list[str] = []
    try:
        actual = json.loads((out / "frozen_manifest.json").read_text())
        shard = actual["sharding"]
        expected, prompts = runner.shard_manifest(shard["num_shards"], shard["shard_index"])
        if actual != expected:
            errors.append("manifest_not_exact_pinned_shard_derivation")
    except Exception as exc:
        return {"outcome_evidence": False, "shard_complete": False, "validation_errors": [f"manifest_or_source_invalid:{exc}"]}
    for tid, prompt in prompts.items():
        try:
            stored = json.loads((out / "materialized_prompts" / f"{tid}.json").read_text())
            user = stored[1]["content"]
            if stored != prompt or "Premise:" in user or "All the statistical relations" in user:
                errors.append(f"premise_leak_or_prompt_drift:{tid}")
        except Exception as exc:
            errors.append(f"materialized_prompt_missing:{tid}:{exc}")
    opath, spath, cpath = out / "outcomes.json", out / "summary.json", out / "run_config.json"
    if not opath.exists() or not spath.exists() or not cpath.exists():
        errors.append("outcomes_summary_or_config_missing")
        return {"outcome_evidence": False, "shard_complete": False, "validation_errors": errors,
                "expected_triplets": actual["expected_triplets"], "expected_tasks": actual["expected_tasks"]}
    try:
        outcomes = json.loads(opath.read_text())["outcomes"]
        expected_tasks = actual["tasks"]
        if len(outcomes) != actual["expected_tasks"] or [x.get("task_id") for x in outcomes] != [x["task_id"] for x in expected_tasks] or len({x.get("task_id") for x in outcomes}) != len(outcomes):
            errors.append("task_ids_not_exact_unique_frozen_shard")
        for observed, task in zip(outcomes, expected_tasks):
            if any(observed.get(key) != task.get(key) for key in ("idx", "arm", "source_idx", "counterpart_idx", "oracle_truth", "original_truth", "cpdag_sha256", "prompt_sha256")):
                errors.append(f"frozen_graph_truth_or_source_drift:{observed.get('task_id')}")
            raw = contained(out, observed.get("raw_path"), "raw_responses")
            retry = contained(out, observed.get("retry_path"), "raw_retries") if observed.get("retry_path") else None
            selected = retry if retry is not None else raw
            if (raw is None or not raw.is_file() or (retry is not None and not retry.is_file())
                    or runner.sha256(raw) != observed.get("raw_sha256")
                    or (retry is not None and runner.sha256(retry) != observed.get("retry_sha256"))
                    or selected is None or runner.answer(selected.read_text()) != observed.get("prediction")
                    or observed.get("attempts") not in (1, 2) or observed.get("prediction") not in (0, 1)):
                errors.append(f"raw_response_retry_parse_or_path_failure:{observed.get('task_id')}")
        metrics, paired = runner.paired_metrics(outcomes)
        summary = json.loads(spath.read_text())
        expected_status = "COMPLETE_SHARD_NOT_EVIDENCE" if actual["sharding"]["num_shards"] == 2 else "COMPLETE"
        if (summary.get("status") != expected_status or summary.get("expected_tasks") != actual["expected_tasks"]
                or summary.get("complete_triplets") != actual["expected_triplets"] or summary.get("parse_coverage") != 1.0
                or summary.get("paired") != metrics or (actual["sharding"]["num_shards"] == 2 and "outcome_evidence" in summary)):
            errors.append("summary_or_shard_completion_failure")
        config = json.loads(cpath.read_text())
        runtime = {"environment": {"VLLM_USE_V1": "0", "QWEN_ENFORCE_EAGER": "1"}, "tp": 1, "gpu_util": .80,
                   "seed": 42, "temperature": .6, "top_p": .95, "max_tokens": 16384, "batch_size": 4}
        hardware = config.get("hardware")
        if (config.get("model") != actual["model"] or config.get("decoder") != actual["decoder"]
                or config.get("runner_sha256") != runner.sha256(ROOT / "scripts/run_graph_only_validity_no_premise_a100_20260726.py")
                or config.get("manifest_sha256") != runner.sha256(out / "frozen_manifest.json")
                or config.get("sharding") != actual["sharding"] or config.get("runtime_gate") != runtime
                or not isinstance(hardware, list) or len(hardware) != 1 or "A100" not in str(hardware[0]).upper()):
            errors.append("immutable_model_source_runner_hardware_or_runtime_failure")
        local_model = config.get("local_model", {})
        try:
            snapshot = Path(local_model["resolved_snapshot"])
            if (not snapshot.is_absolute() or snapshot.name != runner.MODEL_REVISION or not snapshot.is_dir()
                    or local_model.get("config_sha256") != runner.MODEL_CONFIG_SHA256
                    or local_model.get("weight_index_sha256") != runner.MODEL_WEIGHT_INDEX_SHA256
                    or local_model.get("download_dir") != runner.APPROVED_DOWNLOAD_DIR
                    or runner.sha256(snapshot / "config.json") != runner.MODEL_CONFIG_SHA256
                    or runner.sha256(snapshot / "model.safetensors.index.json") != runner.MODEL_WEIGHT_INDEX_SHA256):
                errors.append("resolved_local_model_attestation_failure")
        except Exception:
            errors.append("resolved_local_model_attestation_failure")
        receipts = [json.loads(path.read_text()) for path in (out / "s3_receipts").glob("*.json") if not path.name.endswith(".artifacts.json")]
        final = [x for x in receipts if x.get("stage") == "final"]
        periodic = [x for x in receipts if str(x.get("stage", "")).startswith("periodic-")]
        if len(final) != 1 or not periodic or not all(receipt_valid(out, receipt, config.get("s3_uri")) for receipt in receipts):
            errors.append("periodic_or_final_s3_receipt_artifact_manifest_failure")
        status = json.loads((out / "run_status.json").read_text())
        expected_run_status = "COMPLETE_SHARD" if actual["sharding"]["num_shards"] == 2 else "COMPLETE"
        if status.get("status") != expected_run_status:
            errors.append("run_status_not_complete")
    except Exception as exc:
        errors.append(f"shard_validation_exception:{exc}")
    shard_complete = not errors
    return {"outcome_evidence": False, "shard_complete": shard_complete, "validation_errors": errors,
            "expected_triplets": actual["expected_triplets"], "expected_tasks": actual["expected_tasks"]}


def validate_merged(out: Path) -> dict:
    errors: list[str] = []
    try:
        manifest, _ = runner.build_manifest()
        if json.loads((out / "frozen_manifest.json").read_text()) != manifest:
            errors.append("merged_manifest_not_exact_global_derivation")
        receipt = json.loads((out / "merge_receipt.json").read_text())
        sources = receipt.get("shards", [])
        if len(sources) != 2:
            errors.append("merge_does_not_name_exactly_two_shards")
        reports = []
        for source in sources:
            path = Path(source["path"])
            if runner.sha256(path / "frozen_manifest.json") != source.get("manifest_sha256") or runner.sha256(path / "outcomes.json") != source.get("outcomes_sha256"):
                errors.append("merge_source_hash_drift")
            reports.append(validate_shard(path, require_complete=True))
        if len(reports) != 2 or any(report["validation_errors"] or not report["shard_complete"] for report in reports):
            errors.append("merged_shard_validation_failure")
        outcomes = json.loads((out / "outcomes.json").read_text())["outcomes"]
        if len(outcomes) != 576 or [x.get("task_id") for x in outcomes] != [x["task_id"] for x in manifest["tasks"]] or len({x.get("task_id") for x in outcomes}) != 576:
            errors.append("merged_task_ids_not_disjoint_exhaustive_ordered_576")
        metrics, paired = runner.paired_metrics(outcomes)
        summary = json.loads((out / "summary.json").read_text())
        if summary.get("status") != "COMPLETE_MERGED" or summary.get("outcome_evidence") is not True or len(paired) != 192 or summary.get("paired") != metrics or summary.get("parse_coverage") != 1.0:
            errors.append("merged_summary_or_outcome_evidence_failure")
        directions = metrics["target_consistent_direction_splits"]
        if not directions["0_to_1"]["n"] or not directions["1_to_0"]["n"]:
            errors.append("merged_target_consistent_direction_split_failure")
        if json.loads((out / "run_status.json").read_text()).get("status") != "COMPLETE_MERGED":
            errors.append("merged_run_status_failure")
    except Exception as exc:
        errors.append(f"merged_validation_exception:{exc}")
    return {"outcome_evidence": not errors, "complete": not errors, "validation_errors": errors,
            "expected_triplets": 192, "expected_tasks": 576}


def validate(out: Path) -> dict:
    try:
        status = json.loads((out / "summary.json").read_text()).get("status")
    except Exception:
        status = ""
    return validate_merged(out) if status == "COMPLETE_MERGED" else validate_shard(out)


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--out", required=True)
    result = validate(Path(parser.parse_args().out).resolve())
    print(json.dumps(result, sort_keys=True))
    return 0 if result["outcome_evidence"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
