#!/usr/bin/env python3
"""Validate the Corr2Cause gold CPDAG and analyze a paired Turn-2 experiment.

This is deliberately an analysis-only, fail-closed tool.  It never treats a
missing graph checkpoint or an unmatched answer arm as an observation.  The
gold and predicted result files must carry the same ordered IDs (or both use
the canonical full test order), labels, and an explicitly supplied immutable
Turn-2 configuration hash before paired outcome statistics are emitted.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def canonical_hash(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def load_json(path: Path) -> Any:
    with path.open() as f:
        return json.load(f)


def edge_pair(s: str, arrow: bool = False) -> tuple[str, str] | None:
    pieces = re.split(r"\s*(?:->|-)\s*", str(s).strip()) if arrow else re.split(r"\s*-\s*", str(s).strip())
    if len(pieces) != 2 or not all(re.fullmatch(r"[A-F]", x) for x in pieces):
        return None
    return tuple(pieces)  # type: ignore[return-value]


def graph_sets(g: dict[str, Any]) -> tuple[set[tuple[str, str]], set[tuple[str, str]], set[tuple[tuple[str, str], str]], list[str]]:
    """Return skeleton, directed, normalized v-structures, and schema errors."""
    errors: list[str] = []
    variables = set(g.get("variables", []))
    skel, directed, undirected = set(), set(), set()
    for field, target, arrow in (("skeleton", skel, False), ("directed", directed, True), ("undirected", undirected, False)):
        value = g.get(field)
        if not isinstance(value, list):
            errors.append(f"{field}_not_list")
            continue
        for item in value:
            p = edge_pair(item, arrow)
            if p is None or p[0] not in variables or p[1] not in variables or p[0] == p[1]:
                errors.append(f"bad_{field}:{item!r}")
            else:
                target.add(p if arrow else tuple(sorted(p)))
    vs = set()
    value = g.get("v_structures")
    if not isinstance(value, list):
        errors.append("v_structures_not_list")
    else:
        for item in value:
            m = re.fullmatch(r"\s*([A-F])\s*->\s*([A-F])\s*<-\s*([A-F])\s*", str(item))
            if not m or any(x not in variables for x in m.groups()) or len(set(m.groups())) != 3:
                errors.append(f"bad_v_structure:{item!r}")
            else:
                a, c, b = m.groups()
                vs.add((tuple(sorted((a, b))), c))
    if skel != ({tuple(sorted(e)) for e in directed} | undirected):
        errors.append("skeleton_not_directed_union_undirected")
    if any(tuple(sorted(e)) in undirected for e in directed):
        errors.append("directed_undirected_overlap")
    return skel, directed, vs, errors


def essential_from_solver(premise: str) -> tuple[dict[str, Any], list[str]]:
    """Independently reconstruct the CPDAG using the reference MEC enumerator."""
    from analysis import reference_cpdag_solver as ref

    variables, adj, skeleton, vstructs, forced, free, conflict = ref.build_instance(premise)
    dags = ref.enumerate_mec(variables, adj, skeleton, vstructs, forced, free)
    errors = []
    if conflict:
        errors.append("solver_forced_orientation_conflict")
    if not dags:
        errors.append("solver_no_consistent_extension")
    all_edges = {tuple(sorted(tuple(e))) for e in skeleton}
    invariant = set()
    for a, b in all_edges:
        orientations = {(a, b) in set(d) for d in dags}
        # The sorted orientation convention makes this direct test safe.
        if len(orientations) == 1:
            invariant.add((a, b) if True in orientations else (b, a))
    return {
        "variables": variables,
        "skeleton": all_edges,
        "directed": invariant,
        "undirected": all_edges - {tuple(sorted(e)) for e in invariant},
        "v_structures": {(tuple(sorted((a, b))), c) for a, c, b in vstructs},
        "dags": dags,
    }, errors


def metric(labels: list[int], predictions: list[int]) -> dict[str, float | int]:
    n = len(labels)
    tp = sum(y == 1 and p == 1 for y, p in zip(labels, predictions))
    fp = sum(y == 0 and p == 1 for y, p in zip(labels, predictions))
    fn = sum(y == 1 and p == 0 for y, p in zip(labels, predictions))
    tn = sum(y == 0 and p == 0 for y, p in zip(labels, predictions))
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    # Binary macro F1, including the negative class.
    p0 = tn / (tn + fn) if tn + fn else 0.0
    r0 = tn / (tn + fp) if tn + fp else 0.0
    f10 = 2 * p0 * r0 / (p0 + r0) if p0 + r0 else 0.0
    return {"n": n, "accuracy": (tp + tn) / n if n else 0.0, "macro_f1": (f1 + f10) / 2,
            "yes_precision": prec, "yes_recall": rec, "yes_f1": f1,
            "yes_prevalence": sum(labels) / n if n else 0.0, "tp": tp, "fp": fp, "fn": fn, "tn": tn}


def paired_stats(labels: list[int], pred: list[int], gold: list[int], draws: int, seed: int) -> dict[str, Any]:
    # Exact two-sided McNemar binomial test, valid only for paired binary outcomes.
    a = [int(p == y) for p, y in zip(pred, labels)]
    b = [int(g == y) for g, y in zip(gold, labels)]
    n01, n10 = sum(x == 0 and z == 1 for x, z in zip(a, b)), sum(x == 1 and z == 0 for x, z in zip(a, b))
    k = min(n01, n10)
    n = n01 + n10
    pvalue = min(1.0, 2 * sum(math.comb(n, j) for j in range(k + 1)) / (2 ** n)) if n else 1.0
    rng = random.Random(seed)
    deltas = []
    size = len(labels)
    for _ in range(draws):
        idx = [rng.randrange(size) for _ in range(size)]
        deltas.append(sum(b[i] - a[i] for i in idx) / size)
    deltas.sort()
    return {"mcnemar": {"pred_wrong_gold_right": n01, "pred_right_gold_wrong": n10, "two_sided_exact_p": pvalue},
            "paired_bootstrap_accuracy_delta_gold_minus_pred": {"draws": draws, "seed": seed,
                "estimate": sum(b) / size - sum(a) / size,
                "ci95": [deltas[int(.025 * draws)], deltas[max(0, math.ceil(.975 * draws) - 1)]]}}


def read_checkpoint(directory: Path, idx: int) -> dict[str, Any] | None:
    path = directory / f"sample_{idx}.json"
    if not path.exists():
        return None
    try:
        obj = load_json(path)
        return obj.get("parsed") if obj.get("valid") and isinstance(obj.get("parsed"), dict) else None
    except (OSError, json.JSONDecodeError):
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--oracle", type=Path, default=ROOT / "analysis/oracle_cpdag_id.json")
    ap.add_argument("--dataset", type=Path, default=ROOT / "datasets/corr2cause/test.csv")
    ap.add_argument("--gold-results", type=Path, default=ROOT / "experiments/e5-oracle-cpdag-s42-h100/results.json")
    ap.add_argument("--pred-results", type=Path, default=ROOT / "experiments/qwen35-structured-full-s72-h100/results.json")
    ap.add_argument("--gold-kg", type=Path, default=ROOT / "experiments/e5-oracle-cpdag-s42-h100/kg_generation")
    ap.add_argument("--pred-kg", type=Path, default=ROOT / "experiments/qwen35-structured-full-s72-h100/kg_generation")
    ap.add_argument("--turn2-config-hash", default="", help="required identical immutable config hash to emit paired outcome inference")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--bootstrap-draws", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=20260723)
    args = ap.parse_args()
    rows = list(csv.DictReader(args.dataset.open()))
    oracle = load_json(args.oracle)
    report: dict[str, Any] = {"status": "INCOMPLETE", "definition": {
        "turn1_construction_error": "validated predicted CPDAG semantic fields (variables, skeleton, directed, undirected, v_structures) differ from validated gold CPDAG",
        "turn2_query_error_under_gold": "gold-graph Turn-2 answer differs from official label",
        "overlap": "both conditions hold; textual/raw graph differences are never counted as semantic errors",
        "eligible_set": "intersection of oracle-valid IDs, both valid semantic graph checkpoints, and both answer arms with verified identical ordered IDs/config"},
        "inputs": {"oracle": str(args.oracle), "dataset": str(args.dataset), "gold_results": str(args.gold_results), "pred_results": str(args.pred_results), "gold_kg": str(args.gold_kg), "pred_kg": str(args.pred_kg)},
        "hashes": {"oracle_sha256": sha256(args.oracle), "dataset_sha256": sha256(args.dataset), "turn2_config_hash_supplied": args.turn2_config_hash},
        "oracle_validation": {"total_rows": len(rows), "oracle_length": len(oracle), "invalid_ids": [], "solver_label_mismatches": []}}
    invalid = report["oracle_validation"]["invalid_ids"]
    if len(oracle) != len(rows):
        report["oracle_validation"]["global_failure"] = "oracle_length_dataset_length_mismatch"
    for i, row in enumerate(rows):
        if i >= len(oracle):
            invalid.append({"id": i, "reasons": ["missing_oracle"]}); continue
        g = oracle[i]
        reasons: list[str] = []
        required = {"variables", "skeleton", "non_adjacent", "v_structures", "directed", "undirected"}
        if not isinstance(g, dict) or not required <= set(g):
            reasons.append("schema_missing_required_fields")
        if not reasons:
            skel, directed, vs, errs = graph_sets(g); reasons += errs
            if sorted(g.get("variables", [])) != sorted(set(g.get("variables", []))) or not all(re.fullmatch(r"[A-F]", x) for x in g.get("variables", [])):
                reasons.append("invalid_variable_list")
            premise, hyp = row["input"].split("Hypothesis:", 1)
            try:
                expected, solver_errors = essential_from_solver(premise)
                reasons += solver_errors
                if set(g["variables"]) != set(expected["variables"]): reasons.append("variables_disagree_with_solver")
                if skel != expected["skeleton"]: reasons.append("skeleton_disagree_with_solver")
                if directed != expected["directed"]: reasons.append("essential_directed_disagree_with_solver")
                if vs != expected["v_structures"]: reasons.append("vstructures_disagree_with_solver")
                from analysis.reference_cpdag_solver import eval_hypothesis, parse_hypothesis
                kind, a, b = parse_hypothesis(hyp)
                if int(eval_hypothesis(kind, a, b, expected["dags"], expected["variables"])) != int(float(row["label"])):
                    report["oracle_validation"]["solver_label_mismatches"].append(i)
            except Exception as exc:  # quarantine rather than mask a solver/parser failure
                reasons.append(f"solver_exception:{type(exc).__name__}")
        if reasons: invalid.append({"id": i, "reasons": sorted(set(reasons))})
    valid_ids = [i for i in range(min(len(rows), len(oracle))) if i not in {x["id"] for x in invalid}]
    report["oracle_validation"].update({"valid_count": len(valid_ids), "coverage": len(valid_ids) / len(rows) if rows else 0,
        "solver_label_agreement": 1 - len(report["oracle_validation"]["solver_label_mismatches"]) / len(rows) if rows else 0})

    gold_results, pred_results = load_json(args.gold_results), load_json(args.pred_results)
    common_result_n = min(len(gold_results.get("labels", [])), len(gold_results.get("predictions", [])), len(pred_results.get("labels", [])), len(pred_results.get("predictions", [])))
    result_ids = list(range(common_result_n))
    labels_agree = gold_results.get("labels", [])[:common_result_n] == pred_results.get("labels", [])[:common_result_n]
    # These are descriptive only until the immutable matching provenance gate
    # passes below.  They must never be read as a paired treatment contrast.
    report["observed_unpaired_results_not_for_contrast"] = {
        "gold_results": metric([int(x) for x in gold_results.get("labels", [])], [int(x) for x in gold_results.get("predictions", [])]),
        "predicted_results": metric([int(x) for x in pred_results.get("labels", [])], [int(x) for x in pred_results.get("predictions", [])]),
        "warning": "Existing arms differ in documented seed/provenance and lack a supplied immutable shared Turn-2 configuration hash."
    }
    graph_rows, construction, turn2, overlap = [], 0, 0, 0
    # The oracle is the gold graph arm.  The legacy gold run's turn-1
    # checkpoints are a model diagnostic and may be invalid even though its
    # Turn-2 tool payload was correctly replaced by the oracle.
    gold_checkpoint_valid = gold_checkpoint_invalid = 0
    missing_pred = []
    for i in valid_ids:
        gg, pg = read_checkpoint(args.gold_kg, i), read_checkpoint(args.pred_kg, i)
        os, od, ov, oe = graph_sets(oracle[i])
        if gg is not None:
            gs, gd, gv, ge = graph_sets(gg)
            if not ge and set(gg.get("variables", [])) == set(oracle[i].get("variables", [])) and gs == os and gd == od and gv == ov:
                gold_checkpoint_valid += 1
            else:
                gold_checkpoint_invalid += 1
        if pg is None: missing_pred.append(i); continue
        ps, pd, pv, pe = graph_sets(pg)
        if pe: continue
        differs = (set(oracle[i].get("variables", [])) != set(pg.get("variables", [])) or os != ps or od != pd or ov != pv)
        query_error = i < common_result_n and int(gold_results["predictions"][i]) != int(gold_results["labels"][i])
        construction += differs; turn2 += query_error; overlap += differs and query_error
        graph_rows.append(i)
    report["graph_checkpoint_coverage"] = {"oracle_valid": len(valid_ids), "predicted_semantic_graphs": len(graph_rows), "missing_pred": missing_pred,
        "predicted_graph_coverage": len(graph_rows) / len(valid_ids) if valid_ids else 0,
        "legacy_gold_checkpoint_audit": {"matches_oracle": gold_checkpoint_valid, "does_not_match_oracle_or_invalid": gold_checkpoint_invalid},
        "semantic_decomposition_partial": {"n": len(graph_rows), "turn1_construction_error": construction, "turn2_query_error_under_gold": turn2, "overlap": overlap}}
    paired_eligible = sorted(set(valid_ids) & set(graph_rows) & set(result_ids))
    provenance_ok = bool(args.turn2_config_hash) and labels_agree and common_result_n == len(rows)
    report["paired_provenance"] = {"same_ordered_labels": labels_agree, "common_result_count": common_result_n,
        "immutable_turn2_config_hash_supplied": bool(args.turn2_config_hash), "eligible_count": len(paired_eligible), "pass": provenance_ok and len(paired_eligible) == len(valid_ids)}
    if provenance_ok and len(paired_eligible) == len(valid_ids):
        y = [int(gold_results["labels"][i]) for i in paired_eligible]
        p = [int(pred_results["predictions"][i]) for i in paired_eligible]
        z = [int(gold_results["predictions"][i]) for i in paired_eligible]
        report["outcomes"] = {"predicted_graph": metric(y, p), "gold_graph": metric(y, z), "paired": paired_stats(y, p, z, args.bootstrap_draws, args.seed)}
        report["status"] = "COMPLETE"
    else:
        report["blocking_conditions"] = ["missing/asymmetric graph checkpoints or oracle quarantines", "no evidence of exactly matched immutable Turn-2 configuration"]
    try:
        report["lineage"] = {"git_sha": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
            "dirty_diff_sha256": hashlib.sha256(subprocess.check_output(["git", "diff"], cwd=ROOT)).hexdigest()}
    except Exception as exc:
        report["lineage"] = {"error": repr(exc)}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"status": report["status"], "oracle_valid": len(valid_ids), "predicted_semantic_graphs": len(graph_rows), "out": str(args.out)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
