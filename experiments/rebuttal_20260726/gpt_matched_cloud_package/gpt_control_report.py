#!/usr/bin/env python3
"""Offline validator and fixed-denominator report for Corr2Cause controls."""
from __future__ import annotations
import argparse, hashlib, json, math, random
from pathlib import Path

from gpt_control_freeze import balanced, full
from gpt_control_protocol import ARMS_AUTO_FORCED, ARMS_PROSE, REASONING_EFFORT, TURN1_MAX_OUTPUT_TOKENS, TURN2_MAX_OUTPUT_TOKENS, parse_structured_turn1
from gpt_matched_common import atomic_json, canonical, sha256_file
from gpt_matched_runner import final_answer

def safe(a, b): return a / b if b else 0.0
def classify(gold, pred):
    """Fail closed: only parsed 0/1 answers can contribute a correct item."""
    tn = fp = fn = tp = 0; invalid_gold_yes = invalid_gold_no = 0
    for y, p in zip(gold, pred):
        if p not in (0, 1):
            if y: invalid_gold_yes += 1
            else: invalid_gold_no += 1
        elif y == 0 and p == 0: tn += 1
        elif y == 0: fp += 1
        elif p == 0: fn += 1
        else: tp += 1
    precision, recall = safe(tp, tp + fp), safe(tp, sum(y == 1 for y in gold))
    f1 = safe(2 * precision * recall, precision + recall)
    parsed = tn + fp + fn + tp; invalid = invalid_gold_yes + invalid_gold_no
    return {"n_fixed_denominator": len(gold), "accuracy_fail_closed": safe(tn + tp, len(gold)), "parsed_coverage": safe(parsed, len(gold)), "invalid_total": invalid, "invalid_gold_yes": invalid_gold_yes, "invalid_gold_no": invalid_gold_no, "yes_precision": precision, "yes_recall": recall, "yes_f1": f1, "yes_prediction_count": tp + fp, "no_collapse_status": "RESOLVED" if recall >= .5 else "NOT_RESOLVED", "parsed_only": {"n": parsed, "accuracy": safe(tn + tp, parsed), "confusion": {"gold_no_pred_no": tn, "gold_no_pred_yes": fp, "gold_yes_pred_no": fn, "gold_yes_pred_yes": tp}}}
def correct(prediction, gold): return prediction in (0, 1) and prediction == gold
def mcnemar(left, right, gold):
    b = sum(not correct(a, y) and correct(z, y) for a, z, y in zip(left, right, gold)); c = sum(correct(a, y) and not correct(z, y) for a, z, y in zip(left, right, gold)); n = b + c
    tail = sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n if n else .5
    return {"left_wrong_right_right": b, "left_right_right_wrong": c, "exact_two_sided_p": min(1., 2 * tail)}
def bootstrap(left, right, gold, draws=20000):
    rng = random.Random(20260727); n = len(gold); values = []
    for _ in range(draws):
        delta = 0
        for _index in range(n):
            i = rng.randrange(n)
            delta += correct(right[i], gold[i]) - correct(left[i], gold[i])
        values.append(delta / n)
    values.sort(); return {"seed": 20260727, "draws": draws, "accuracy_difference_right_minus_left_95pct": [values[int(.025 * (draws - 1))], values[int(.975 * (draws - 1))]]}

def load_events(path):
    events = [json.loads(line) for line in path.read_text().splitlines() if line]
    if [x.get("sequence") for x in events] != list(range(1, len(events) + 1)): raise ValueError("ledger sequence is non-contiguous")
    return events
def by_key(events, model, eid, arm, turn=None):
    return [e for e in events if e.get("model") == model and e.get("example_id") == eid and e.get("arm") == arm and (turn is None or e.get("turn") == turn)]
def first_response(events): return next((e.get("raw_response") for e in reversed(events) if e.get("event") == "response"), None)
def terminal(events): return next((e for e in reversed(events) if e.get("event") == "arm_terminal"), None)

def validate_arm(events, control, model, example, arm):
    eid = example["example_id"]; arm_events = by_key(events, model, eid, arm)
    starts = [x for x in arm_events if x.get("event") == "request_started"]
    errors = []
    for turn in sorted({x.get("turn") for x in starts}):
        attempts = [x.get("attempt") for x in by_key(events, model, eid, arm, turn) if x.get("event") == "request_started"]
        if attempts != list(range(1, len(attempts) + 1)) or len(attempts) > 5: errors.append(f"turn {turn}: logical attempts invalid")
    response_models = [x.get("response_model") for x in arm_events if x.get("event") == "response"]
    term = terminal(arm_events)
    pred = None
    if term and term.get("status") == "complete":
        pred = term.get("prediction")
        if pred not in (0, 1) or final_answer(term.get("final_text", "")) != pred: errors.append("terminal parser/prediction mismatch")
    elif not term or term.get("status") not in {"protocol_error", "transport_error"}: errors.append("no terminal arm event")
    t1, t2 = first_response(by_key(events, model, eid, arm, 1)), first_response(by_key(events, model, eid, arm, 2))
    if control == "auto-forced" or arm == "Structured":
        if t1:
            try: parse_structured_turn1(t1)
            except Exception as error:
                if term and term.get("status") == "complete": errors.append(f"invalid structured turn 1: {error}")
        if term and term.get("status") == "complete" and not t2: errors.append("complete structured arm lacks turn 2")
    elif arm == "DirectPC":
        if term and term.get("status") == "complete" and (not t1 or t2): errors.append("direct must have only successful turn 1")
    elif arm == "TwoTurnProsePC" and term and term.get("status") == "complete" and (not t1 or not t2): errors.append("two-turn prose lacks a turn")
    for event in starts:
        request = event.get("request", {})
        if request.get("model") != model or request.get("reasoning") != {"effort": REASONING_EFFORT} or request.get("max_output_tokens") not in {TURN1_MAX_OUTPUT_TOKENS, TURN2_MAX_OUTPUT_TOKENS}: errors.append("request config drift")
        if hashlib.sha256(canonical(request).encode()).hexdigest() != event.get("request_sha256"): errors.append("request hash drift")
    return pred if not errors else None, errors, response_models

