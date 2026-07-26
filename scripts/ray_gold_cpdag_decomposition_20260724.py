#!/usr/bin/env python3
"""Matched, descriptive gold-CPDAG decomposition pilot on one GPU.

The pilot constructs a predicted CPDAG once, then sends two Turn-2 batches to
the *same loaded vLLM instance*.  Every message component is identical between
the predicted and oracle arms except the JSON CPDAG/tool-result content.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import statistics
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

ARMS = ("predicted_graph", "gold_graph")
SELECTION_SEED = 20260724
TIER_CANDIDATES = (128, 96, 64)


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def digest(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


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
    tn = sum(y == 0 and p == 0 for y, p in zip(labels, preds)); fp = sum(y == 0 and p != 0 for y, p in zip(labels, preds))
    fn = sum(y == 1 and p != 1 for y, p in zip(labels, preds)); tp = sum(y == 1 and p == 1 for y, p in zip(labels, preds))
    n = len(labels); n_parsed = sum(parsed); div = lambda x, y: x / y if y else 0.0
    p1, r1 = div(tp, tp + fp), div(tp, tp + fn); p0, r0 = div(tn, tn + fn), div(tn, tn + fp)
    f1, f0 = div(2 * p1 * r1, p1 + r1), div(2 * p0 * r0, p0 + r0)
    return {"n_total": n, "n_parsed": n_parsed, "parse_failures": n - n_parsed,
            "accuracy_all_records": div(tp + tn, n),
            "accuracy_parsed_only": div(sum(y == p for y, p in zip(labels, preds) if p in (0, 1)), n_parsed),
            "macro_f1": (f0 + f1) / 2,
            "yes_precision": p1, "yes_recall": r1, "yes_f1": f1, "yes_prevalence": div(sum(labels), n),
            "confusion": {"tn": tn, "fp": fp, "fn": fn, "tp": tp}}


def stratified_ids(rows: list[dict[str, str]], tier: int) -> list[int]:
    groups: dict[tuple[int, int], list[int]] = defaultdict(list)
    for i, row in enumerate(rows):
        groups[(int(row["num_variables"]), int(float(row["label"])))].append(i)
    for key, xs in groups.items():
        xs.sort(key=lambda i: hashlib.sha256(f"{SELECTION_SEED}:{key}:{i}".encode()).hexdigest())
    order = sorted(groups)
    out: list[int] = []; position = Counter()
    while len(out) < tier:
        progressed = False
        for key in order:
            pos = position[key]
            if pos < len(groups[key]) and len(out) < tier:
                out.append(groups[key][pos]); position[key] += 1; progressed = True
        if not progressed:
            break
    return out


def semantic_sets(g: dict[str, Any]) -> tuple[tuple, list[str]]:
    required = {"variables", "skeleton", "non_adjacent", "v_structures", "directed", "undirected"}
    err: list[str] = []
    if set(g) != required or not all(isinstance(g.get(k), list) for k in required):
        return (), ["schema"]
    vars_ = tuple(g["variables"])
    if vars_ != tuple(sorted(set(vars_))) or any(not re.fullmatch(r"[A-F]", v) for v in vars_): err.append("variables")
    def und(items: list[str], field: str) -> set[tuple[str, str]]:
        out = set()
        for x in items:
            m = re.fullmatch(r"([A-F])-([A-F])", x)
            if not m: err.append("bad_" + field); continue
            a, b = m.groups(); out.add(tuple(sorted((a, b))))
        if len(out) != len(items): err.append("duplicate_or_bad_" + field)
        return out
    skel, undir = und(g["skeleton"], "skeleton"), und(g["undirected"], "undirected")
    nonadj = set()
    for x in g["non_adjacent"]:
        m = re.fullmatch(r"([A-F])-([A-F])(?:\|([A-F,]*))?", x)
        if not m: err.append("bad_non_adjacent"); continue
        a, b, raw_sep = m.groups()
        compact_sep = (raw_sep or "").replace(",", "")
        sep = tuple(sorted(set(compact_sep)))
        if len(sep) != len(compact_sep): err.append("duplicate_separator_variable")
        a, b = sorted((a, b))
        nonadj.add((a, b, sep))
    if len(nonadj) != len(g["non_adjacent"]): err.append("duplicate_or_bad_non_adjacent")
    directed = set()
    for x in g["directed"]:
        m = re.fullmatch(r"([A-F])->([A-F])", x)
        if not m: err.append("bad_directed"); continue
        directed.add(m.groups())
    if len(directed) != len(g["directed"]): err.append("duplicate_or_bad_directed")
    vs = set()
    for x in g["v_structures"]:
        m = re.fullmatch(r"([A-F])->([A-F])<-([A-F])", x)
        if not m: err.append("bad_vstruct"); continue
        a, c, b = m.groups(); vs.add((min(a, b), c, max(a, b)))
    if len(vs) != len(g["v_structures"]): err.append("duplicate_or_bad_vstruct")
    vset = set(vars_)
    if any(a not in vset or b not in vset or a == b for a, b in skel | undir | {tuple(sorted(x)) for x in directed}): err.append("endpoints")
    if any(a not in vset or b not in vset or a == b or any(s not in vset or s in (a, b) for s in sep)
           for a, b, sep in nonadj): err.append("non_adjacent_endpoints_or_separator")
    if skel != (undir | {tuple(sorted(x)) for x in directed}) or undir & {tuple(sorted(x)) for x in directed}: err.append("edge_partition")
    all_pairs = {(a, b) for i, a in enumerate(vars_) for b in vars_[i + 1:]}
    nonadj_pairs = {(a, b) for a, b, _ in nonadj}
    if len(nonadj_pairs) != len(nonadj): err.append("multiple_separating_sets_for_pair")
    if nonadj_pairs != all_pairs - skel: err.append("non_adjacent_partition")
    for a, c, b in vs:
        if any(x not in vset for x in (a, b, c)) or len({a, b, c}) != 3:
            err.append("vstruct_endpoints")
        if tuple(sorted((a, b))) in skel or tuple(sorted((a, c))) not in skel or tuple(sorted((b, c))) not in skel:
            err.append("vstruct_skeleton")
        if (a, c) not in directed or (b, c) not in directed:
            err.append("vstruct_orientation")
    children = {v: set() for v in vars_}
    for a, b in directed:
        if a in children: children[a].add(b)
    visiting, visited = set(), set()
    def has_cycle(v: str) -> bool:
        if v in visiting: return True
        if v in visited: return False
        visiting.add(v)
        if any(has_cycle(w) for w in children.get(v, ())): return True
        visiting.remove(v); visited.add(v)
        return False
    if any(has_cycle(v) for v in vars_ if v not in visited): err.append("directed_cycle")
    return (vars_, frozenset(skel), frozenset(nonadj), frozenset(directed), frozenset(undir), frozenset(vs)), sorted(set(err))


def build_turn2(pipeline: Any, text: str, graph: dict, task_id: int) -> list[dict]:
    from src.pipeline import SYSTEM_STRUCTURED_V2, _make_turn2_user, analysis_to_dot, make_tool_result_v2, _split_question
    premise, hypothesis = _split_question(text)
    tc_id = f"call{task_id:05d}"
    return [
        {"role": "system", "content": SYSTEM_STRUCTURED_V2},
        {"role": "user", "content": _make_turn2_user(premise, hypothesis, "none")},
        {"role": "assistant", "content": None, "tool_calls": [{"id": tc_id, "type": "function", "function": {"name": "CausalAnalysis", "arguments": json.dumps(graph)}}]},
        {"role": "tool", "name": "CausalAnalysis", "tool_call_id": tc_id, "content": make_tool_result_v2(graph, analysis_to_dot(graph))},
    ]


def chat_chunks(pipeline: Any, messages: list[list[dict]], params: Any, *, tools: list[dict] | None, chunk: int, timings: list[dict], phase: str) -> list[str]:
    out: list[str] = []
    kwargs = pipeline._chat_kwargs(tools) if tools is not None else {}
    for start in range(0, len(messages), chunk):
        batch = messages[start:start + chunk]; t0 = time.monotonic()
        ans = pipeline.llm.chat(batch, sampling_params=params, **kwargs)
        elapsed = time.monotonic() - t0
        timings.append({"phase": phase, "start": start, "n": len(batch), "elapsed_s": elapsed, "per_item_s": elapsed / len(batch)})
        out.extend(x.outputs[0].text for x in ans)
    return out


def execute(ids: list[int], *, rows: list[dict[str, str]], oracle: list[dict], run_dir: Path, phase: str, config: Any, pipeline: Any, chunk: int) -> tuple[list[dict], list[dict]]:
    from src.pipeline import SYSTEM_STRUCTURED_V2, TOOLS_ANALYSIS, _split_question, make_user_prompt, parse_analysis_from_output, validate_analysis
    timings: list[dict] = []
    turn1 = []
    for i in ids:
        premise, hyp = _split_question(rows[i]["input"])
        turn1.append([{ "role": "system", "content": SYSTEM_STRUCTURED_V2}, {"role": "user", "content": make_user_prompt(premise, hyp)}])
    raw1 = chat_chunks(pipeline, turn1, pipeline._make_params(config.max_tokens_kg, use_kg_regex=True), tools=TOOLS_ANALYSIS, chunk=chunk, timings=timings, phase=phase + ":turn1")
    predicted, parsed_turn1, pred_errors = [], [], []
    for i, raw in zip(ids, raw1):
        g = parse_analysis_from_output(raw); ok = g is not None and validate_analysis(g)
        sem, err = semantic_sets(g) if ok else ((), ["pipeline_parse_or_validation"])
        gold_sem, gold_err = semantic_sets(oracle[i])
        if gold_err: raise RuntimeError(f"validated oracle became invalid at {i}: {gold_err}")
        parsed_turn1.append(g)
        predicted.append(g if ok and not err else None)
        pred_errors.append({"idx": i, "well_formed": bool(ok and not err), "errors": err, "exact_graph_equals_gold": bool(ok and not err and sem == gold_sem)})
    # Invalid predicted graphs are retained as missing, never silently replaced.
    pred_messages = [build_turn2(pipeline, rows[i]["input"], g, j) for j, (i, g) in enumerate(zip(ids, predicted)) if g is not None]
    pred_pos = [j for j, g in enumerate(predicted) if g is not None]
    gold_messages = [build_turn2(pipeline, rows[i]["input"], oracle[i], j) for j, i in enumerate(ids)]
    raw_pred = chat_chunks(pipeline, pred_messages, pipeline._make_params(config.max_tokens_answer), tools=None, chunk=chunk, timings=timings, phase=phase + ":turn2_predicted") if pred_messages else []
    raw_gold = chat_chunks(pipeline, gold_messages, pipeline._make_params(config.max_tokens_answer), tools=None, chunk=chunk, timings=timings, phase=phase + ":turn2_gold")
    pred_answers: list[int | None] = [None] * len(ids)
    for j, raw in zip(pred_pos, raw_pred): pred_answers[j] = extract_answer(raw)
    gold_answers = [extract_answer(x) for x in raw_gold]
    # Symmetric one-pass retry applies only when both Turn-2 prompts exist.
    # An upstream Turn-1 construction failure must not resample an already
    # parsed gold answer. A missing gold answer in that case gets its own retry.
    paired_retry = [j for j, (p, g) in enumerate(zip(pred_answers, gold_answers))
                    if predicted[j] is not None and (p is None or g is None)]
    gold_only_retry = [j for j, g in enumerate(gold_answers)
                       if predicted[j] is None and g is None]
    predicted_attempts = [1 if g is not None else 0 for g in predicted]
    gold_attempts = [1] * len(ids)
    if paired_retry:
        retry_gold = [gold_messages[j] for j in paired_retry]
        retry_pred = [build_turn2(pipeline, rows[ids[j]]["input"], predicted[j], j) for j in paired_retry]
        retry_gold_raw = chat_chunks(pipeline, retry_gold, pipeline._make_params(config.max_tokens_answer), tools=None, chunk=chunk, timings=timings, phase=phase + ":retry_gold_paired")
        retry_pred_raw = chat_chunks(pipeline, retry_pred, pipeline._make_params(config.max_tokens_answer), tools=None, chunk=chunk, timings=timings, phase=phase + ":retry_predicted_paired")
        for j, raw in zip(paired_retry, retry_gold_raw):
            gold_attempts[j] = 2; gold_answers[j] = extract_answer(raw)
        for j, raw in zip(paired_retry, retry_pred_raw):
            predicted_attempts[j] = 2; pred_answers[j] = extract_answer(raw)
    if gold_only_retry:
        retry_gold = [gold_messages[j] for j in gold_only_retry]
        retry_gold_raw = chat_chunks(pipeline, retry_gold, pipeline._make_params(config.max_tokens_answer), tools=None, chunk=chunk, timings=timings, phase=phase + ":retry_gold_without_predicted_graph")
        for j, raw in zip(gold_only_retry, retry_gold_raw):
            gold_attempts[j] = 2; gold_answers[j] = extract_answer(raw)
    records = []
    for j, i in enumerate(ids):
        y = int(float(rows[i]["label"])); construction = not pred_errors[j]["well_formed"] or not pred_errors[j]["exact_graph_equals_gold"]
        records.append({"idx": i, "label": y, "predicted_graph_raw_parsed": parsed_turn1[j],
                        "predicted_graph": predicted[j], "gold_graph": oracle[i],
                        "predicted_graph_answer": pred_answers[j], "gold_graph_answer": gold_answers[j],
                        "predicted_turn2_attempts": predicted_attempts[j], "gold_turn2_attempts": gold_attempts[j],
                        "turn1": pred_errors[j], "turn1_construction_error": construction,
                        "predicted_turn2_error": pred_answers[j] is None or pred_answers[j] != y, "gold_turn2_error": gold_answers[j] is None or gold_answers[j] != y,
                        "overlap_construction_and_gold_turn2": construction and (gold_answers[j] is None or gold_answers[j] != y)})
    return records, timings


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True); ap.add_argument("--dataset", default=str(ROOT / "datasets/corr2cause/test.csv")); ap.add_argument("--oracle", default=str(ROOT / "analysis/oracle_cpdag_id.json"))
    ap.add_argument("--smoke-n", type=int, default=16); ap.add_argument("--deadline-utc", default="2026-07-24T04:00:00+00:00")
    ap.add_argument("--tier-cap", type=int, choices=TIER_CANDIDATES, default=128,
                    help="Maximum eligible tier. Used for an externally authorized deadline override.")
    ap.add_argument("--fixed-tier", type=int, choices=TIER_CANDIDATES,
                    help="Run this predeclared tier after smoke, without a runtime/outcome selection.")
    ap.add_argument("--deadline-override-note", default="",
                    help="Immutable provenance text for an externally authorized tier cap.")
    ap.add_argument("--model-revision", default="fc05daec")
    ap.add_argument("--model-path", required=True,
                    help="Pinned, already-resolved local snapshot directory.")
    ap.add_argument("--seed", type=int, default=42); ap.add_argument("--batch-size", type=int, default=4)
    ap.add_argument("--tp", type=int, default=1, help="Tensor-parallel size; recorded in the frozen decoder configuration.")
    ap.add_argument("--gpu-util", type=float, default=.88,
                    help="vLLM GPU-memory utilization; must be predeclared in the frozen plan.")
    args = ap.parse_args(); run_dir = Path(args.out).resolve(); data, oracle_path = Path(args.dataset), Path(args.oracle)
    if not 1 <= args.smoke_n <= min(TIER_CANDIDATES):
        raise RuntimeError(f"smoke-n must be in [1,{min(TIER_CANDIDATES)}]")
    model_path = Path(args.model_path).resolve()
    if not model_path.is_dir() or not model_path.name.endswith(args.model_revision):
        raise RuntimeError("model-path must be a pinned local snapshot whose directory name ends with model-revision")
    model_config = model_path / "config.json"
    model_index = model_path / "model.safetensors.index.json"
    if not model_config.is_file() or not model_index.is_file():
        raise RuntimeError("pinned model path is missing config.json or model.safetensors.index.json")
    model_type = str(json.loads(model_config.read_text()).get("model_type", "")).lower()
    if not model_type.startswith("qwen"):
        raise RuntimeError(f"pinned model config is not Qwen: model_type={model_type!r}")
    args.model_path = str(model_path)
    rows = list(csv.DictReader(data.open())); oracle = json.loads(oracle_path.read_text())
    if len(rows) != 1162 or len(oracle) != len(rows): raise RuntimeError("expected aligned 1162-row dataset/oracle")
    # Validate all gold graphs before model outcomes exist.
    gold_invalid = [i for i, g in enumerate(oracle) if semantic_sets(g)[1]]
    if gold_invalid: raise RuntimeError(f"gold validation failed: {gold_invalid[:10]}")
    tiers = {str(n): stratified_ids(rows, n) for n in TIER_CANDIDATES}; smoke_ids = tiers["128"][:args.smoke_n]
    plan = {"status": "FROZEN_BEFORE_MODEL_OUTCOMES", "created_utc": now(), "selection_seed": SELECTION_SEED, "tier_candidates": list(TIER_CANDIDATES), "tier_ids": tiers, "tier_id_hashes": {k: digest(v) for k, v in tiers.items()}, "smoke_ids": smoke_ids, "smoke_id_hash": digest(smoke_ids), "dataset_sha256": sha256(data), "oracle_sha256": sha256(oracle_path), "gold_validation": {"schema_partition_and_orientation_checks_passed": 1162, "failed": 0, "source": "reference_cpdag_solver MEC enumeration"}, "decoder": {"seed": args.seed, "temperature": .6, "top_p": .95, "top_k": 0, "min_p": 0, "max_tokens_kg": 16384, "max_tokens_answer": 16384, "batch_size": args.batch_size, "model_revision": args.model_revision, "model_path": args.model_path, "model_config_sha256": sha256(model_config), "model_weight_index_sha256": sha256(model_index), "tensor_parallel_size": args.tp, "gpu_memory_utilization": args.gpu_util, "enforce_eager": os.environ.get("QWEN_ENFORCE_EAGER", "").strip().lower() in {"1", "true", "yes"}}, "sample_policy": {"kind": "fixed_tier_after_smoke" if args.fixed_tier else "deadline_adaptive_tier", "fixed_tier": args.fixed_tier, "smoke_n": args.smoke_n}, "retry_policy": "If both Turn-2 prompts exist and either answer is unparsed, replay both once. If Turn 1 is unusable, never resample an already parsed gold answer; retry only an unparsed gold answer once."}
    existing = run_dir / "frozen_plan.json"
    if existing.exists():
        prior = json.loads(existing.read_text())
        frozen_fields = ("selection_seed", "tier_candidates", "tier_ids", "tier_id_hashes", "smoke_ids",
                         "smoke_id_hash", "dataset_sha256", "oracle_sha256", "gold_validation", "sample_policy",
                         "decoder", "retry_policy")
        if any(prior.get(k) != plan.get(k) for k in frozen_fields):
            raise RuntimeError("frozen plan mismatch")
    else:
        write(existing, plan)
    isolated = Path(os.environ.get("REBUTTAL_UV_ENV", "/tmp/rebuttal-qwen35-vllm0191-py311")) / "bin/python"
    if os.environ.get("GOLD_PILOT_ACTIVE") != "1":
        if not isolated.exists(): raise RuntimeError(f"isolated runtime unavailable: {isolated}")
        env = os.environ.copy(); env["GOLD_PILOT_ACTIVE"] = "1"; env["VLLM_USE_V1"] = "0"; env["PYTHONPATH"] = str(ROOT)
        os.execve(str(isolated), [str(isolated), str(Path(__file__).resolve()), *sys.argv[1:]], env)
    cache_roots = [Path(os.environ.get("HF_HOME", "")), Path(os.environ.get("QWEN_DOWNLOAD_DIR", "")), Path("/tmp/qwen35-hf-cache")]
    snapshots = {p.name for base in cache_roots if str(base) and base.exists() for p in base.glob("**/models--Qwen--Qwen3.5-27B/snapshots/*") if p.is_dir()}
    if not any(s.startswith(args.model_revision) for s in snapshots):
        raise RuntimeError(f"expected cached model revision {args.model_revision!r} not found; observed={sorted(snapshots)}")
    from src.config import ExperimentConfig, ModelConfig
    from src.pipeline import Pipeline
    cfg = ExperimentConfig(model=ModelConfig(model_id=args.model_path, tensor_parallel_size=args.tp, gpu_memory_utilization=args.gpu_util, max_model_len=32768, download_dir=os.environ.get("QWEN_DOWNLOAD_DIR", "/tmp/qwen35-hf-cache/vllm-download"), temperature=.6, top_p=.95, top_k=0, min_p=0, trust_remote_code=True, language_model_only=True), dataset_path=str(data), method="structured_enhanced", output_dir=str(run_dir), name="scratch", max_tokens_kg=16384, max_tokens_answer=16384, batch_size=args.batch_size, seed=args.seed)
    start = time.monotonic(); pipe = Pipeline(cfg); pipe.BATCH_SIZE = args.batch_size
    smoke_records, smoke_timing = execute(smoke_ids, rows=rows, oracle=oracle, run_dir=run_dir, phase="smoke", config=cfg, pipeline=pipe, chunk=args.batch_size)
    elapsed = time.monotonic() - start; per_item = [x["per_item_s"] for x in smoke_timing]
    p95 = statistics.quantiles(per_item, n=20, method="inclusive")[18] if len(per_item) >= 2 else (per_item[0] if per_item else None)
    deadline = datetime.fromisoformat(args.deadline_utc.replace("Z", "+00:00")); remain = (deadline - datetime.now(timezone.utc)).total_seconds()
    choices = []
    for n in TIER_CANDIDATES:
        observed_for_smoke = elapsed * n / len(smoke_ids); conservative = observed_for_smoke * 1.5 + 900
        choices.append({"tier": n, "conservative_eta_s": conservative,
                        "fits_deadline": conservative <= remain,
                        "eligible_under_tier_cap": n <= args.tier_cap})
    if args.fixed_tier:
        if args.fixed_tier > args.tier_cap:
            raise RuntimeError("fixed-tier cannot exceed tier-cap")
        selected = args.fixed_tier
        rule = "fixed predeclared tier after smoke; runtime and answer metrics do not affect inclusion"
    else:
        selected = next((x["tier"] for x in choices if x["fits_deadline"] and x["eligible_under_tier_cap"]), None)
        rule = "largest [128,96,64] passing observed_smoke*n/smoke_n*1.5+900s and eligible tier cap"
    decision = {"frozen_before_answer_metrics": True, "smoke_elapsed_s_including_model_load": elapsed, "smoke_per_item_s_p95_batch_normalized": p95, "remaining_to_deadline_s": remain, "tier_evaluations": choices, "selected_tier": selected, "tier_cap": args.tier_cap, "fixed_tier": args.fixed_tier, "deadline_override_note": args.deadline_override_note, "rule": rule}
    write(run_dir / "tier_decision.json", decision); write(run_dir / "smoke_records.json", {"records": smoke_records, "timings": smoke_timing})
    records, timings = smoke_records, smoke_timing
    if selected is not None and selected > len(smoke_ids):
        extra_ids = tiers[str(selected)][len(smoke_ids):]
        extra, extra_time = execute(extra_ids, rows=rows, oracle=oracle, run_dir=run_dir, phase="tier", config=cfg, pipeline=pipe, chunk=args.batch_size)
        records += extra; timings += extra_time
    expected_ids = tiers[str(selected)] if selected is not None else smoke_ids
    observed_ids = [r["idx"] for r in records]
    if observed_ids != expected_ids or len(set(observed_ids)) != len(observed_ids):
        raise RuntimeError("record IDs do not exactly match the frozen selected tier")
    labels = [r["label"] for r in records]; pp = [r["predicted_graph_answer"] for r in records]; gp = [r["gold_graph_answer"] for r in records]
    summary = {"status": "COMPLETE_DESCRIPTIVE_PILOT" if selected else "SMOKE_ONLY_DESCRIPTIVE_PILOT", "n": len(records), "selected_tier": selected, "record_ids_exact_frozen_match": True, "metrics": {"predicted_graph": metric(labels, pp), "gold_graph": metric(labels, gp)}, "decomposition": {"turn1_construction_error": sum(r["turn1_construction_error"] for r in records), "predicted_turn2_error": sum(r["predicted_turn2_error"] for r in records), "gold_turn2_error": sum(r["gold_turn2_error"] for r in records), "overlap_construction_and_gold_turn2": sum(r["overlap_construction_and_gold_turn2"] for r in records), "definitions": "construction=unusable predicted structure or exact normalized graph (including non-adjacent/separating sets) differs from gold; turn2 errors compare each arm answer to dataset label"}, "timings": timings, "note": "Pilot only; descriptive metrics, no inferential claims. All-record metrics fail closed on unparsed answers."}
    write(run_dir / "results.json", {"records": records}); write(run_dir / "summary.json", summary)
    print(json.dumps({"status": summary["status"], "n": len(records), "selected_tier": selected, "out": str(run_dir)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
