#!/usr/bin/env python3
"""Offline fail-closed validator and merger for the two-shard H100 factorial."""
from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("factorial", ROOT / "scripts/ray_seed62_turn2_factorial_h100_20260727.py")
runner = importlib.util.module_from_spec(spec)
assert spec.loader
spec.loader.exec_module(runner)


def _load(path: Path) -> Any:
    return json.loads(path.read_text())


def validate_shard(out: Path, dataset: Path, oracle: Path) -> dict[str, Any]:
    errors: list[str] = []
    try:
        manifest = _load(out / "frozen_manifest.json")
        shard = manifest["shard"]
        expected, messages = runner.preflight(Path(manifest["source"]["results"]), Path(manifest["source"]["plan"]), dataset, oracle, expected_source_sha256=manifest["source"]["results_sha256"], expected_plan_sha256=manifest["source"]["plan_sha256"], expected_source_validation_sha256=manifest["source"]["validation_sha256"], source_validation=Path(manifest["source"]["validation"]), model_path=manifest["model"]["path"], model_revision=manifest["model"]["revision"], decoder=manifest["decoder"], runtime_fingerprint=manifest.get("runtime_fingerprint", ""))
        expected, messages = runner.materialize_shard(expected, messages, shard["shard_index"], shard["num_shards"])
        if expected != manifest:
            errors.append("manifest_not_deterministic_or_hash_drift")
        if manifest.get("turn1_called") is not False or manifest.get("source", {}).get("validation_outcome_evidence") is not True:
            errors.append("turn1_or_source_outcome_gate_invalid")
    except Exception as exc:
        return {"outcome_evidence": False, "shard_valid": False, "validation_errors": ["source_preflight_failed:" + str(exc)]}
    if not (out / "results.json").is_file() or not (out / "summary.json").is_file():
        return {"outcome_evidence": False, "shard_valid": False, "reason": "no_results", "validation_errors": errors, "shard_index": manifest["shard"]["shard_index"]}
    try:
        records = _load(out / "results.json")["records"]
        if len(records) != 64 or [record.get("idx") for record in records] != manifest["ordered_ids"]:
            errors.append("results_ids_mismatch")
        answers = {arm: [] for arm in runner.ARMS}
        attempts = {arm: [] for arm in runner.ARMS}
        labels, available = [], []
        for record, selected in zip(records, manifest["selected"]):
            labels.append(record.get("label")); available.append(record.get("predicted_graph_prompt_available"))
            if record.get("idx") != selected.get("idx") or record.get("message_sha256") != selected.get("message_sha256") or record.get("predicted_graph_prompt_available") != selected.get("predicted_available"):
                errors.append("record_manifest_mismatch")
            for arm in runner.ARMS:
                raw, answer, attempt = record.get("raw", {}).get(arm), record.get("answers", {}).get(arm), record.get("attempts", {}).get(arm)
                if raw is not None and runner.base.extract_answer(raw) != answer:
                    errors.append("raw_answer_mismatch")
                legal = (0,) if arm.startswith("predicted_graph") and not selected["predicted_available"] else (1, 2)
                if attempt not in legal:
                    errors.append("retry_accounting_invalid")
                answers[arm].append(answer); attempts[arm].append(attempt)
        expected_summary = runner.report(labels, available, answers, attempts)
        observed = _load(out / "summary.json")
        for key, value in expected_summary.items():
            if observed.get(key) != value:
                errors.append("summary_recompute_mismatch:" + key)
                break
    except Exception as exc:
        errors.append("results_or_summary_invalid:" + str(exc))
    # A single shard is execution/coverage evidence only.  The reviewer-facing
    # factorial estimands require the exact complementary pair, so only
    # ``merge`` may set outcome_evidence=true.
    return {"outcome_evidence": False, "shard_valid": not errors, "validation_errors": errors, "shard_index": manifest["shard"]["shard_index"], "ordered_ids_sha256": manifest["ordered_ids_sha256"], "n": manifest["n"]}


def merge(shard_dirs: list[Path], dataset: Path, oracle: Path) -> dict[str, Any]:
    if len(shard_dirs) != 2:
        return {"outcome_evidence": False, "validation_errors": ["exactly_two_shards_required"]}
    checks = [validate_shard(path, dataset, oracle) for path in shard_dirs]
    errors = [f"shard_{index}_invalid" for index, check in enumerate(checks) if not check["shard_valid"]]
    if errors:
        return {"outcome_evidence": False, "shard_validations": checks, "validation_errors": errors}
    manifests = [_load(path / "frozen_manifest.json") for path in shard_dirs]
    if {manifest["shard"]["shard_index"] for manifest in manifests} != {0, 1}:
        errors.append("shard_indices_not_exactly_0_1")
    manifests.sort(key=lambda manifest: manifest["shard"]["shard_index"])
    base_manifest = manifests[0]
    invariant_keys = ("protocol_version", "global_ordered_ids", "global_ordered_ids_sha256", "dataset_sha256", "oracle_sha256", "model", "decoder", "source", "runtime_fingerprint")
    if any(any(manifest.get(key) != base_manifest.get(key) for key in invariant_keys) for manifest in manifests[1:]):
        errors.append("cross_shard_frozen_identity_mismatch")
    union = manifests[0]["ordered_ids"] + manifests[1]["ordered_ids"]
    if len(union) != 128 or len(set(union)) != 128 or union != base_manifest.get("global_ordered_ids"):
        errors.append("shard_union_not_exact_global_ordered_128")
    if set(manifests[0]["ordered_ids"]) & set(manifests[1]["ordered_ids"]):
        errors.append("shard_intersection_not_empty")
    all_records = []
    for path in sorted(shard_dirs, key=lambda item: _load(item / "frozen_manifest.json")["shard"]["shard_index"]):
        all_records.extend(_load(path / "results.json")["records"])
    if [record["idx"] for record in all_records] != union:
        errors.append("merged_records_order_mismatch")
    labels = [record["label"] for record in all_records]
    available = [record["predicted_graph_prompt_available"] for record in all_records]
    answers = {arm: [record["answers"][arm] for record in all_records] for arm in runner.ARMS}
    attempts = {arm: [record["attempts"][arm] for record in all_records] for arm in runner.ARMS}
    summary = runner.report(labels, available, answers, attempts)
    return {"outcome_evidence": not errors, "merge_valid": not errors, "validation_errors": errors, "shard_validations": checks, "n": 128, "ordered_ids_sha256": runner.base.digest(union), "merged_summary": summary}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", action="append", required=True, help="one shard output directory; pass twice for merge")
    parser.add_argument("--dataset", default=str(ROOT / "datasets/corr2cause/test.csv")); parser.add_argument("--oracle", default=str(ROOT / "analysis/oracle_cpdag_id.json")); parser.add_argument("--merged-report")
    parser.add_argument("--shard-only", action="store_true", help="validate one completed shard; never emits outcome evidence")
    args = parser.parse_args()
    if args.shard_only:
        if len(args.out) != 1:
            parser.error("--shard-only requires exactly one --out")
        value = validate_shard(Path(args.out[0]), Path(args.dataset), Path(args.oracle))
        print(json.dumps(value, sort_keys=True)); return 0 if value["shard_valid"] else 1
    value = merge([Path(path) for path in args.out], Path(args.dataset), Path(args.oracle))
    if args.merged_report:
        runner.base.write(Path(args.merged_report), value)
    print(json.dumps(value, sort_keys=True)); return 0 if value["outcome_evidence"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
