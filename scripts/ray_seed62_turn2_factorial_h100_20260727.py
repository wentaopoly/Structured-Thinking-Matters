#!/usr/bin/env python3
"""Turn-2-only seed62 graph x premise factorial runner (one H100, TP=1).

This file deliberately imports the previously audited no-premise runner for
graph validation, hashing, CPDAG rendering, answer parsing, and fail-closed
metrics.  It never calls Turn 1.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
BASE_PATH = ROOT / "scripts/ray_gold_cpdag_turn2_no_premise_20260726.py"
spec = importlib.util.spec_from_file_location("base_turn2", BASE_PATH)
base = importlib.util.module_from_spec(spec)
assert spec.loader
spec.loader.exec_module(base)

PROTOCOL = "seed62-turn2-factorial-h100-tp1-v1"
GRAPHS = ("predicted_graph", "gold_graph")
PREMISES = ("with_premise", "no_premise")
ARMS = tuple(f"{graph}__{premise}" for graph in GRAPHS for premise in PREMISES)
MODEL_CONFIG_SHA256 = "f8d190c5b89c1521220f935d2567a587d6e291ed69066a45a106560b05a2174c"
MODEL_WEIGHT_INDEX_SHA256 = "b3737e9d00bda0e37f0b873629d98bf9b407bef35735b9193c23d9844bcc96a6"


def build_messages(text: str, graph: dict[str, Any], task_id: int, premise_mode: str) -> list[dict[str, Any]]:
    """Render the existing structured Turn-2 contract in either premise mode."""
    from src.prompts import SYSTEM_STRUCTURED_V2, make_tool_result_v2, make_user_prompt

    if premise_mode not in PREMISES:
        raise ValueError("unknown premise mode")
    pieces = text.split("Hypothesis:", 1)
    premise = pieces[0].replace("Premise:", "").strip()
    hypothesis = pieces[1].strip() if len(pieces) == 2 else ""
    user = make_user_prompt(premise, hypothesis) if premise_mode == "with_premise" else f'Can we deduce the following: {hypothesis}? Answer "Yes" or "No".\n'
    if premise_mode == "no_premise" and premise and premise in user:
        raise RuntimeError("no-premise leak")
    call = f"call{task_id:05d}"
    return [
        {"role": "system", "content": SYSTEM_STRUCTURED_V2},
        {"role": "user", "content": user},
        {"role": "assistant", "content": None, "tool_calls": [{"id": call, "type": "function", "function": {"name": "CausalAnalysis", "arguments": json.dumps(graph, sort_keys=True)}}]},
        {"role": "tool", "name": "CausalAnalysis", "tool_call_id": call, "content": make_tool_result_v2(graph, base.dot(graph))},
    ]


def message_digest(messages: list[dict[str, Any]]) -> str:
    """Digest all prompt-bearing roles; graph differences live only in the tool payload."""
    return base.digest([
        {"role": item["role"], "content": item.get("content")} if item["role"] != "assistant" else {"role": "assistant", "tool": "CausalAnalysis"}
        for item in messages
    ])


def preflight(source_results: Path, source_plan: Path, dataset: Path, oracle: Path, *,
              expected_source_sha256: str, expected_plan_sha256: str,
              expected_source_validation_sha256: str, source_validation: Path,
              model_path: str, model_revision: str, decoder: dict[str, Any], runtime_fingerprint: str = "") -> tuple[dict[str, Any], dict[str, list[list[dict[str, Any]]]]]:
    """Freeze all source/content identities before any model outcome is read."""
    source_results, source_plan, dataset, oracle, source_validation = map(Path, (source_results, source_plan, dataset, oracle, source_validation))
    if base.sha256(source_results) != expected_source_sha256 or base.sha256(source_plan) != expected_plan_sha256:
        raise RuntimeError("source result/plan hash mismatch")
    if base.sha256(source_validation) != expected_source_validation_sha256:
        raise RuntimeError("source validator hash mismatch")
    validation = json.loads(source_validation.read_text())
    if validation.get("outcome_evidence") is not True:
        raise RuntimeError("source validator outcome_evidence is not true")
    source = json.loads(source_results.read_text())
    plan = json.loads(source_plan.read_text())
    with dataset.open() as handle:
        rows = list(csv.DictReader(handle))
    oracle_data = json.loads(oracle.read_text())
    ids = plan.get("tier_ids", {}).get("128")
    records = source.get("records")
    if not isinstance(ids, list) or len(ids) != 128 or len(set(ids)) != 128 or [r.get("idx") for r in records or []] != ids:
        raise RuntimeError("source IDs are not exact ordered unique tier128")
    if plan.get("dataset_sha256") != base.sha256(dataset) or plan.get("oracle_sha256") != base.sha256(oracle):
        raise RuntimeError("dataset/oracle hash drift")
    selected: list[dict[str, Any]] = []
    messages = {arm: [] for arm in ARMS}
    for ordinal, (idx, record) in enumerate(zip(ids, records)):
        if not isinstance(idx, int) or not 0 <= idx < len(rows) or record.get("label") != int(float(rows[idx]["label"])):
            raise RuntimeError("source label mismatch")
        predicted, gold = record.get("predicted_graph"), oracle_data[idx]
        if record.get("gold_graph") != gold or not base.strict_graph(gold):
            raise RuntimeError("gold graph mismatch/semantic invalid")
        if predicted is not None and not base.strict_graph(predicted):
            raise RuntimeError("selected predicted graph semantic invalid")
        per_arm: dict[str, str | None] = {}
        for premise in PREMISES:
            gold_message = build_messages(rows[idx]["input"], gold, ordinal, premise)
            predicted_message = build_messages(rows[idx]["input"], predicted, ordinal, premise) if predicted is not None else None
            if predicted_message is not None:
                # Same presentation except the intended tool payload graph.
                if [x.get("content") for x in predicted_message[:2]] != [x.get("content") for x in gold_message[:2]]:
                    raise RuntimeError("paired messages differ beyond graph")
            per_arm[f"gold_graph__{premise}"] = message_digest(gold_message)
            per_arm[f"predicted_graph__{premise}"] = message_digest(predicted_message) if predicted_message else None
            messages[f"gold_graph__{premise}"].append(gold_message)
            messages[f"predicted_graph__{premise}"].append(predicted_message)
        selected.append({"idx": idx, "label": record["label"], "predicted_available": predicted is not None, "graph_sha256": {"predicted_graph": base.digest(predicted) if predicted is not None else None, "gold_graph": base.digest(gold)}, "message_sha256": per_arm})
    model = Path(model_path)
    counts = {arm: sum(message is not None for message in values) for arm, values in messages.items()}
    if counts != {"predicted_graph__with_premise": 122, "predicted_graph__no_premise": 122, "gold_graph__with_premise": 128, "gold_graph__no_premise": 128}:
        raise RuntimeError("unexpected factorial arm coverage")
    manifest = {
        "protocol_version": PROTOCOL, "status": "FROZEN_BEFORE_TURN2_OUTCOMES", "turn1_called": False,
        "source": {"results": str(source_results), "results_sha256": base.sha256(source_results), "plan": str(source_plan), "plan_sha256": base.sha256(source_plan), "validation": str(source_validation), "validation_sha256": base.sha256(source_validation), "validation_outcome_evidence": True},
        "dataset_sha256": base.sha256(dataset), "oracle_sha256": base.sha256(oracle), "ordered_ids": ids, "ordered_ids_sha256": base.digest(ids), "n": 128,
        "selected": selected, "arms": {"graph": list(GRAPHS), "premise": list(PREMISES), "counts": counts, "total_first_round_prompts": sum(counts.values()), "missing_predicted_graph_policy": "fail_closed_no_prompt_no_repair"},
        "model": {"path": str(model), "revision": model_revision, "config_sha256": base.sha256(model / "config.json") if (model / "config.json").is_file() else None, "weight_index_sha256": base.sha256(model / "model.safetensors.index.json") if (model / "model.safetensors.index.json").is_file() else None},
        "decoder": decoder, "runtime_fingerprint": runtime_fingerprint, "retry_policy": "each available Turn-2 arm retries only its own unparsed answer once; no graph/premise prompt repair", "render_message_sha256": base.digest(messages),
    }
    return manifest, messages


def materialize_shard(manifest: dict[str, Any], messages: dict[str, list[list[dict[str, Any]]]], shard_index: int, num_shards: int) -> tuple[dict[str, Any], dict[str, list[list[dict[str, Any]]]]]:
    """Select a deterministic contiguous 64-item shard; no arm may move shards."""
    if num_shards != 2 or shard_index not in (0, 1) or manifest["n"] != 128:
        raise RuntimeError("the frozen factorial is exactly two shards over 128 IDs")
    width = 64
    start, stop = shard_index * width, (shard_index + 1) * width
    value = json.loads(json.dumps(manifest))
    global_ids = value["ordered_ids"]
    value["global_ordered_ids"] = global_ids
    value["global_ordered_ids_sha256"] = value["ordered_ids_sha256"]
    value["ordered_ids"] = global_ids[start:stop]
    value["ordered_ids_sha256"] = base.digest(value["ordered_ids"])
    value["selected"] = value["selected"][start:stop]
    value["n"] = width
    value["shard"] = {"num_shards": 2, "shard_index": shard_index, "assignment": "contiguous_ordered_id_slice", "start": start, "stop_exclusive": stop, "all_four_arms_per_item_same_h100": True}
    value["arms"]["counts"] = {arm: sum(item is not None for item in messages[arm][start:stop]) for arm in ARMS}
    value["arms"]["total_first_round_prompts"] = sum(value["arms"]["counts"].values())
    return value, {arm: values[start:stop] for arm, values in messages.items()}


def chat(pipe: Any, messages: list[list[dict[str, Any]]], params: Any, batch_size: int, timings: list[dict[str, Any]], phase: str) -> list[str]:
    output: list[str] = []
    for start in range(0, len(messages), batch_size):
        started = time.monotonic()
        response = pipe.llm.chat(messages[start:start + batch_size], sampling_params=params)
        timings.append({"phase": phase, "start": start, "n": len(response), "elapsed_s": time.monotonic() - started})
        output.extend(item.outputs[0].text for item in response)
    return output


def _accuracy(labels: list[int], answers: list[int | None]) -> float:
    return base.metric(labels, answers)["accuracy_all_records"]


def report(labels: list[int], available: list[bool], answers: dict[str, list[int | None]], attempts: dict[str, list[int]]) -> dict[str, Any]:
    paired = [i for i, value in enumerate(available) if value]
    metrics = {arm: base.metric(labels, answers[arm]) for arm in ARMS}
    graph_delta = {}
    premise_delta = {}
    for premise in PREMISES:
        pred, gold = f"predicted_graph__{premise}", f"gold_graph__{premise}"
        ys = [labels[i] for i in paired]
        graph_delta[premise] = {"n": len(paired), "accuracy_delta_gold_minus_predicted": _accuracy(ys, [answers[gold][i] for i in paired]) - _accuracy(ys, [answers[pred][i] for i in paired]), "transitions": base.transitions(ys, [answers[pred][i] for i in paired], [answers[gold][i] for i in paired])}
    for graph in GRAPHS:
        with_arm, no_arm = f"{graph}__with_premise", f"{graph}__no_premise"
        ix = list(range(len(labels))) if graph == "gold_graph" else paired
        ys = [labels[i] for i in ix]
        premise_delta[graph] = {"n": len(ix), "accuracy_delta_with_minus_no": _accuracy(ys, [answers[with_arm][i] for i in ix]) - _accuracy(ys, [answers[no_arm][i] for i in ix]), "transitions": base.transitions(ys, [answers[no_arm][i] for i in ix], [answers[with_arm][i] for i in ix])}
    ix = paired
    ys = [labels[i] for i in ix]
    interaction = (_accuracy(ys, [answers["gold_graph__with_premise"][i] for i in ix]) - _accuracy(ys, [answers["gold_graph__no_premise"][i] for i in ix])) - (_accuracy(ys, [answers["predicted_graph__with_premise"][i] for i in ix]) - _accuracy(ys, [answers["predicted_graph__no_premise"][i] for i in ix]))
    complete = all(answer in (0, 1) for arm in ARMS for answer in answers[arm] if answer is not None) and all(answers[arm][i] in (0, 1) for arm in ARMS for i in range(len(labels)) if arm.startswith("gold_graph") or available[i])
    return {"status": "COMPLETE" if complete else "INCOMPLETE", "turn1_called": False, "ordered_ids_exact_frozen_match": True, "metrics_all_records_fail_closed": metrics, "paired_graph_deltas": graph_delta, "premise_deltas": premise_delta, "interaction": {"n_paired": len(paired), "accuracy_difference_in_differences": interaction, "definition": "(gold_with-gold_no)-(predicted_with-predicted_no), paired predicted-available records only"}, "parse_complete": {arm: all(answers[arm][i] in (0, 1) for i in range(len(labels)) if arm.startswith("gold_graph") or available[i]) for arm in ARMS}, "attempts": {arm: {"total": sum(attempts[arm]), "retried_records": sum(value == 2 for value in attempts[arm])} for arm in ARMS}}


def run_local(manifest: dict[str, Any], messages: dict[str, list[list[dict[str, Any]]]], out: Path, args: argparse.Namespace, pipe: Any = None) -> dict[str, Any]:
    model = Path(args.model_path)
    if not model.is_dir() or not (model / "config.json").is_file() or not (model / "model.safetensors.index.json").is_file() or not model.name.endswith(args.model_revision):
        raise RuntimeError("pinned model directory/config/index/revision required")
    if base.sha256(model / "config.json") != MODEL_CONFIG_SHA256 or base.sha256(model / "model.safetensors.index.json") != MODEL_WEIGHT_INDEX_SHA256:
        raise RuntimeError("pinned model config/weight-index hash mismatch")
    if pipe is None:
        from src.config import ExperimentConfig, ModelConfig
        from src.pipeline import Pipeline
        config = ExperimentConfig(model=ModelConfig(model_id=str(model), tensor_parallel_size=args.tp, gpu_memory_utilization=.88, max_model_len=32768, temperature=.6, top_p=.95, top_k=0, min_p=0, trust_remote_code=True, language_model_only=True), dataset_path=args.dataset, method="structured_enhanced", constrained_decoding=False, output_dir=str(out), name="seed62_turn2_factorial", max_tokens_answer=16384, batch_size=args.batch_size, seed=args.seed)
        pipe = Pipeline(config); params = pipe._make_params(config.max_tokens_answer)
    else:
        params = pipe._make_params(16384)
    timings: list[dict[str, Any]] = []
    available = [item["predicted_available"] for item in manifest["selected"]]
    n = len(available)
    answers: dict[str, list[int | None]] = {arm: [None] * n for arm in ARMS}
    raws: dict[str, list[str | None]] = {arm: [None] * n for arm in ARMS}
    attempts: dict[str, list[int]] = {arm: [0 if arm.startswith("predicted_graph") and not available[i] else 1 for i in range(n)] for arm in ARMS}
    for arm in ARMS:
        indices = [i for i, item in enumerate(messages[arm]) if item is not None]
        rendered = chat(pipe, [messages[arm][i] for i in indices], params, args.batch_size, timings, arm)
        for index, raw in zip(indices, rendered):
            raws[arm][index], answers[arm][index] = raw, base.extract_answer(raw)
        retry = [i for i in indices if answers[arm][i] is None]
        if retry:
            replay = chat(pipe, [messages[arm][i] for i in retry], params, args.batch_size, timings, f"retry__{arm}")
            for index, raw in zip(retry, replay):
                raws[arm][index], answers[arm][index], attempts[arm][index] = raw, base.extract_answer(raw), 2
    records = []
    for i, selected in enumerate(manifest["selected"]):
        records.append({"idx": selected["idx"], "label": selected["label"], "predicted_graph_prompt_available": available[i], "message_sha256": selected["message_sha256"], "answers": {arm: answers[arm][i] for arm in ARMS}, "raw": {arm: raws[arm][i] for arm in ARMS}, "attempts": {arm: attempts[arm][i] for arm in ARMS}})
    summary = report([item["label"] for item in manifest["selected"]], available, answers, attempts)
    summary["timings"] = timings
    base.write(out / "results.json", {"records": records})
    base.write(out / "summary.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    for option in ("source-results", "source-plan", "source-validation", "out", "model-path", "model-revision", "expected-source-sha256", "expected-plan-sha256", "expected-source-validation-sha256"):
        parser.add_argument("--" + option, required=True)
    parser.add_argument("--dataset", default=str(ROOT / "datasets/corr2cause/test.csv")); parser.add_argument("--oracle", default=str(ROOT / "analysis/oracle_cpdag_id.json")); parser.add_argument("--seed", type=int, default=62); parser.add_argument("--batch-size", type=int, default=4); parser.add_argument("--tp", type=int, default=1); parser.add_argument("--shard-index", type=int, required=True); parser.add_argument("--num-shards", type=int, default=2); parser.add_argument("--runtime-fingerprint", required=True); parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args(); out = Path(args.out)
    if args.seed != 62 or args.tp != 1:
        raise RuntimeError("this frozen H100 factorial requires seed62 and TP=1")
    if out.exists() and any(out.iterdir()):
        raise RuntimeError("output directory must be empty")
    decoder = {"seed": 62, "batch_size": args.batch_size, "tensor_parallel_size": 1, "temperature": .6, "top_p": .95, "top_k": 0, "min_p": 0, "max_tokens_answer": 16384}
    manifest, messages = preflight(args.source_results, args.source_plan, args.dataset, args.oracle, expected_source_sha256=args.expected_source_sha256, expected_plan_sha256=args.expected_plan_sha256, expected_source_validation_sha256=args.expected_source_validation_sha256, source_validation=args.source_validation, model_path=args.model_path, model_revision=args.model_revision, decoder=decoder, runtime_fingerprint=args.runtime_fingerprint)
    manifest, messages = materialize_shard(manifest, messages, args.shard_index, args.num_shards)
    base.write(out / "frozen_manifest.json", manifest)
    if args.prepare_only:
        print(json.dumps({"status": "PREPARED_ONLY", "arms": manifest["arms"]["counts"]}, sort_keys=True)); return 0
    summary = run_local(manifest, messages, out, args); print(json.dumps({"status": summary["status"], "n": manifest["n"], "shard_index": args.shard_index}, sort_keys=True)); return 0


if __name__ == "__main__":
    raise SystemExit(main())
