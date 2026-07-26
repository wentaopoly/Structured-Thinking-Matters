#!/usr/bin/env python3
"""Matched Turn-2-only repair over frozen materialized predicted/gold graphs."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def digest(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def write(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n")
    tmp.replace(path)


def extract_answer(text: str) -> int | None:
    clean = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)
    hits = list(re.finditer(r"Answer:\s*(Yes|No)\b", clean, re.I))
    return (1 if hits[-1].group(1).lower() == "yes" else 0) if hits else None


def metric(labels: list[int], preds: list[int | None]) -> dict[str, Any]:
    parsed = [p in (0, 1) for p in preds]
    tn = sum(y == 0 and p == 0 for y, p in zip(labels, preds))
    fp = sum(y == 0 and p != 0 for y, p in zip(labels, preds))
    fn = sum(y == 1 and p != 1 for y, p in zip(labels, preds))
    tp = sum(y == 1 and p == 1 for y, p in zip(labels, preds))
    n, n_parsed = len(labels), sum(parsed)
    div = lambda a, b: a / b if b else 0.0
    p1, r1 = div(tp, tp + fp), div(tp, tp + fn)
    p0, r0 = div(tn, tn + fn), div(tn, tn + fp)
    f1 = div(2 * p1 * r1, p1 + r1)
    f0 = div(2 * p0 * r0, p0 + r0)
    return {
        "n_total": n, "n_parsed": n_parsed, "parse_failures": n - n_parsed,
        "accuracy_all_records": div(tp + tn, n),
        "accuracy_parsed_only": div(sum(y == p for y, p in zip(labels, preds) if p in (0, 1)), n_parsed),
        "macro_f1": (f0 + f1) / 2, "yes_precision": p1, "yes_recall": r1,
        "yes_f1": f1, "no_f1": f0, "true_yes_prevalence": div(sum(labels), n),
        "predicted_yes_prevalence_all_records": div(sum(p == 1 for p in preds), n),
        "predicted_yes_prevalence_parsed": div(sum(p == 1 for p in preds), n_parsed),
        "confusion": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
    }


def transitions(labels: list[int], pred: list[int | None], gold: list[int | None]) -> dict[str, int]:
    p_ok = [p == y for y, p in zip(labels, pred)]
    g_ok = [g == y for y, g in zip(labels, gold)]
    return {
        "rescued_by_gold": sum(not p and g for p, g in zip(p_ok, g_ok)),
        "degraded_by_gold": sum(p and not g for p, g in zip(p_ok, g_ok)),
        "both_correct": sum(p and g for p, g in zip(p_ok, g_ok)),
        "both_wrong_or_unparsed": sum(not p and not g for p, g in zip(p_ok, g_ok)),
    }


def self_test() -> None:
    assert extract_answer("<think>x</think>Answer: Yes") == 1
    assert extract_answer("Answer: No") == 0
    assert extract_answer("none") is None
    m = metric([1, 0, 1, 0], [None, None, 1, 0])
    assert m["confusion"] == {"tn": 1, "fp": 1, "fn": 1, "tp": 1}
    assert m["macro_f1"] == 0.5
    assert transitions([1, 0, 1, 0], [0, 0, 1, None], [1, 1, 1, None]) == {
        "rescued_by_gold": 1, "degraded_by_gold": 1,
        "both_correct": 1, "both_wrong_or_unparsed": 1,
    }


def build_turn2(pipeline: Any, text: str, graph: dict, task_id: int) -> list[dict]:
    from src.pipeline import (
        SYSTEM_STRUCTURED_V2, _make_turn2_user, _split_question,
        analysis_to_dot, make_tool_result_v2,
    )
    premise, hypothesis = _split_question(text)
    tc_id = f"call{task_id:05d}"
    return [
        {"role": "system", "content": SYSTEM_STRUCTURED_V2},
        {"role": "user", "content": _make_turn2_user(premise, hypothesis, "none")},
        {"role": "assistant", "content": None, "tool_calls": [{
            "id": tc_id, "type": "function",
            "function": {"name": "CausalAnalysis", "arguments": json.dumps(graph)},
        }]},
        {"role": "tool", "name": "CausalAnalysis", "tool_call_id": tc_id,
         "content": make_tool_result_v2(graph, analysis_to_dot(graph))},
    ]


def chat_chunks(pipeline: Any, messages: list[list[dict]], params: Any, *,
                chunk: int, timings: list[dict], phase: str) -> list[str]:
    out: list[str] = []
    for start in range(0, len(messages), chunk):
        batch = messages[start:start + chunk]
        t0 = time.monotonic()
        ans = pipeline.llm.chat(batch, sampling_params=params)
        elapsed = time.monotonic() - t0
        timings.append({"phase": phase, "start": start, "n": len(batch),
                        "elapsed_s": elapsed, "per_item_s": elapsed / len(batch)})
        out.extend(x.outputs[0].text for x in ans)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--source-results")
    ap.add_argument("--source-plan")
    ap.add_argument("--expected-source-sha256")
    ap.add_argument("--dataset", default=str(ROOT / "datasets/corr2cause/test.csv"))
    ap.add_argument("--oracle", default=str(ROOT / "analysis/oracle_cpdag_id.json"))
    ap.add_argument("--model-revision", default="fc05daec18b0a78c049392ed2e771dde82bdf654")
    ap.add_argument("--model-path")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--batch-size", type=int, default=4)
    ap.add_argument("--tp", type=int, default=2)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    self_test()
    if args.self_test:
        print("self_test=passed")
        return 0
    for name in ("out", "source_results", "source_plan", "expected_source_sha256", "model_path"):
        if not getattr(args, name):
            ap.error(f"--{name.replace('_', '-')} is required")

    out = Path(args.out).resolve()
    source_results = Path(args.source_results).resolve()
    source_plan_path = Path(args.source_plan).resolve()
    data_path, oracle_path = Path(args.dataset).resolve(), Path(args.oracle).resolve()
    model_path = Path(args.model_path).resolve()
    if sha256(source_results) != args.expected_source_sha256:
        raise RuntimeError("source results hash mismatch")
    if (not model_path.is_dir() or "qwen" not in model_path.name.lower()
            or not model_path.name.endswith(args.model_revision)):
        raise RuntimeError("model-path is not the pinned local Qwen revision")
    config_path, index_path = model_path / "config.json", model_path / "model.safetensors.index.json"
    if not config_path.is_file() or not index_path.is_file():
        raise RuntimeError("pinned model view missing config or weight index")

    rows = list(csv.DictReader(data_path.open()))
    oracle = json.loads(oracle_path.read_text())
    source_plan = json.loads(source_plan_path.read_text())
    source = json.loads(source_results.read_text())["records"]
    ids = [r["idx"] for r in source]
    expected_ids = source_plan["tier_ids"]["64"]
    if ids != expected_ids or len(ids) != len(set(ids)) or len(ids) != 64:
        raise RuntimeError("source IDs are not the exact frozen 64 tier")
    if source_plan["dataset_sha256"] != sha256(data_path) or source_plan["oracle_sha256"] != sha256(oracle_path):
        raise RuntimeError("source dataset/oracle provenance mismatch")

    from src.schema import validate_analysis
    predicted = [r.get("predicted_graph_raw_parsed") for r in source]
    available = [g is not None and validate_analysis(g) for g in predicted]
    if sum(available) != 61:
        raise RuntimeError(f"expected 61 schema-valid materialized predicted graphs, observed {sum(available)}")
    for r in source:
        if r["gold_graph"] != oracle[r["idx"]]:
            raise RuntimeError("source gold graph no longer matches frozen oracle")
        if r["label"] != int(float(rows[r["idx"]]["label"])):
            raise RuntimeError("source label no longer matches frozen dataset")

    frozen = {
        "status": "FROZEN_BEFORE_REPAIR_MODEL_OUTCOMES", "created_utc": now(),
        "source_results": str(source_results), "source_results_sha256": sha256(source_results),
        "source_plan_sha256": sha256(source_plan_path), "dataset_sha256": sha256(data_path),
        "oracle_sha256": sha256(oracle_path), "ids": ids, "ids_sha256": digest(ids),
        "n": 64, "predicted_graph_prompt_available": sum(available),
        "materialized_graphs_sha256": digest([
            {"idx": r["idx"], "predicted": p, "gold": r["gold_graph"]}
            for r, p in zip(source, predicted)
        ]),
        "decoder": {
            "seed": args.seed, "temperature": 0.6, "top_p": 0.95,
            "top_k": 0, "min_p": 0, "max_tokens_answer": 16384,
            "batch_size": args.batch_size, "tensor_parallel_size": args.tp,
            "model_revision": args.model_revision, "model_path": str(model_path),
            "model_config_sha256": sha256(config_path),
            "model_weight_index_sha256": sha256(index_path),
        },
        "pairing": "Same model instance, question, decoder, and Turn-2 messages; only materialized graph differs.",
        "retry_policy": "When both prompts exist and either parse misses, replay both once. With no predicted prompt, retry gold only if gold itself is unparsed.",
    }
    frozen_path = out / "frozen_plan.json"
    if frozen_path.exists():
        prior = json.loads(frozen_path.read_text())
        if any(prior.get(k) != frozen.get(k) for k in frozen if k != "created_utc"):
            raise RuntimeError("repair frozen plan mismatch")
    else:
        write(frozen_path, frozen)

    isolated = Path(os.environ.get("REBUTTAL_UV_ENV", "/tmp/rebuttal-qwen35-vllm0191-py311")) / "bin/python"
    if os.environ.get("GOLD_TURN2_REPAIR_ACTIVE") != "1":
        if not isolated.exists():
            raise RuntimeError("isolated runtime unavailable")
        env = os.environ.copy()
        env["GOLD_TURN2_REPAIR_ACTIVE"] = "1"
        env["PYTHONPATH"] = str(ROOT)
        os.execve(str(isolated), [str(isolated), str(Path(__file__).resolve()), *sys.argv[1:]], env)

    from src.config import ExperimentConfig, ModelConfig
    from src.pipeline import Pipeline
    cfg = ExperimentConfig(
        model=ModelConfig(
            model_id=str(model_path), tensor_parallel_size=args.tp,
            gpu_memory_utilization=.88, max_model_len=32768,
            download_dir=os.environ.get("QWEN_DOWNLOAD_DIR", "/tmp/qwen35-hf-cache"),
            temperature=.6, top_p=.95, top_k=0, min_p=0,
            trust_remote_code=True, language_model_only=True,
        ),
        dataset_path=str(data_path), method="structured_enhanced",
        constrained_decoding=False, output_dir=str(out), name="scratch",
        max_tokens_answer=16384, batch_size=args.batch_size, seed=args.seed,
    )
    started = time.monotonic()
    pipe = Pipeline(cfg)
    params = pipe._make_params(cfg.max_tokens_answer)
    pred_messages = [
        build_turn2(pipe, rows[r["idx"]]["input"], g, j)
        for j, (r, g, ok) in enumerate(zip(source, predicted, available)) if ok
    ]
    pred_positions = [j for j, ok in enumerate(available) if ok]
    gold_messages = [
        build_turn2(pipe, rows[r["idx"]]["input"], r["gold_graph"], j)
        for j, r in enumerate(source)
    ]
    timings: list[dict] = []
    raw_pred = chat_chunks(pipe, pred_messages, params, chunk=args.batch_size,
                           timings=timings, phase="turn2_predicted")
    raw_gold = chat_chunks(pipe, gold_messages, params, chunk=args.batch_size,
                           timings=timings, phase="turn2_gold")
    pred_answers: list[int | None] = [None] * len(source)
    for j, raw in zip(pred_positions, raw_pred):
        pred_answers[j] = extract_answer(raw)
    gold_answers = [extract_answer(x) for x in raw_gold]
    pred_attempts = [1 if ok else 0 for ok in available]
    gold_attempts = [1] * len(source)

    paired_retry = [
        j for j, ok in enumerate(available)
        if ok and (pred_answers[j] is None or gold_answers[j] is None)
    ]
    if paired_retry:
        pmsg = [build_turn2(pipe, rows[source[j]["idx"]]["input"], predicted[j], j) for j in paired_retry]
        gmsg = [gold_messages[j] for j in paired_retry]
        pr = chat_chunks(pipe, pmsg, params, chunk=args.batch_size, timings=timings, phase="retry_predicted_paired")
        gr = chat_chunks(pipe, gmsg, params, chunk=args.batch_size, timings=timings, phase="retry_gold_paired")
        for j, raw in zip(paired_retry, pr):
            pred_attempts[j] = 2
            pred_answers[j] = extract_answer(raw)
        for j, raw in zip(paired_retry, gr):
            gold_attempts[j] = 2
            gold_answers[j] = extract_answer(raw)
    gold_only_retry = [j for j, ok in enumerate(available) if not ok and gold_answers[j] is None]
    if gold_only_retry:
        gmsg = [gold_messages[j] for j in gold_only_retry]
        gr = chat_chunks(pipe, gmsg, params, chunk=args.batch_size, timings=timings, phase="retry_gold_without_predicted_prompt")
        for j, raw in zip(gold_only_retry, gr):
            gold_attempts[j] = 2
            gold_answers[j] = extract_answer(raw)

    records = []
    for j, r in enumerate(source):
        records.append({
            "idx": r["idx"], "label": r["label"],
            "predicted_graph_prompt_available": available[j],
            "predicted_graph_answer": pred_answers[j], "gold_graph_answer": gold_answers[j],
            "predicted_turn2_attempts": pred_attempts[j], "gold_turn2_attempts": gold_attempts[j],
        })
    if [r["idx"] for r in records] != expected_ids:
        raise RuntimeError("repair record IDs changed")
    labels = [r["label"] for r in records]
    pred = [r["predicted_graph_answer"] for r in records]
    gold = [r["gold_graph_answer"] for r in records]
    complete = (
        all(g in (0, 1) for g in gold)
        and all((not ok) or p in (0, 1) for ok, p in zip(available, pred))
    )
    result = {"records": records}
    summary = {
        "status": "COMPLETE_PILOT" if complete else "INCOMPLETE",
        "n": len(records), "ordered_ids_exact_frozen_match": True,
        "predicted_graph_prompt_available": sum(available),
        "gold_parse_complete": all(g in (0, 1) for g in gold),
        "predicted_parse_complete_where_prompt_existed": all(
            (not ok) or p in (0, 1) for ok, p in zip(available, pred)
        ),
        "metrics": {"predicted_graph": metric(labels, pred), "gold_graph": metric(labels, gold)},
        "transitions": transitions(labels, pred, gold),
        "timings": timings, "elapsed_s_including_model_load": time.monotonic() - started,
        "note": "Matched materialized Turn-2 repair; descriptive only. Missing upstream predicted graphs fail closed.",
    }
    write(out / "results.json", result)
    write(out / "summary.json", summary)
    print(json.dumps({"status": summary["status"], "n": len(records), "out": str(out)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