def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--results", type=Path, required=True); parser.add_argument("--manifest", type=Path, required=True); parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(); run = json.loads((args.results / "run.json").read_text()); control = run.get("control"); model = run.get("model")
    rows = full(args.manifest) if control == "auto-forced" else balanced(args.manifest); arms = ARMS_AUTO_FORCED if control == "auto-forced" else ARMS_PROSE
    expected = hashlib.sha256(canonical([x["example_id"] for x in rows]).encode()).hexdigest()
    if run.get("manifest_sha256") != sha256_file(args.manifest) or run.get("selected_ids_sha256") != expected or tuple(run.get("arms", ())) != arms: raise SystemExit("run/manifest/control provenance drift")
    events = load_events(args.results / "raw_events.jsonl"); errors = []; records = {arm: [] for arm in arms}; models = set()
    compliance = {arm: {"turn1_response_count": 0, "exactly_one_valid_CausalAnalysis_call_count": 0, "turn2_final_answer_count": 0} for arm in arms} if control == "auto-forced" else {}
    for example in rows:
        for arm in arms:
            pred, arm_errors, response_models = validate_arm(events, control, model, example, arm); models.update(x for x in response_models if x)
            if arm_errors: errors.append(f'{example["example_id"]}/{arm}: ' + "; ".join(arm_errors))
            records[arm].append(pred)
            if control == "auto-forced":
                t1 = first_response(by_key(events, model, example["example_id"], arm, 1))
                t2 = first_response(by_key(events, model, example["example_id"], arm, 2))
                if t1:
                    compliance[arm]["turn1_response_count"] += 1
                    try: parse_structured_turn1(t1); compliance[arm]["exactly_one_valid_CausalAnalysis_call_count"] += 1
                    except Exception: pass
                if t2:
                    try: final_answer(t2.get("output_text", "")); compliance[arm]["turn2_final_answer_count"] += 1
                    except Exception: pass
        if control == "auto-forced":
            auto = [e for e in by_key(events, model, example["example_id"], "Auto", 1) if e.get("event") == "request_started"]
            forced = [e for e in by_key(events, model, example["example_id"], "Forced", 1) if e.get("event") == "request_started"]
            if auto and forced:
                a, f = auto[0].get("request", {}), forced[0].get("request", {})
                a_without_choice, f_without_choice = {k: v for k, v in a.items() if k != "tool_choice"}, {k: v for k, v in f.items() if k != "tool_choice"}
                if a.get("tool_choice") != "auto" or f.get("tool_choice") != {"type": "function", "name": "CausalAnalysis"} or a_without_choice != f_without_choice:
                    errors.append(example["example_id"] + ": auto/forced Turn-1 requests differ beyond tool_choice")
    # The primary comparison is rejected rather than silently filtered if any response
    # has a different returned model ID or the ledger protocol is invalid.
    if len(models) != 1: errors.append("response model IDs are not exactly one nonempty value: " + repr(sorted(models)))
    gold = [x["gold_label"] for x in rows]
    metrics = {arm: classify(gold, records[arm]) for arm in arms}
    pairs = {}
    comparisons = (("Auto", "Forced"),) if control == "auto-forced" else (("DirectPC", "TwoTurnProsePC"), ("DirectPC", "Structured"), ("TwoTurnProsePC", "Structured"))
    for left, right in comparisons: pairs[f"{right}_minus_{left}"] = {"accuracy_difference_fail_closed": metrics[right]["accuracy_fail_closed"] - metrics[left]["accuracy_fail_closed"], "mcnemar": mcnemar(records[left], records[right], gold), "paired_bootstrap": bootstrap(records[left], records[right], gold)}
    count = {name: sum(e.get("event") == name for e in events) for name in ("request_started", "response", "request_error", "request_interrupted_unknown_outcome", "arm_terminal")}
    for arm, values in compliance.items():
        values["tool_schema_compliance_rate_among_turn1_responses"] = safe(values["exactly_one_valid_CausalAnalysis_call_count"], values["turn1_response_count"])
    report = {"run": run, "response_model_ids": sorted(models), "validation_errors": errors, "fixed_denominator_policy": "Every frozen ID is scored. A protocol/transport/missing outcome is prediction null and is always incorrect for fail-closed accuracy; it never becomes a true negative. YES recall retains every gold-YES item in its denominator, while YES precision uses only parsed YES predictions. Parsed-only accuracy/confusion are reported separately.", "no_collapse_policy": "RESOLVED means YES recall >= 0.50 on the fixed balanced/full denominator; the report always includes exact YES prediction count, precision, recall, and F1.", "logical_call_accounting": count, "tool_schema_compliance": compliance, "arms": metrics, "paired_comparisons": pairs, "completed": not errors}
    if args.output.exists(): raise SystemExit("refusing to overwrite a report; choose a new output path")
    atomic_json(args.output, report)
    if errors: raise SystemExit("validation failed; report was written with errors")
if __name__ == "__main__": main()
