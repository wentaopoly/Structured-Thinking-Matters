#!/usr/bin/env python3
"""Offline validation and paired analysis for a completed frozen CLADDER cell."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
from pathlib import Path

from cladder_common import PROTOCOL, atomic_json, config_hash, sha256_file
from cladder_frozen_protocol import CAUSAL_SCENARIO_TOOL, exact_scenario, final_answer, tool_result
from cladder_runner import registry_examples

def safe_div(a, b): return a / b if b else 0.0

def classification(gold, prediction):
    tn = fp = fn = tp = 0
    for actual, predicted in zip(gold, prediction):
        if actual == 0 and predicted == 0: tn += 1
        elif actual == 0 and predicted == 1: fp += 1
        elif actual == 1 and predicted == 0: fn += 1
        else: tp += 1
    yes_precision, yes_recall = safe_div(tp, tp + fp), safe_div(tp, tp + fn)
    no_precision, no_recall = safe_div(tn, tn + fn), safe_div(tn, tn + fp)
    yes_f1, no_f1 = safe_div(2 * yes_precision * yes_recall, yes_precision + yes_recall), safe_div(2 * no_precision * no_recall, no_precision + no_recall)
    n = len(gold)
    return {"n": n, "accuracy": safe_div(tn + tp, n), "yes_precision": yes_precision, "yes_recall": yes_recall,
            "yes_f1": yes_f1, "weighted_f1": safe_div((tn + fp) * no_f1 + (tp + fn) * yes_f1, n),
            "confusion": {"gold_no_pred_no": tn, "gold_no_pred_yes": fp, "gold_yes_pred_no": fn, "gold_yes_pred_yes": tp}}

def exact_mcnemar(b, c):
    n = b + c
    if not n: return 1.0
    return min(1.0, 2 * sum(math.comb(n, k) for k in range(min(b, c) + 1)) / 2 ** n)

def bootstrap(gold, baseline, structured, samples=2000):
    rng, n, values = random.Random(20260726), len(gold), []
    for _ in range(samples):
        indices = [rng.randrange(n) for _ in range(n)]
        values.append(sum((structured[i] == gold[i]) - (baseline[i] == gold[i]) for i in indices) / n)
    values.sort()
    return {"samples": samples, "seed": 20260726,
            "accuracy_difference_structured_minus_baseline_95pct": [values[int(.025 * (samples - 1))], values[int(.975 * (samples - 1))]]}

def arm_events_valid(arm, arm_name, run, example):
    events, turns = arm.get("events", []), arm.get("turns", {})
    if set(turns) != {"1", "2"}: return False
    for number in (1, 2):
        event = [item for item in events if item.get("turn") == number]
        if not event or len(event) > 5 or [item.get("attempt") for item in event] != list(range(1, len(event) + 1)): return False
        request, response = turns[str(number)].get("request", {}), turns[str(number)].get("response", {})
        if not response or request != event[-1].get("request") or event[-1].get("event") != "response": return False
        if any(item.get("event") not in {"request_error", "request_interrupted_unknown_outcome"} for item in event[:-1]): return False
        if any(item.get("api") != "responses" or item.get("endpoint") != run.get("endpoint") or item.get("endpoint_snapshot") != run.get("endpoint_snapshot") for item in event): return False
        if event[-1].get("response_id") != response.get("id") or event[-1].get("response_model") != response.get("model"): return False
        if request.get("reasoning") != {"effort": "high"} or request.get("model") != run.get("model") or request.get("max_output_tokens") != (32768 if number == 1 else 16384) or "temperature" in request or "top_p" in request: return False
    def user_at(request, position):
        value = request.get("input", [])
        return value[position].get("content") if len(value) > position and isinstance(value[position], dict) and value[position].get("role") == "user" else None
    if user_at(turns["1"]["request"], 1) != example["input"]: return False
    if arm_name == "baseline":
        return "tools" not in turns["1"]["request"] and "tools" not in turns["2"]["request"] and user_at(turns["2"]["request"], 1) == example["input"]
    request1, request2 = turns["1"]["request"], turns["2"]["request"]
    if request1.get("tool_choice") != PROTOCOL["structured_tool_choice"] or request1.get("tools") != [CAUSAL_SCENARIO_TOOL] or "tools" in request2 or user_at(request2, 1) != example["input"]: return False
    calls = [item for item in turns["1"]["response"].get("output", []) if item.get("type") == "function_call"]
    if len(calls) != 1 or calls[0].get("name") != "CausalScenario": return False
    try: materialized = tool_result(exact_scenario(calls[0]["arguments"]))
    except Exception: return False
    function_calls = [item for item in request2["input"] if isinstance(item, dict) and item.get("type") == "function_call"]
    outputs = [item for item in request2["input"] if isinstance(item, dict) and item.get("type") == "function_call_output"]
    return len(function_calls) == len(outputs) == 1 and function_calls[0].get("call_id") == calls[0].get("call_id") and function_calls[0].get("arguments") == calls[0].get("arguments") and outputs[0].get("call_id") == calls[0].get("call_id") and outputs[0].get("output") == materialized and arm.get("materialized_analysis") == materialized

def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--manifest", required=True); parser.add_argument("--results", required=True); parser.add_argument("--output", required=True)
    args = parser.parse_args(); manifest = Path(args.manifest); output = Path(args.results)
    examples, manifest_hash, entry = registry_examples(manifest)
    run = json.loads((output / "run.json").read_text())
    if run.get("manifest_sha256") != manifest_hash or run.get("protocol_config_sha256") != config_hash() or run.get("model_sha256") != hashlib.sha256(run.get("model", "").encode()).hexdigest() or run.get("endpoint_snapshot_sha256") != hashlib.sha256(run.get("endpoint_snapshot", "").encode()).hexdigest() or run.get("tool_choice_mode") != "forced_name" or not run.get("code_prompt_schema_sha256"):
        raise SystemExit("run metadata has provenance drift")
    records, errors, model_ids = [], [], set()
    for example in examples:
        checkpoint = output / "checkpoints" / (example["example_id"] + ".json")
        if not checkpoint.exists(): errors.append(example["example_id"] + ": missing checkpoint"); continue
        state = json.loads(checkpoint.read_text())
        arms = state.get("arms", {})
        try:
            invalid = state.get("example") != example or any(arms.get(name, {}).get("status") != "complete" or arms.get(name, {}).get("prediction") not in (0, 1) or final_answer(arms[name].get("final_text", "")) != arms[name]["prediction"] or not arm_events_valid(arms[name], name, run, example) for name in ("baseline", "structured"))
        except (ValueError, KeyError, TypeError): invalid = True
        if invalid: errors.append(example["example_id"] + ": incomplete/error/protocol-invalid arm"); continue
        for name in ("baseline", "structured"):
            model_ids.update(item.get("response_model") for item in arms[name].get("events", []) if item.get("event") == "response" and item.get("response_model"))
        records.append((example, arms["baseline"]["prediction"], arms["structured"]["prediction"]))
    if {path.stem for path in (output / "checkpoints").glob("*.json")} != {example["example_id"] for example in examples}: errors.append("checkpoint set has extra or missing IDs")
    if len(model_ids) != 1 or not next(iter(model_ids), "").strip(): errors.append("exactly one nonempty returned model ID is required")
    if errors: raise SystemExit("validation failed:\n" + "\n".join(errors))
    gold, baseline, structured = [item[0]["gold_label"] for item in records], [item[1] for item in records], [item[2] for item in records]
    b = sum(y != base and y == structured_value for y, base, structured_value in zip(gold, baseline, structured))
    c = sum(y == base and y != structured_value for y, base, structured_value in zip(gold, baseline, structured))
    metric = {"run": run, "split": entry["split"], "stage": entry["stage"], "n_valid_pairs": len(records), "response_model_ids": sorted(model_ids),
        "baseline": classification(gold, baseline), "structured": classification(gold, structured),
        "paired_contingency": {"baseline_no_structured_no": sum(base == 0 and s == 0 for base, s in zip(baseline, structured)), "baseline_no_structured_yes": sum(base == 0 and s == 1 for base, s in zip(baseline, structured)), "baseline_yes_structured_no": sum(base == 1 and s == 0 for base, s in zip(baseline, structured)), "baseline_yes_structured_yes": sum(base == 1 and s == 1 for base, s in zip(baseline, structured))},
        "mcnemar_exact_two_sided_p": exact_mcnemar(b, c), "mcnemar_discordant": {"baseline_wrong_structured_right": b, "baseline_right_structured_wrong": c}, "bootstrap": bootstrap(gold, baseline, structured),
        "request_interrupted_unknown_outcome_count": sum(item.get("event") == "request_interrupted_unknown_outcome" for example in examples for name in ("baseline", "structured") for item in json.loads((output / "checkpoints" / (example["example_id"] + ".json")).read_text()).get("arms", {}).get(name, {}).get("events", []))}
    atomic_json(args.output, metric)

if __name__ == "__main__": main()
