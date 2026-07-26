#!/usr/bin/env python3
"""Strict local recomputation for matched gold-CPDAG pilot raw records."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

SOLVER_DATASET_CONFLICT_IDS = (115, 321, 458, 553, 631, 705, 731, 779, 788, 794, 810, 869, 920, 950, 983, 984, 1056, 1134)


def div(a: int | float, b: int | float) -> float:
    return a / b if b else 0.0


def arm_metric(labels: list[int], preds: list[int | None]) -> dict:
    n = len(labels); valid = [p in (0, 1) for p in preds]
    # Fail closed for primary all-record metrics: an unparsed YES is an FN and
    # an unparsed NO is an FP.  This prevents parse failures inflating F1.
    tn = sum(y == 0 and p == 0 for y, p in zip(labels, preds)); fp = sum(y == 0 and p != 0 for y, p in zip(labels, preds))
    fn = sum(y == 1 and p != 1 for y, p in zip(labels, preds)); tp = sum(y == 1 and p == 1 for y, p in zip(labels, preds))
    p1, r1 = div(tp, tp + fp), div(tp, tp + fn); p0, r0 = div(tn, tn + fn), div(tn, tn + fp)
    yes_f1, no_f1 = div(2 * p1 * r1, p1 + r1), div(2 * p0 * r0, p0 + r0)
    return {"n_total": n, "n_parsed": sum(valid), "parse_failures": n - sum(valid),
            "accuracy_all_records": div(tp + tn, n), "accuracy_parsed_only": div(sum(y == p for y, p in zip(labels, preds) if p in (0, 1)), sum(valid)) if valid else 0.0,
            "macro_f1": (yes_f1 + no_f1) / 2, "yes_precision": p1, "yes_recall": r1, "yes_f1": yes_f1, "no_f1": no_f1,
            "true_yes_prevalence": div(sum(labels), n),
            "predicted_yes_prevalence_all_records": div(sum(p == 1 for p in preds), n),
            "predicted_yes_prevalence_parsed": div(sum(p == 1 for p in preds), sum(valid)),
            "confusion": {"tn": tn, "fp": fp, "fn": fn, "tp": tp}}


def transitions(records: list[dict]) -> dict:
    pred_ok = [r["predicted_graph_answer"] == r["label"] for r in records]
    gold_ok = [r["gold_graph_answer"] == r["label"] for r in records]
    return {"rescued_by_gold": sum(not p and g for p, g in zip(pred_ok, gold_ok)),
            "degraded_by_gold": sum(p and not g for p, g in zip(pred_ok, gold_ok)),
            "both_correct": sum(p and g for p, g in zip(pred_ok, gold_ok)),
            "both_wrong_or_unparsed": sum(not p and not g for p, g in zip(pred_ok, gold_ok))}


def synthetic_check() -> None:
    rs = [{"label": 1, "predicted_graph_answer": 0, "gold_graph_answer": 1}, {"label": 0, "predicted_graph_answer": 0, "gold_graph_answer": 1}, {"label": 1, "predicted_graph_answer": 1, "gold_graph_answer": 1}, {"label": 0, "predicted_graph_answer": None, "gold_graph_answer": None}]
    assert transitions(rs) == {"rescued_by_gold": 1, "degraded_by_gold": 1, "both_correct": 1, "both_wrong_or_unparsed": 1}
    m = arm_metric([1, 0, 1, 0], [None, None, 1, 0])
    assert m["n_total"] == 4 and m["n_parsed"] == 2 and m["parse_failures"] == 2
    assert m["confusion"] == {"tn": 1, "fp": 1, "fn": 1, "tp": 1}
    assert m["true_yes_prevalence"] == .5 and m["predicted_yes_prevalence_all_records"] == .25 and m["yes_f1"] == .5 and m["macro_f1"] == .5


def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--results", required=True); ap.add_argument("--tier-decision", required=True); ap.add_argument("--frozen-plan", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args(); synthetic_check()
    records = json.loads(Path(a.results).read_text())["records"]; decision = json.loads(Path(a.tier_decision).read_text()); plan = json.loads(Path(a.frozen_plan).read_text())
    labels = [r["label"] for r in records]; pred = [r["predicted_graph_answer"] for r in records]; gold = [r["gold_graph_answer"] for r in records]
    selected = decision.get("selected_tier")
    observed_ids = [r["idx"] for r in records]
    expected_ids = plan["tier_ids"].get(str(selected), []) if selected is not None else plan["smoke_ids"]
    exact_ids = observed_ids == expected_ids and len(set(observed_ids)) == len(observed_ids)
    parsed_everywhere = all(p in (0, 1) and g in (0, 1) for p, g in zip(pred, gold))
    gold_parse_complete = all(g in (0, 1) for g in gold)
    predicted_parse_complete_where_prompt_existed = all(
        r.get("predicted_graph") is None or r["predicted_graph_answer"] in (0, 1)
        for r in records
    )
    decision_valid = bool(decision.get("frozen_before_answer_metrics")) and selected in plan["tier_candidates"]
    complete = selected is not None and exact_ids and decision_valid and gold_parse_complete and predicted_parse_complete_where_prompt_existed
    conflict_ids = set(SOLVER_DATASET_CONFLICT_IDS); smoke_ids = set(plan["smoke_ids"]); selected_ids = set(plan["tier_ids"].get(str(selected), [])) if selected else set()
    solver_consistent = [r for r in records if r["idx"] not in conflict_ids]
    slabels = [r["label"] for r in solver_consistent]; spred = [r["predicted_graph_answer"] for r in solver_consistent]; sgold = [r["gold_graph_answer"] for r in solver_consistent]
    conflicts_present = [r for r in records if r["idx"] in conflict_ids]
    gold_matches_solver_on_conflicts = sum(r["gold_graph_answer"] in (0, 1) and r["gold_graph_answer"] != r["label"] for r in conflicts_present)
    result = {"status": "COMPLETE_PILOT" if complete else "INCOMPLETE", "n_records": len(records), "selected_tier": selected,
              "parsed_everywhere_after_retry": parsed_everywhere,
              "gold_parse_complete": gold_parse_complete,
              "predicted_parse_complete_where_prompt_existed": predicted_parse_complete_where_prompt_existed,
              "record_id_validation": {"exact_ordered_match_to_frozen_tier": exact_ids, "unique": len(set(observed_ids)) == len(observed_ids),
                                       "observed_ids_sha256": hashlib.sha256(json.dumps(observed_ids, separators=(",", ":")).encode()).hexdigest(),
                                       "expected_ids_sha256": hashlib.sha256(json.dumps(expected_ids, separators=(",", ":")).encode()).hexdigest()},
              "decision_validation": {"frozen_before_answer_metrics": bool(decision.get("frozen_before_answer_metrics")),
                                      "selected_tier_in_frozen_candidates": selected in plan["tier_candidates"]},
              "metrics": {"predicted_graph": arm_metric(labels, pred), "gold_graph": arm_metric(labels, gold)},
              "gold_graph_transition_counts": transitions(records),
              "solver_dataset_label_conflicts": {"frozen_ids": list(SOLVER_DATASET_CONFLICT_IDS), "frozen_ids_sha256": hashlib.sha256(json.dumps(list(SOLVER_DATASET_CONFLICT_IDS), separators=(",", ":")).encode()).hexdigest(),
                                                 "n_total": len(SOLVER_DATASET_CONFLICT_IDS), "n_in_smoke": len(conflict_ids & smoke_ids), "n_in_selected_tier": len(conflict_ids & selected_ids), "n_in_records": len(conflicts_present),
                                                 "gold_answer_matches_independent_solver_not_dataset_label": gold_matches_solver_on_conflicts,
                                                 "interpretation": "Primary metrics use frozen benchmark labels. The sensitivity view excludes these known solver-vs-dataset conflicts; conflict gold answers are not categorized as pure Turn-2 model errors."},
              "solver_consistent_subset_sensitivity": {"n": len(solver_consistent), "excluded_conflict_ids": sorted(r["idx"] for r in conflicts_present), "metrics": {"predicted_graph": arm_metric(slabels, spred), "gold_graph": arm_metric(slabels, sgold)}, "gold_graph_transition_counts": transitions(solver_consistent)},
              "raw_results": str(Path(a.results).resolve()), "tier_decision": str(Path(a.tier_decision).resolve()), "frozen_plan": str(Path(a.frozen_plan).resolve()),
              "validation": {"synthetic_confusion_cases": "passed", "rule": "COMPLETE_PILOT requires an eligible selected tier, exact frozen ordered IDs, all gold answers parsed, and all predicted answers parsed wherever a valid predicted graph produced a Turn-2 prompt. Upstream Turn-1 construction failures remain fail-closed substantive outcomes."}}
    Path(a.out).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"status": result["status"], "n_records": len(records), "selected_tier": selected}, sort_keys=True)); return 0


if __name__ == "__main__":
    raise SystemExit(main())
