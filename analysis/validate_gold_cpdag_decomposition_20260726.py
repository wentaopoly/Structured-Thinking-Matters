#!/usr/bin/env python3
"""Offline audit for frozen n=128 matched gold-CPDAG decomposition runs.

This deliberately reads only persisted artifacts.  In particular, it does not
attempt to repair missing Turn-1 graphs or answers: primary accuracy is
fail-closed, while ordinary classification metrics are restricted to actual
parsed answers.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "datasets/corr2cause/test.csv"
ORACLE = ROOT / "analysis/oracle_cpdag_id.json"
LABEL_AUDIT = ROOT / "analysis/label_audit_results.json"
DATASET_SHA256 = "c7bc74205a19627a9c185258d04317a42b5ed9088dce9f98cbdb76f6ce9520be"
ORACLE_SHA256 = "970fe2d254a71c727280989cd01b8697db43239c9e2e56a188fd25203f80319e"
MODEL_REVISION = "fc05daec18b0a78c049392ed2e771dde82bdf654"
ARMS = ("predicted_graph", "gold_graph")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def json_digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, separators=(",", ":"), sort_keys=True).encode()).hexdigest()


def div(n: int | float, d: int | float) -> float:
    return n / d if d else 0.0


def _confusion(labels: list[int], predictions: list[int | None], *, fail_closed: bool) -> dict[str, int]:
    pairs = zip(labels, predictions) if fail_closed else ((y, p) for y, p in zip(labels, predictions) if p in (0, 1))
    c = Counter()
    for y, p in pairs:
        # The runner's fail-closed convention intentionally makes an absent
        # official-NO answer a synthetic FP and an absent YES answer an FN.
        if y == 1 and p == 1:
            c["tp"] += 1
        elif y == 0 and p == 0:
            c["tn"] += 1
        elif y == 1:
            c["fn"] += 1
        else:
            c["fp"] += 1
    return {k: c[k] for k in ("tn", "fp", "fn", "tp")}


def _class_metrics(labels: list[int], predictions: list[int | None], *, fail_closed: bool) -> dict[str, Any]:
    c = _confusion(labels, predictions, fail_closed=fail_closed)
    tn, fp, fn, tp = (c[k] for k in ("tn", "fp", "fn", "tp"))
    yes_precision, yes_recall = div(tp, tp + fp), div(tp, tp + fn)
    no_precision, no_recall = div(tn, tn + fn), div(tn, tn + fp)
    yes_f1 = div(2 * yes_precision * yes_recall, yes_precision + yes_recall)
    no_f1 = div(2 * no_precision * no_recall, no_precision + no_recall)
    actual = sum(p in (0, 1) for p in predictions)
    denominator = len(labels) if fail_closed else actual
    correct = tp + tn
    return {
        "n": denominator,
        "n_actual_answers": actual,
        "missing_answers": len(labels) - actual,
        "accuracy": div(correct, denominator),
        "yes_precision": yes_precision,
        "yes_recall": yes_recall,
        "yes_f1": yes_f1,
        "no_precision": no_precision,
        "no_recall": no_recall,
        "no_f1": no_f1,
        "macro_f1": (yes_f1 + no_f1) / 2,
        "confusion": c,
    }


def runner_metric(labels: list[int], predictions: list[int | None]) -> dict[str, Any]:
    """Exact metric schema used by the authoritative 20260724 runner."""
    c = _confusion(labels, predictions, fail_closed=True)
    tn, fp, fn, tp = (c[k] for k in ("tn", "fp", "fn", "tp"))
    p1, r1 = div(tp, tp + fp), div(tp, tp + fn)
    p0, r0 = div(tn, tn + fn), div(tn, tn + fp)
    f1, f0 = div(2 * p1 * r1, p1 + r1), div(2 * p0 * r0, p0 + r0)
    n_parsed = sum(p in (0, 1) for p in predictions)
    return {
        "n_total": len(labels), "n_parsed": n_parsed, "parse_failures": len(labels) - n_parsed,
        "accuracy_all_records": div(tp + tn, len(labels)),
        "accuracy_parsed_only": div(sum(y == p for y, p in zip(labels, predictions) if p in (0, 1)), n_parsed),
        "macro_f1": (f0 + f1) / 2, "yes_precision": p1, "yes_recall": r1,
        "yes_f1": f1, "yes_prevalence": div(sum(labels), len(labels)), "confusion": c,
    }


def transitions(records: list[dict[str, Any]]) -> dict[str, int]:
    pred_ok = [r["predicted_graph_answer"] == r["label"] for r in records]
    gold_ok = [r["gold_graph_answer"] == r["label"] for r in records]
    return {
        "rescued_by_gold": sum(not p and g for p, g in zip(pred_ok, gold_ok)),
        "degraded_by_gold": sum(p and not g for p, g in zip(pred_ok, gold_ok)),
        "both_correct": sum(p and g for p, g in zip(pred_ok, gold_ok)),
        "both_wrong_or_unparsed": sum(not p and not g for p, g in zip(pred_ok, gold_ok)),
    }


def _same(a: Any, b: Any) -> bool:
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(float(a), float(b), rel_tol=1e-12, abs_tol=1e-12)
    if isinstance(a, dict) and isinstance(b, dict):
        return set(a) == set(b) and all(_same(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    return a == b


def _read_json(path: Path, errors: list[str]) -> Any:
    try:
        return json.loads(path.read_text())
    except Exception as exc:  # report all other independently checkable faults
        errors.append(f"artifact_unreadable:{path.name}:{exc}")
        return None


def _turn1_error(record: dict[str, Any]) -> bool | None:
    turn1 = record.get("turn1")
    if not isinstance(turn1, dict):
        return None
    if "well_formed" in turn1 and "exact_graph_equals_gold" in turn1:
        return not bool(turn1["well_formed"]) or not bool(turn1["exact_graph_equals_gold"])
    # Compatibility with the n=64 reports, retaining the same semantics.
    if "valid" in turn1 and "semantic_equals_gold" in turn1:
        return not bool(turn1["valid"]) or not bool(turn1["semantic_equals_gold"])
    return None


def report_views(records: list[dict[str, Any]]) -> dict[str, Any]:
    labels = [r["label"] for r in records]
    pred = [r["predicted_graph_answer"] for r in records]
    gold = [r["gold_graph_answer"] for r in records]
    available = [r.get("predicted_graph") is not None for r in records]
    paired = [r for r in records if r.get("predicted_graph") is not None and r["predicted_graph_answer"] in (0, 1) and r["gold_graph_answer"] in (0, 1)]
    paired_labels = [r["label"] for r in paired]
    construction = [_turn1_error(r) for r in records]
    errors = [e for r in records for e in (r.get("turn1", {}).get("errors", []) if isinstance(r.get("turn1"), dict) else [])]
    missing_pred_no = [r["idx"] for r in records if r.get("predicted_graph") is None and r["label"] == 0]
    per_arm = {}
    for arm, answers in (("predicted_graph", pred), ("gold_graph", gold)):
        prompt_available = available if arm == "predicted_graph" else [True] * len(records)
        per_arm[arm] = {
            "turn2_prompt_availability": {"n_available": sum(prompt_available), "coverage": div(sum(prompt_available), len(records))},
            "answer_availability": {"n_actual_answers": sum(x in (0, 1) for x in answers), "coverage_all_records": div(sum(x in (0, 1) for x in answers), len(records))},
            "all_record_fail_closed": _class_metrics(labels, answers, fail_closed=True),
            "ordinary_parsed_answer_metrics": _class_metrics(labels, answers, fail_closed=False),
        }
    return {
        "coverage": {"turn1_predicted_graph_available": {"n": sum(available), "coverage": div(sum(available), len(records))},
                     "gold_turn2_prompt_available": {"n": len(records), "coverage": 1.0}},
        "per_arm": per_arm,
        "paired_prompts_and_answers": {
            "n": len(paired), "coverage_all_records": div(len(paired), len(records)),
            "predicted_graph": _class_metrics(paired_labels, [r["predicted_graph_answer"] for r in paired], fail_closed=False),
            "gold_graph": _class_metrics(paired_labels, [r["gold_graph_answer"] for r in paired], fail_closed=False),
        },
        "prediction_differences": {"n_both_answers": len(paired), "different": sum(r["predicted_graph_answer"] != r["gold_graph_answer"] for r in paired),
                                   "same": sum(r["predicted_graph_answer"] == r["gold_graph_answer"] for r in paired)},
        "correctness_transitions": transitions(records),
        "turn1": {"well_formed": sum(isinstance(r.get("turn1"), dict) and bool(r["turn1"].get("well_formed", r["turn1"].get("valid", False))) for r in records),
                  "exact_gold": sum(isinstance(r.get("turn1"), dict) and bool(r["turn1"].get("exact_graph_equals_gold", r["turn1"].get("semantic_equals_gold", False))) for r in records),
                  "construction_errors": sum(x is True for x in construction), "construction_error_unknown": sum(x is None for x in construction),
                  "error_codes": dict(sorted(Counter(errors).items()))},
        "parse_and_retry": {"predicted_parsed": sum(x in (0, 1) for x in pred), "gold_parsed": sum(x in (0, 1) for x in gold),
                            "predicted_retry_records": sum(r.get("predicted_turn2_attempts") == 2 for r in records),
                            "gold_retry_records": sum(r.get("gold_turn2_attempts") == 2 for r in records),
                            "predicted_total_attempts": sum(r.get("predicted_turn2_attempts", 0) for r in records),
                            "gold_total_attempts": sum(r.get("gold_turn2_attempts", 0) for r in records)},
        "runner_predicted_class_metric_warning": {
            "missing_predicted_graph_count": len(records) - sum(available),
            "official_no_missing_predicted_graph_ids": missing_pred_no,
            "raw_runner_class_metrics_are_synthetic_fail_as_error": bool(len(records) - sum(available)),
            "interpretation": "A missing predicted graph has no predicted Turn-2 answer. The runner's fail-closed confusion counts a missing official-NO case as FP; it is not an ordinary parsed-answer false positive.",
        },
    }


def _sensitivity(records: list[dict[str, Any]], audit: dict[str, Any]) -> dict[str, Any] | None:
    present = [r for r in records if r["idx"] == 984]
    if not present:
        return None
    ref = next((x for x in audit.get("records", []) if x.get("idx") == 984), None)
    retained = [r for r in records if r["idx"] != 984]
    return {"excluded_idx": 984, "official_label": present[0]["label"], "reference_solver_record": ref,
            "n_after_exclusion": len(retained), "views": report_views(retained)}


def validate_run(run_dir: Path, rows: list[dict[str, str]], oracle: list[Any], audit: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    paths = {name: run_dir / name for name in ("frozen_plan.json", "results.json", "summary.json", "tier_decision.json")}
    artifacts = {name: _read_json(path, errors) for name, path in paths.items()}
    hashes = {str(path.resolve()): sha256(path) for path in paths.values() if path.is_file()}
    plan, results, summary, decision = (artifacts[n] for n in ("frozen_plan.json", "results.json", "summary.json", "tier_decision.json"))
    records: list[dict[str, Any]] = []
    if not all(isinstance(x, dict) for x in (plan, results, summary, decision)):
        return {"run_dir": str(run_dir.resolve()), "validation_errors": errors, "input_artifact_sha256": hashes, "outcome_evidence": False}
    records_value = results.get("records")
    if not isinstance(records_value, list):
        errors.append("results.records_not_list")
    else:
        records = records_value
    if plan.get("status") != "FROZEN_BEFORE_MODEL_OUTCOMES": errors.append("frozen_plan.status")
    if plan.get("dataset_sha256") != DATASET_SHA256: errors.append("frozen_plan.dataset_sha256")
    if plan.get("oracle_sha256") != ORACLE_SHA256: errors.append("frozen_plan.oracle_sha256")
    revision = str(plan.get("decoder", {}).get("model_revision", ""))
    # The original runner records its eight-character pinned revision by
    # default; later invocations may preserve the full immutable revision.
    if len(revision) < 8 or not MODEL_REVISION.startswith(revision): errors.append("frozen_plan.model_revision")
    if decision.get("selected_tier") != 128: errors.append("tier_decision.selected_tier_not_128")
    if not decision.get("frozen_before_answer_metrics"): errors.append("tier_decision.not_frozen_before_answer_metrics")
    if summary.get("status") != "COMPLETE_DESCRIPTIVE_PILOT": errors.append("summary.status_not_complete_descriptive")
    if summary.get("selected_tier") != 128: errors.append("summary.selected_tier_not_128")
    if summary.get("n") != 128: errors.append("summary.n_not_128")
    expected_ids = plan.get("tier_ids", {}).get("128") if isinstance(plan.get("tier_ids"), dict) else None
    observed_ids = [r.get("idx") for r in records if isinstance(r, dict)]
    if not isinstance(expected_ids, list) or observed_ids != expected_ids or len(observed_ids) != 128 or len(set(observed_ids)) != len(observed_ids):
        errors.append("record_ids_not_exact_ordered_unique_frozen_128")
    if summary.get("record_ids_exact_frozen_match") is not True: errors.append("summary.record_ids_exact_frozen_match")
    for pos, record in enumerate(records):
        if not isinstance(record, dict): errors.append(f"record[{pos}].not_object"); continue
        for key in ("idx", "label", "predicted_graph", "gold_graph", "predicted_graph_answer", "gold_graph_answer",
                    "predicted_turn2_attempts", "gold_turn2_attempts", "turn1", "turn1_construction_error",
                    "predicted_turn2_error", "gold_turn2_error", "overlap_construction_and_gold_turn2"):
            if key not in record: errors.append(f"record[{pos}].missing_{key}")
        idx = record.get("idx")
        if type(idx) is not int or not 0 <= idx < len(rows): errors.append(f"record[{pos}].idx"); continue
        label = int(float(rows[idx]["label"]))
        if type(record.get("label")) is not int or record.get("label") != label: errors.append(f"record[{pos}].label_dataset_mismatch")
        if record.get("gold_graph") != oracle[idx]: errors.append(f"record[{pos}].gold_graph_oracle_mismatch")
        for key in ("predicted_graph_answer", "gold_graph_answer"):
            value = record.get(key)
            if not (value is None or (type(value) is int and value in (0, 1))): errors.append(f"record[{pos}].{key}_invalid")
        p, g = record.get("predicted_graph_answer"), record.get("gold_graph_answer")
        if record.get("predicted_turn2_error") != (p is None or p != label): errors.append(f"record[{pos}].predicted_turn2_error")
        if record.get("gold_turn2_error") != (g is None or g != label): errors.append(f"record[{pos}].gold_turn2_error")
        for key in ("turn1_construction_error", "predicted_turn2_error", "gold_turn2_error", "overlap_construction_and_gold_turn2"):
            if type(record.get(key)) is not bool: errors.append(f"record[{pos}].{key}_not_bool")
        built = _turn1_error(record)
        if built is None: errors.append(f"record[{pos}].turn1_schema")
        elif record.get("turn1_construction_error") != built: errors.append(f"record[{pos}].turn1_construction_error")
        if record.get("overlap_construction_and_gold_turn2") != (bool(built) and (g is None or g != label)): errors.append(f"record[{pos}].overlap_construction_and_gold_turn2")
        pa, ga = record.get("predicted_turn2_attempts"), record.get("gold_turn2_attempts")
        if not isinstance(pa, int) or pa not in (0, 1, 2): errors.append(f"record[{pos}].predicted_turn2_attempts")
        if not isinstance(ga, int) or ga not in (1, 2): errors.append(f"record[{pos}].gold_turn2_attempts")
        if record.get("predicted_graph") is None and pa != 0: errors.append(f"record[{pos}].missing_predicted_graph_attempts")
        if record.get("predicted_graph") is not None and pa == 0: errors.append(f"record[{pos}].predicted_graph_no_attempt")
    if len(records) == 128 and all(isinstance(r, dict) and r.get("label") in (0, 1) for r in records):
        labels = [r["label"] for r in records]; answers = {a: [r[f"{a}_answer"] for r in records] for a in ARMS}
        expected_decomp = {"turn1_construction_error": sum(bool(r.get("turn1_construction_error")) for r in records),
                           "predicted_turn2_error": sum(bool(r.get("predicted_turn2_error")) for r in records),
                           "gold_turn2_error": sum(bool(r.get("gold_turn2_error")) for r in records),
                           "overlap_construction_and_gold_turn2": sum(bool(r.get("overlap_construction_and_gold_turn2")) for r in records)}
        if not isinstance(summary.get("decomposition"), dict) or any(summary["decomposition"].get(k) != v for k, v in expected_decomp.items()): errors.append("summary.decomposition_bookkeeping")
        for arm in ARMS:
            if not _same(summary.get("metrics", {}).get(arm), runner_metric(labels, answers[arm])): errors.append(f"summary.metrics.{arm}")
    views = report_views(records) if records and all(isinstance(r, dict) and r.get("label") in (0, 1) for r in records) else None
    incomplete = any(x in (None,) for r in records if isinstance(r, dict) for x in (r.get("gold_graph_answer"),))
    # A missing answer after an available predicted prompt is also incomplete.
    incomplete = incomplete or any(r.get("predicted_graph") is not None and r.get("predicted_graph_answer") is None for r in records if isinstance(r, dict))
    return {"run_dir": str(run_dir.resolve()), "validation_errors": errors, "input_artifact_sha256": hashes,
            "outcome_evidence": not errors and not incomplete, "incomplete_outcomes": incomplete,
            "reporting_views": views, "idx984_sensitivity": _sensitivity(records, audit) if views else None,
            "record_ids_sha256": json_digest(observed_ids), "frozen_128_ids_sha256": json_digest(expected_ids) if isinstance(expected_ids, list) else None}


def cross_seed(runs: list[dict[str, Any]], raw_runs: list[list[dict[str, Any]]]) -> dict[str, Any] | None:
    if len(runs) != 2 or any(not records for records in raw_runs): return None
    a, b = raw_runs
    ids_a, ids_b = [r["idx"] for r in a], [r["idx"] for r in b]
    result: dict[str, Any] = {"identical_ordered_ids": ids_a == ids_b}
    if ids_a != ids_b:
        result["error"] = "two_seed_record_ids_differ"
        return result
    ca, cb = {r["idx"] for r in a if r.get("turn1_construction_error")}, {r["idx"] for r in b if r.get("turn1_construction_error")}
    result["construction_errors"] = {"seed_a": len(ca), "seed_b": len(cb), "overlap": len(ca & cb), "jaccard": div(len(ca & cb), len(ca | cb))}
    arms = {}
    for arm in ARMS:
        aa, bb = [r[f"{arm}_answer"] for r in a], [r[f"{arm}_answer"] for r in b]
        labels = [r["label"] for r in a]
        both = [(x, y) for x, y in zip(aa, bb) if x in (0, 1) and y in (0, 1)]
        exact_a = [r.get("predicted_graph") == r.get("gold_graph") for r in a] if arm == "predicted_graph" else [True] * len(a)
        exact_b = [r.get("predicted_graph") == r.get("gold_graph") for r in b] if arm == "predicted_graph" else [True] * len(b)
        arms[arm] = {"seed_a_all_record": _class_metrics(labels, aa, fail_closed=True), "seed_b_all_record": _class_metrics(labels, bb, fail_closed=True),
                     "answer_agreement": sum(x == y for x, y in both), "answer_disagreement": sum(x != y for x, y in both), "both_answers": len(both),
                     "parse_coverage": {"seed_a": div(sum(x in (0, 1) for x in aa), len(a)), "seed_b": div(sum(x in (0, 1) for x in bb), len(b))},
                     "exact_graph_match_agreement": {"both_exact": sum(x and y for x, y in zip(exact_a, exact_b)), "both_not_exact": sum(not x and not y for x, y in zip(exact_a, exact_b)), "different": sum(x != y for x, y in zip(exact_a, exact_b))}}
    result["per_arm"] = arms
    return result


def atomic_write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temp.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    temp.replace(path)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run_dirs", nargs="+", type=Path, help="completed runner output directories (one or two)")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--allow-incomplete", action="store_true", help="inspection only: permit incomplete outcomes, never label them outcome evidence")
    args = ap.parse_args(argv)
    if len(args.run_dirs) > 2: ap.error("at most two runs may be compared")
    rows = list(csv.DictReader(DATASET.open()))
    oracle = json.loads(ORACLE.read_text()); audit = json.loads(LABEL_AUDIT.read_text())
    if sha256(DATASET) != DATASET_SHA256 or sha256(ORACLE) != ORACLE_SHA256: raise RuntimeError("canonical dataset/oracle hash mismatch")
    audits = [validate_run(d, rows, oracle, audit) for d in args.run_dirs]
    raw = []
    for d in args.run_dirs:
        data = _read_json(d / "results.json", [])
        raw.append(data.get("records", []) if isinstance(data, dict) and isinstance(data.get("records"), list) else [])
    comparison = cross_seed(audits, raw)
    if comparison and comparison.get("error"):
        audits[0]["validation_errors"].append(comparison["error"])
    output = {"validator": str(Path(__file__).resolve()), "validator_input_sha256": {str(DATASET.resolve()): sha256(DATASET), str(ORACLE.resolve()): sha256(ORACLE), str(LABEL_AUDIT.resolve()): sha256(LABEL_AUDIT)},
              "runs": audits, "cross_seed_comparison": comparison, "allow_incomplete": args.allow_incomplete}
    any_errors = any(r["validation_errors"] for r in audits)
    incomplete = any(r.get("incomplete_outcomes") for r in audits)
    output["outcome_evidence"] = not any_errors and not incomplete
    if incomplete and args.allow_incomplete: output["outcome_evidence"] = False; output["inspection_note"] = "--allow-incomplete was used; this JSON is not outcome evidence."
    atomic_write(args.out, output)
    print(json.dumps({"out": str(args.out.resolve()), "outcome_evidence": output["outcome_evidence"], "validation_errors": sum(len(r["validation_errors"]) for r in audits)}, sort_keys=True))
    return 1 if any_errors or (incomplete and not args.allow_incomplete) else 0


if __name__ == "__main__":
    raise SystemExit(main())
