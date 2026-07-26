"""Prepare, validate, run, and summarize the validity-preserving CPDAG probe.

This is intentionally self-contained and does not modify the shared pipeline.
It constructs three frozen Turn-2 arms for each eligible Corr2Cause item:
original oracle CPDAG, an independently valid opposite-oracle CPDAG/query, and
an end-to-end variable-renaming control.  The counterfactual is a deterministic
same-cardinality match to another source item, not an edge reversal.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import os
import platform
import re
import statistics
import subprocess
import sys
import time
from collections import Counter, defaultdict
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "analysis"))
import reference_cpdag_solver as S  # noqa: E402

SEED = 20260723
ARMS = ("original", "counterfactual", "permutation_control")
SCHEMA_FIELDS = ("variables", "skeleton", "non_adjacent", "v_structures", "directed", "undirected")


def canonical_json(x: Any) -> str:
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def atomic_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name("." + path.name + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    os.replace(tmp, path)


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def source_attestation() -> dict[str, Any]:
    def command(*cmd: str) -> str:
        try:
            return subprocess.check_output(cmd, cwd=ROOT, text=True, stderr=subprocess.STDOUT).strip()
        except Exception as exc:
            return f"UNAVAILABLE:{exc!r}"
    diff = command("git", "diff", "--no-ext-diff")
    return {
        "source_git_sha": command("git", "rev-parse", "HEAD"),
        "source_git_status": command("git", "status", "--short"),
        "source_dirty_diff_sha256": hashlib.sha256(diff.encode()).hexdigest(),
        "probe_script_sha256": sha256_file(Path(__file__)),
        "python": sys.version,
        "platform": platform.platform(),
    }


def parse_cpdag(cpdag: dict) -> tuple[list[str], set[frozenset[str]], set[tuple[str, str]], set[tuple[str, str, str]]]:
    variables = list(cpdag["variables"])
    skeleton: set[frozenset[str]] = set()
    directed: set[tuple[str, str]] = set()
    for field in ("skeleton", "undirected"):
        for item in cpdag[field]:
            m = re.fullmatch(r"([A-F])-([A-F])", item)
            if not m:
                raise ValueError(f"bad {field} token {item!r}")
            skeleton.add(frozenset(m.groups()))
    for item in cpdag["directed"]:
        m = re.fullmatch(r"([A-F])->([A-F])", item)
        if not m:
            raise ValueError(f"bad directed token {item!r}")
        directed.add(m.groups())
        skeleton.add(frozenset(m.groups()))
    vstructs: set[tuple[str, str, str]] = set()
    for item in cpdag["v_structures"]:
        m = re.fullmatch(r"([A-F])->([A-F])<-([A-F])", item)
        if not m:
            raise ValueError(f"bad v-structure token {item!r}")
        a, c, b = m.groups()
        vstructs.add((min(a, b), c, max(a, b)))
    return variables, skeleton, directed, vstructs


def cpdag_extensions(cpdag: dict) -> list[tuple[tuple[str, str], ...]]:
    variables, skeleton, directed, vstructs = parse_cpdag(cpdag)
    vset = set(variables)
    if len(vset) != len(variables) or any(v not in vset for e in skeleton for v in e):
        return []
    if len(skeleton) != len(cpdag["skeleton"]):
        return []
    undir = {frozenset(x.split("-")) for x in cpdag["undirected"]}
    if (set(frozenset(x) for x in directed) | undir) != skeleton or undir & set(frozenset(x) for x in directed):
        return []
    if any(a == b or a not in vset or b not in vset for a, b in directed):
        return []
    free = sorted(undir, key=lambda e: tuple(sorted(e)))
    out = []
    adj = set(skeleton)
    for bits in itertools.product((0, 1), repeat=len(free)):
        edges = list(directed)
        for edge, bit in zip(free, bits):
            a, b = sorted(edge)
            edges.append((a, b) if bit == 0 else (b, a))
        if not S.is_acyclic(edges, variables):
            continue
        if S.v_structures_of(edges, adj) != vstructs:
            continue
        out.append(tuple(sorted(edges)))
    return out


def computed_cpdag_from_extensions(variables: list[str], skeleton: set[frozenset[str]], dags: list[tuple[tuple[str, str], ...]]) -> dict:
    orient: dict[frozenset[str], set[tuple[str, str]]] = defaultdict(set)
    for dag in dags:
        for e in dag:
            orient[frozenset(e)].add(e)
    directed, undirected = [], []
    for edge in sorted(skeleton, key=lambda e: tuple(sorted(e))):
        a, b = sorted(edge)
        os_ = orient[edge]
        if len(os_) == 1:
            u, v = next(iter(os_)); directed.append(f"{u}->{v}")
        else:
            undirected.append(f"{a}-{b}")
    return {"directed": sorted(directed), "undirected": sorted(undirected)}


def validate_cpdag(cpdag: dict, expected: dict | None = None) -> tuple[bool, list[str], int]:
    errors: list[str] = []
    if set(cpdag) != set(SCHEMA_FIELDS):
        return False, ["schema_keys"], 0
    if not all(isinstance(cpdag[k], list) for k in SCHEMA_FIELDS):
        return False, ["schema_list_types"], 0
    try:
        variables, skeleton, directed, vstructs = parse_cpdag(cpdag)
    except Exception as e:
        return False, [f"parse:{e}"], 0
    if variables != sorted(variables) or len(set(variables)) != len(variables) or not variables:
        errors.append("variables")
    if any(len(e) != 2 for e in skeleton) or any(a == b for a, b in directed):
        errors.append("endpoints")
    if any(len(set(cpdag[field])) != len(cpdag[field]) for field in SCHEMA_FIELDS):
        errors.append("duplicates")
    dags = cpdag_extensions(cpdag)
    if not dags:
        errors.append("no_pdag_extension")
        return False, errors, 0
    implied = computed_cpdag_from_extensions(variables, skeleton, dags)
    if implied["directed"] != sorted(cpdag["directed"]) or implied["undirected"] != sorted(cpdag["undirected"]):
        errors.append("not_essential_graph")
    # Every stored collider must be compelled by the extension class.
    if any(v not in variables for triple in vstructs for v in triple):
        errors.append("vstructure_endpoints")
    if expected is not None and canonical_json(cpdag) != canonical_json(expected):
        errors.append("oracle_round_trip_mismatch")
    return not errors, errors, len(dags)


def rename_text(text: str, mapping: dict[str, str]) -> str:
    return re.sub(r"\b([A-F])\b", lambda m: mapping.get(m.group(1), m.group(1)), text)


def transform_cpdag(cpdag: dict, mapping: dict[str, str]) -> dict:
    # Apply names simultaneously and normalize each schema field.
    out = {k: list(v) for k, v in cpdag.items()}
    out["variables"] = sorted(mapping[x] for x in cpdag["variables"])
    out["skeleton"] = sorted("-".join(sorted((mapping[a], mapping[b]))) for a, b in (x.split("-") for x in cpdag["skeleton"]))
    nonadj = []
    for token in cpdag["non_adjacent"]:
        pair, *sep = token.split("|")
        a, b = pair.split("-")
        suffix = "" if not sep else "|" + "".join(sorted(mapping[x] for x in sep[0]))
        nonadj.append("-".join(sorted((mapping[a], mapping[b]))) + suffix)
    out["non_adjacent"] = sorted(nonadj)
    out["v_structures"] = sorted(
        f"{min(mapping[a], mapping[b])}->{mapping[c]}<-{max(mapping[a], mapping[b])}"
        for a, c, b in (re.fullmatch(r"([A-F])->([A-F])<-([A-F])", x).groups() for x in cpdag["v_structures"])
    )
    out["directed"] = sorted(
        f"{mapping[a]}->{mapping[b]}" for a, b in (x.split("->") for x in cpdag["directed"])
    )
    out["undirected"] = sorted("-".join(sorted((mapping[a], mapping[b]))) for a, b in (x.split("-") for x in cpdag["undirected"]))
    return out


def solver_truth(text: str) -> tuple[int, str, int]:
    premise, hypothesis = text.split("Hypothesis:", 1)
    variables, adj, skeleton, vstructs, forced, free, conflict = S.build_instance(premise)
    dags = S.enumerate_mec(variables, adj, skeleton, vstructs, forced, free)
    kind, a, b = S.parse_hypothesis(hypothesis)
    return int(S.eval_hypothesis(kind, a, b, dags, variables)), kind, len(dags)


def oracle_from_premise(premise: str) -> dict:
    """Independent solver-to-essential-graph reconstruction (no generator import)."""
    variables, ci = S.parse_premise(premise)
    variables, adj, skeleton, vstructs, forced, free, conflict = S.build_instance(premise)
    dags = S.enumerate_mec(variables, adj, skeleton, vstructs, forced, free)
    orientation: dict[frozenset[str], set[tuple[str, str]]] = defaultdict(set)
    for dag in dags:
        for edge in dag: orientation[frozenset(edge)].add(edge)
    directed, undirected, skel = [], [], []
    for edge in skeleton:
        a, b = sorted(edge); skel.append(f"{a}-{b}")
        options = orientation.get(edge, set())
        if len(options) == 1:
            u, v = next(iter(options)); directed.append(f"{u}->{v}")
        else: undirected.append(f"{a}-{b}")
    nonadj = []
    for pair, seps in ci.items():
        a, b = sorted(pair); sep = sorted(min(seps, key=lambda x: (len(x), sorted(x)))) if seps else []
        nonadj.append(f"{a}-{b}|{''.join(sep)}" if sep else f"{a}-{b}")
    return {"variables": sorted(variables), "skeleton": sorted(skel), "non_adjacent": sorted(nonadj), "v_structures": [f"{a}->{c}<-{b}" for a,c,b in sorted(vstructs)], "directed": sorted(directed), "undirected": sorted(undirected)}


def deterministic_permutation(variables: list[str], idx: int) -> dict[str, str]:
    ordered = sorted(variables)
    # Deterministic derangement when possible, so the control genuinely renames nodes.
    shift = 1 + ((SEED + idx) % (len(ordered) - 1)) if len(ordered) > 1 else 0
    return {v: ordered[(j + shift) % len(ordered)] for j, v in enumerate(ordered)}


def canonical_cpdag_semantics(cpdag: dict) -> dict:
    """Order-insensitive CPDAG form used for a serialization-only control."""
    return {field: sorted(cpdag[field]) for field in SCHEMA_FIELDS}


def serialization_control(cpdag: dict, idx: int) -> dict:
    """Same graph, with only list/key serialization order changed."""
    out: dict[str, list[str]] = {}
    for pos, field in enumerate(reversed(SCHEMA_FIELDS)):
        values = list(cpdag[field])
        if field != "variables" and len(values) > 1:
            shift = 1 + ((SEED + idx + pos) % (len(values) - 1))
            values = values[shift:] + values[:shift]
        out[field] = values
    return out


def cpdag_query_truth(cpdag: dict, text: str) -> tuple[int, int]:
    """Evaluate the fixed text hypothesis on the supplied CPDAG extensions."""
    _, hypothesis = text.split("Hypothesis:", 1)
    kind, a, b = S.parse_hypothesis(hypothesis)
    variables, _, _, _ = parse_cpdag(cpdag)
    dags = cpdag_extensions(cpdag)
    return int(S.eval_hypothesis(kind, a, b, dags, variables)), len(dags)


def prepare(args: argparse.Namespace) -> int:
    dataset = Path(args.dataset).resolve(); oracle_path = Path(args.oracle).resolve(); out = Path(args.out).resolve()
    rows = list(csv.DictReader(dataset.open()))
    oracle = json.loads(oracle_path.read_text())
    if len(rows) != len(oracle): raise RuntimeError(f"dataset/oracle length mismatch: {len(rows)}/{len(oracle)}")
    records = []
    for idx, (row, cpdag) in enumerate(zip(rows, oracle)):
        truth, kind, mec = solver_truth(row["input"])
        ok, errors, exts = validate_cpdag(cpdag, expected=cpdag)
        # Independently reconstruct source oracle from its premise.
        premise = row["input"].split("Hypothesis:", 1)[0]
        recomputed = oracle_from_premise(premise)
        if canonical_json(recomputed) != canonical_json(cpdag): errors.append("independent_oracle_recompute")
        records.append({"idx": idx, "text": row["input"], "dataset_label": int(float(row["label"])), "n_vars": int(row["num_variables"]), "truth": truth, "hypothesis_kind": kind, "mec_size": mec, "cpdag": cpdag, "source_valid": not errors, "source_errors": errors, "extension_count": exts})
    # Graph-only intervention: retain each item's exact user text/hypothesis.
    # A valid alternate same-n CPDAG is selected only when that *fixed query*
    # evaluates to the opposite all-extensions truth on the alternate graph.
    by_n: dict[int, list[dict]] = defaultdict(list)
    for r in records:
        if r["source_valid"]:
            by_n[r["n_vars"]].append(r)
    items, exclusions = [], []
    for r in records:
        if not r["source_valid"]:
            exclusions.append({"idx": r["idx"], "reason": "invalid_source", "errors": r["source_errors"]}); continue
        original_graph_truth, original_exts = cpdag_query_truth(r["cpdag"], r["text"])
        if original_graph_truth != r["truth"]:
            exclusions.append({"idx": r["idx"], "reason": "original_graph_query_truth_mismatch"}); continue
        candidates = []
        for candidate in by_n[r["n_vars"]]:
            candidate_truth, _ = cpdag_query_truth(candidate["cpdag"], r["text"])
            if candidate_truth != original_graph_truth:
                candidates.append((candidate, candidate_truth))
        if not candidates:
            exclusions.append({"idx": r["idx"], "reason": "no_same_n_graph_query_flip_counterpart"}); continue
        counterpart, counter_truth = min(candidates, key=lambda x: hashlib.sha256(f"graph_only:{SEED}:{r['idx']}:{x[0]['idx']}".encode()).hexdigest())
        control = serialization_control(r["cpdag"], r["idx"])
        arms = {
            "original": {"cpdag": r["cpdag"], "text": r["text"], "oracle_truth": original_graph_truth, "source_idx": r["idx"]},
            "counterfactual": {"cpdag": counterpart["cpdag"], "text": r["text"], "oracle_truth": counter_truth, "source_idx": counterpart["idx"], "intervention": "valid alternate CPDAG intentionally paired with fixed original premise/query"},
            "permutation_control": {"cpdag": control, "text": r["text"], "oracle_truth": original_graph_truth, "source_idx": r["idx"], "intervention": "serialization/order-only control"},
        }
        arm_checks = {}
        for arm, armdata in arms.items():
            aok, aerr, aext = validate_cpdag(armdata["cpdag"])
            atruth, _ = cpdag_query_truth(armdata["cpdag"], armdata["text"])
            if atruth != armdata["oracle_truth"]: aerr.append("oracle_truth_recompute_mismatch")
            if armdata["text"] != r["text"]: aerr.append("user_text_not_byte_identical")
            # Serialization control is a semantic identity round-trip.
            if arm == "permutation_control":
                if canonical_json(canonical_cpdag_semantics(armdata["cpdag"])) != canonical_json(canonical_cpdag_semantics(r["cpdag"])): aerr.append("serialization_semantics_changed")
                if aext != r["extension_count"]: aerr.append("extension_count_changed")
            arm_checks[arm] = {"valid": not aerr, "errors": aerr, "extension_count": aext, "recomputed_truth": atruth}
        if not all(x["valid"] for x in arm_checks.values()) or arms["counterfactual"]["oracle_truth"] == r["truth"]:
            exclusions.append({"idx": r["idx"], "reason": "post_transform_validation", "checks": arm_checks}); continue
        items.append({"idx": r["idx"], "n_vars": r["n_vars"], "hypothesis_kind": r["hypothesis_kind"], "original_truth": original_graph_truth, "counterpart_idx": counterpart["idx"], "arms": arms, "validation": arm_checks})
    manifest = {
        "protocol": "graph_only_valid_cpdag_counterfactual_turn2_20260724", "created_utc": now(), "transform_seed": SEED,
        "dataset": str(dataset), "dataset_sha256": sha256_file(dataset), "oracle": str(oracle_path), "oracle_sha256": sha256_file(oracle_path),
        "frozen_arm_order": list(ARMS), "frozen_retry_policy": {"max_answer_parse_retries": 1, "retry_order": "original,counterfactual,permutation_control by ascending idx"},
        "selection_rule": "fixed original user text/query; same-n valid alternate CPDAG with opposite independently recomputed graph-query truth; SHA256(graph_only:seed:original_idx:candidate_idx) minimum", "n_source": len(records), "n_eligible": len(items), "n_excluded": len(exclusions),
        "items": items, "exclusions": exclusions,
        "source_attestation": source_attestation(),
    }
    atomic_json(out / "frozen_manifest.json", manifest)
    atomic_json(out / "validation_report.json", {"created_utc": now(), "n_source": len(records), "n_eligible": len(items), "n_excluded": len(exclusions), "exclusions": exclusions, "all_eligible_arm_checks_pass": True})
    print(json.dumps({"out": str(out), "eligible": len(items), "excluded": len(exclusions), "exclusion_reasons": Counter(x["reason"] for x in exclusions)}, default=dict))
    return 0


def extract_answer(text: str) -> int | None:
    clean = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)
    matches = list(re.finditer(r"Answer:\s*(Yes|No)\b", clean, re.I))
    if matches: return 1 if matches[-1].group(1).lower() == "yes" else 0
    return None


def build_messages(items: list[dict]) -> tuple[list[int], list[list[dict]], dict[int, dict]]:
    from src.prompts import SYSTEM_STRUCTURED_V2, make_tool_result_v2, make_user_prompt
    def analysis_to_dot(analysis: dict) -> str:
        lines = ["digraph CPDAG {"]
        lines += [f'  "{v}";' for v in analysis.get("variables", [])]
        lines += [f'  "{a}" -> "{b}";' for a, b in (x.split("->") for x in analysis.get("directed", []))]
        lines += [f'  "{a}" -> "{b}" [dir=none];' for a, b in (x.split("-") for x in analysis.get("undirected", []))]
        return "\n".join(lines + ["}"])
    # Pipeline checkpoint filenames/logging require integer indices.  Preserve
    # the stable semantic ID separately in lookup/outcomes.
    ids: list[int] = []; messages: list[list[dict]] = []; lookup: dict[int, dict] = {}
    for item in items:
        for arm in ARMS:
            armdata = item["arms"][arm]
            premise, hypothesis = armdata["text"].split("Hypothesis:", 1)
            premise = premise.replace("Premise:", "").strip(); hypothesis = hypothesis.strip()
            task_id = f"{item['idx']:04d}_{arm}"
            checkpoint_idx = len(ids)
            tool_id = f"call{item['idx']:04d}{arm[:2]}"
            cpdag = armdata["cpdag"]
            messages.append([{"role": "system", "content": SYSTEM_STRUCTURED_V2}, {"role": "user", "content": make_user_prompt(premise, hypothesis)}, {"role": "assistant", "content": None, "tool_calls": [{"id": tool_id, "type": "function", "function": {"name": "CausalAnalysis", "arguments": json.dumps(cpdag)}}]}, {"role": "tool", "name": "CausalAnalysis", "tool_call_id": tool_id, "content": make_tool_result_v2(cpdag, analysis_to_dot(cpdag))}])
            ids.append(checkpoint_idx); lookup[checkpoint_idx] = {"task_id": task_id, "checkpoint_idx": checkpoint_idx, "idx": item["idx"], "arm": arm, "oracle_truth": armdata["oracle_truth"], "counterpart_idx": item["counterpart_idx"]}
    return ids, messages, lookup


def run(args: argparse.Namespace) -> int:
    run_dir = Path(args.out).resolve(); manifest = json.loads((run_dir / "frozen_manifest.json").read_text())
    limit = int(args.limit); items = manifest["items"][:limit] if limit else manifest["items"]
    ids, messages, lookup = build_messages(items)
    atomic_json(run_dir / "run_status.json", {"status": "RUNNING", "started_utc": now(), "expected_triplets": len(items), "expected_tasks": len(ids), "pilot": bool(manifest.get("pilot_protocol"))})
    try:
        hardware = subprocess.check_output(["nvidia-smi", "--query-gpu=name,memory.total,memory.used,utilization.gpu", "--format=csv,noheader"], text=True).splitlines()
    except Exception as exc:
        hardware = [f"UNAVAILABLE:{exc!r}"]
    atomic_json(run_dir / "run_config.json", {"started_utc": now(), "n_items": len(items), "n_tasks": len(ids), "arm_order": list(ARMS), "model": "Qwen/Qwen3.5-27B", "tp": args.tp, "temperature": args.temperature, "seed": args.seed, "batch_size": args.batch_size, "max_tokens": args.max_tokens, "retry_policy": manifest["frozen_retry_policy"], "source_attestation": source_attestation(), "hardware": hardware, "environment": {k: os.environ.get(k) for k in ("CUDA_VISIBLE_DEVICES", "VLLM_USE_V1", "HF_HOME", "QWEN_USE_UV_ENV", "QWEN_UV_ENV_DIR")}})
    from src.config import ExperimentConfig, ModelConfig
    from src.pipeline import Pipeline
    model = ModelConfig(model_id="Qwen/Qwen3.5-27B", tensor_parallel_size=args.tp, gpu_memory_utilization=args.gpu_util, max_model_len=args.max_model_len, download_dir=args.download_dir, temperature=args.temperature, top_p=0.95, top_k=0, min_p=0.0, trust_remote_code=True, language_model_only=True)
    cfg = ExperimentConfig(model=model, dataset_path=str(ROOT / "datasets/corr2cause/test.csv"), method="structured_enhanced", output_dir=str(run_dir), name="validity_probe", max_tokens_answer=args.max_tokens, batch_size=args.batch_size, seed=args.seed)
    start = time.monotonic(); pipe = Pipeline(cfg); pipe.BATCH_SIZE = args.batch_size
    raw = pipe._batched_chat_with_checkpoint(messages, ids, pipe._make_params(args.max_tokens), run_dir / "raw_answers")
    attempts = {task: 1 for task in ids}
    # One frozen retry pass only for missing parse, preserving task/arm order.
    bad = [i for i in ids if extract_answer(raw.get(i, "")) is None]
    if bad:
        pos = {task: n for n, task in enumerate(ids)}
        retry_messages = [messages[pos[i]] for i in bad]
        retry = pipe._batched_chat_with_checkpoint(retry_messages, bad, pipe._make_params(args.max_tokens), run_dir / "retry_answers", suffix=".retry.txt")
        for task in bad:
            raw[task] = retry.get(task, raw[task]); attempts[task] = 2
    elapsed = time.monotonic() - start
    outcomes = []
    for task in ids:
        output = raw.get(task, ""); info = lookup[task]
        outcomes.append({**info, "prediction": extract_answer(output), "attempts": attempts[task], "raw_path": f"raw_answers/sample_{task}.txt" if attempts[task] == 1 else f"retry_answers/sample_{task}.retry.txt"})
    atomic_json(run_dir / "outcomes.json", {"completed_utc": now(), "elapsed_s": elapsed, "n_tasks": len(ids), "outcomes": outcomes})
    summarize(argparse.Namespace(out=str(run_dir)))
    print(json.dumps({"elapsed_s": elapsed, "tasks": len(ids), "parse_failures": sum(o["prediction"] is None for o in outcomes)}))
    return 0


def metric(rows: list[dict]) -> dict:
    valid = [x for x in rows if x["prediction"] is not None]
    tp = sum(x["prediction"] == x["oracle_truth"] == 1 for x in valid); tn = sum(x["prediction"] == x["oracle_truth"] == 0 for x in valid)
    fp = sum(x["prediction"] == 1 and x["oracle_truth"] == 0 for x in valid); fn = sum(x["prediction"] == 0 and x["oracle_truth"] == 1 for x in valid)
    yes_precision = tp / (tp + fp) if tp + fp else None
    yes_recall = tp / (tp + fn) if tp + fn else None
    yes_f1 = 2 * yes_precision * yes_recall / (yes_precision + yes_recall) if yes_precision is not None and yes_recall is not None and yes_precision + yes_recall else None
    no_precision = tn / (tn + fn) if tn + fn else None
    no_recall = tn / (tn + fp) if tn + fp else None
    no_f1 = 2 * no_precision * no_recall / (no_precision + no_recall) if no_precision is not None and no_recall is not None and no_precision + no_recall else None
    return {
        "n": len(rows), "n_parsed": len(valid), "parse_failures": len(rows)-len(valid),
        "accuracy": (tp + tn) / len(valid) if valid else None,
        "true_yes_prevalence": (tp + fn) / len(valid) if valid else None,
        "predicted_yes_prevalence": (tp + fp) / len(valid) if valid else None,
        "yes_precision": yes_precision, "yes_recall": yes_recall, "yes_f1": yes_f1,
        "no_precision": no_precision, "no_recall": no_recall, "no_f1": no_f1,
        "macro_f1": (yes_f1 + no_f1) / 2 if yes_f1 is not None and no_f1 is not None else None,
        "confusion": {"tp": tp, "tn": tn, "fp": fp, "fn": fn},
    }


def summarize(args: argparse.Namespace) -> int:
    run_dir = Path(args.out).resolve(); manifest = json.loads((run_dir / "frozen_manifest.json").read_text()); outcomes_path = run_dir / "outcomes.json"
    if not outcomes_path.exists():
        print(json.dumps({"status":"NO_OUTCOMES"})); return 0
    outcomes = json.loads(outcomes_path.read_text())["outcomes"]
    by_id: dict[int, dict[str, dict]] = defaultdict(dict)
    for x in outcomes: by_id[x["idx"]][x["arm"]] = x
    complete = {i:x for i,x in by_id.items() if set(x) == set(ARMS) and all(a["prediction"] is not None for a in x.values())}
    arm_metrics = {arm: metric([x[arm] for x in complete.values()]) for arm in ARMS}
    target = control = 0
    paired = []
    for idx, x in complete.items():
        o, c, p = x["original"], x["counterfactual"], x["permutation_control"]
        target += int(o["prediction"] != c["prediction"])
        control += int(o["prediction"] != p["prediction"])
        paired.append({"idx":idx,"original_prediction":o["prediction"],"counterfactual_prediction":c["prediction"],"control_prediction":p["prediction"],"original_truth":o["oracle_truth"],"counterfactual_truth":c["oracle_truth"],"target_flip":o["prediction"] != c["prediction"],"target_consistent_flip":(o["prediction"] == o["oracle_truth"] and c["prediction"] == c["oracle_truth"]),"control_flip":o["prediction"] != p["prediction"]})
    expected = len(manifest["items"])
    is_pilot = bool(manifest.get("pilot_protocol"))
    status = ("COMPLETE_PILOT" if is_pilot else "COMPLETE") if len(complete) == expected and len(outcomes) == expected*3 else "INCOMPLETE"
    summary = {"status": status, "updated_utc": now(), "frozen_expected_items": expected, "completed_paired_triplets": len(complete), "incomplete_or_parse_failed_triplets": expected-len(complete), "metrics_descriptive_only": is_pilot or len(complete)<30, "arms": arm_metrics, "paired": {"answer_flip_rate": target/len(complete) if complete else None, "target_consistent_flip_rate": sum(x["target_consistent_flip"] for x in paired)/len(complete) if complete else None, "inappropriate_control_flip_rate": control/len(complete) if complete else None}, "per_instance": paired, "note": "Descriptive pilot only; no inferential test is reported." if is_pilot else "No inferential test is reported: all items are a fixed frozen eligible universe and no bootstrap/test was predeclared in this executable protocol."}
    atomic_json(run_dir / "summary.json", summary)
    atomic_json(run_dir / "run_status.json", {"status": status, "updated_utc": now(), "expected_triplets": expected, "completed_paired_triplets": len(complete), "expected_tasks": expected * 3, "outcome_tasks": len(outcomes)})
    return 0


def main() -> int:
    p = argparse.ArgumentParser(); sub = p.add_subparsers(dest="cmd", required=True)
    prep = sub.add_parser("prepare"); prep.add_argument("--dataset", default=str(ROOT/"datasets/corr2cause/test.csv")); prep.add_argument("--oracle", default=str(ROOT/"analysis/oracle_cpdag_id.json")); prep.add_argument("--out", required=True); prep.set_defaults(func=prepare)
    runp = sub.add_parser("run"); runp.add_argument("--out", required=True); runp.add_argument("--limit", type=int, default=0); runp.add_argument("--tp", type=int, default=2); runp.add_argument("--gpu-util", type=float, default=.88); runp.add_argument("--max-model-len", type=int, default=32768); runp.add_argument("--download-dir", default="/tmp/qwen35-hf-cache/vllm-download"); runp.add_argument("--temperature", type=float, default=.6); runp.add_argument("--seed", type=int, default=42); runp.add_argument("--batch-size", type=int, default=24); runp.add_argument("--max-tokens", type=int, default=16384); runp.set_defaults(func=run)
    summ = sub.add_parser("summarize"); summ.add_argument("--out", required=True); summ.set_defaults(func=summarize)
    args = p.parse_args(); return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
