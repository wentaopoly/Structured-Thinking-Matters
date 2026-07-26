#!/usr/bin/env python3
"""Offline, fail-closed evidence validator for the no-premise runner."""
from __future__ import annotations
import argparse, csv, importlib.util, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("runner",ROOT/"scripts/ray_gold_cpdag_turn2_no_premise_20260726.py"); runner=importlib.util.module_from_spec(spec); assert spec.loader; spec.loader.exec_module(runner)
def validate(out: Path, dataset: Path, oracle: Path) -> dict:
    errors=[]
    try: m=json.loads((out/"frozen_manifest.json").read_text())
    except Exception as e: return {"outcome_evidence":False,"validation_errors":[f"manifest_missing:{e}"]}
    try:
      # Re-run source validation, which also independently regenerates all messages.
      expected,msgs,_=runner.preflight(Path(m["source_results"]),Path(m["source_plan"]),dataset,oracle,expected_source_sha256=m["source_results_sha256"],expected_plan_sha256=m["source_plan_sha256"],model_path=m["model"]["path"],model_revision=m["model"]["revision"],decoder=m["decoder"])
      if expected!=m: errors.append("manifest_not_deterministic_or_hash_drift")
      for item in msgs:
       for z in item:
        if z and "Premise:" in z[1]["content"]: errors.append("premise_leak")
    except Exception as e: errors.append("source_preflight_failed:"+str(e))
    source_preflight_valid=not errors
    if not (out/"results.json").exists() or not (out/"summary.json").exists():
      return {"outcome_evidence":False,"source_preflight_valid":source_preflight_valid,"reason":"no_results","validation_errors":errors,"n":m.get("n"),"first_round_prompts":m.get("arm_prompt_counts",{}).get("total_first_round")}
    if (out/"results.json").exists():
      try:
       records=json.loads((out/"results.json").read_text())["records"]
       if len(records)!=128 or [r.get("idx") for r in records]!=m["ordered_ids"]: errors.append("results_ids_mismatch")
       for r,s in zip(records,m["selected"]):
        if r.get("predicted_graph_prompt_available")!=s["predicted_available"] or r.get("predicted_message_sha256")!=s["predicted_message_sha256"] or r.get("gold_message_sha256")!=s["gold_message_sha256"]: errors.append("record_manifest_mismatch")
        if r.get("predicted_turn2_attempts") not in ((0,) if not s["predicted_available"] else (1,2)) or r.get("gold_turn2_attempts") not in (1,2): errors.append("retry_accounting_invalid")
        if (r.get("raw_predicted") is not None and runner.extract_answer(r["raw_predicted"])!=r.get("predicted_graph_answer")) or runner.extract_answer(r.get("raw_gold"))!=r.get("gold_graph_answer"): errors.append("raw_answer_mismatch")
      except Exception as e: errors.append("results_invalid:"+str(e))
    try:
      summary=json.loads((out/"summary.json").read_text());labels=[r["label"] for r in records];available=[r["predicted_graph_prompt_available"] for r in records];paired=[i for i,x in enumerate(available) if x];pa=[r["predicted_graph_answer"] for r in records];ga=[r["gold_graph_answer"] for r in records]
      expected_metrics={"coverage_aware_all128":{"predicted_graph":runner.metric(labels,pa),"gold_graph":runner.metric(labels,ga)},"paired_only":{"n":len(paired),"predicted_graph":runner.metric([labels[i] for i in paired],[pa[i] for i in paired]),"gold_graph":runner.metric([labels[i] for i in paired],[ga[i] for i in paired])}}
      if summary.get("metrics")!=expected_metrics or summary.get("transitions")!=runner.transitions([labels[i] for i in paired],[pa[i] for i in paired],[ga[i] for i in paired]): errors.append("summary_recompute_mismatch")
    except Exception as e: errors.append("summary_invalid:"+str(e))
    return {"outcome_evidence":not errors,"source_preflight_valid":source_preflight_valid,"validation_errors":errors,"n":m.get("n"),"first_round_prompts":m.get("arm_prompt_counts",{}).get("total_first_round")}
def main():
 a=argparse.ArgumentParser();a.add_argument("--out",required=True);a.add_argument("--dataset",default=str(ROOT/"datasets/corr2cause/test.csv"));a.add_argument("--oracle",default=str(ROOT/"analysis/oracle_cpdag_id.json"));args=a.parse_args(); r=validate(Path(args.out),Path(args.dataset),Path(args.oracle));print(json.dumps(r,sort_keys=True));return 0 if r["outcome_evidence"] else 1
if __name__=='__main__': raise SystemExit(main())
