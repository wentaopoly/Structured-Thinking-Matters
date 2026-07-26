#!/usr/bin/env python3
"""Validate local checkpoints and calculate paired rebuttal metrics without API access."""
from __future__ import annotations
import argparse, json, math, random, hashlib
from collections import Counter, defaultdict
from pathlib import Path
from gpt_matched_common import MANIFEST_REGISTRY, PROTOCOL, atomic_json, config_hash, read_jsonl, sha256_file
from gpt_matched_frozen_protocol import exact_analysis, tool_result_v2
from gpt_matched_runner import final_answer, registry_examples

def safe_div(a,b): return a/b if b else 0.0
def classification(gold, pred):
    tn=fp=fn=tp=0
    for y,p in zip(gold,pred):
        if y==0 and p==0: tn+=1
        elif y==0 and p==1: fp+=1
        elif y==1 and p==0: fn+=1
        else: tp+=1
    yes_precision=safe_div(tp,tp+fp); yes_recall=safe_div(tp,tp+fn)
    yes_f1=safe_div(2*yes_precision*yes_recall,yes_precision+yes_recall)
    no_precision=safe_div(tn,tn+fn); no_recall=safe_div(tn,tn+fp); no_f1=safe_div(2*no_precision*no_recall,no_precision+no_recall)
    n=len(gold); weighted=safe_div((tn+fp)*no_f1+(tp+fn)*yes_f1,n)
    return {"n":n,"accuracy":safe_div(tn+tp,n),"yes_precision":yes_precision,"yes_recall":yes_recall,"yes_f1":yes_f1,"weighted_f1":weighted,
            "confusion":{"gold_no_pred_no":tn,"gold_no_pred_yes":fp,"gold_yes_pred_no":fn,"gold_yes_pred_yes":tp}}
def exact_mcnemar(b,c):
    n=b+c
    if not n: return 1.0
    smaller=min(b,c); tail=sum(math.comb(n,k) for k in range(smaller+1))/2**n
    return min(1.0,2*tail)
def bootstrap(gold, base, structured, samples=2000):
    if not gold: return {"samples":samples,"accuracy_difference_95pct":[None,None]}
    rng=random.Random(20260726); vals=[]; n=len(gold)
    for _ in range(samples):
        ix=[rng.randrange(n) for __ in range(n)]
        vals.append(sum((structured[i]==gold[i])-(base[i]==gold[i]) for i in ix)/n)
    vals.sort(); return {"samples":samples,"seed":20260726,"accuracy_difference_structured_minus_baseline_95pct":[vals[int(.025*(samples-1))],vals[int(.975*(samples-1))]]}
def arm_events_valid(state, arm, run):
    events=state.get("events",[]); turns=state.get("turns",{})
    if set(turns)!={"1","2"}: return False
    for number in (1,2):
        ev=[e for e in events if e.get("turn")==number]
        if not ev or len(ev)>5 or [e.get("attempt") for e in ev]!=list(range(1,len(ev)+1)): return False
        req=turns[str(number)].get("request",{}); response=turns[str(number)].get("response",{})
        if not response or req!=ev[-1].get("request") or ev[-1].get("event")!="response" or any(e.get("event") not in {"request_error","request_interrupted_unknown_outcome"} for e in ev[:-1]) or any(e.get("api")!="responses" or e.get("endpoint")!=run.get("endpoint") or e.get("endpoint_snapshot")!=run.get("endpoint_snapshot") for e in ev): return False
        if ev[-1].get("response_id")!=response.get("id") or ev[-1].get("response_model")!=response.get("model"): return False
        if req.get("reasoning")!={"effort":"high"} or req.get("model")!=run.get("model") or req.get("max_output_tokens") != (32768 if number==1 else 16384) or "temperature" in req or "top_p" in req: return False
    if arm=="baseline": return "tools" not in turns["1"]["request"] and "tools" not in turns["2"]["request"]
    req1,req2=turns["1"]["request"],turns["2"]["request"]
    if req1.get("tool_choice")!={"type":"function","name":"CausalAnalysis"} or "tools" not in req1 or "tools" in req2: return False
    calls=[x for x in turns["1"]["response"].get("output",[]) if x.get("type")=="function_call"]
    if len(calls)!=1 or calls[0].get("name")!="CausalAnalysis": return False
    try: materialized=tool_result_v2(exact_analysis(calls[0]["arguments"]))
    except Exception: return False
    fc=[x for x in req2["input"] if isinstance(x,dict) and x.get("type")=="function_call"]
    out=[x for x in req2["input"] if isinstance(x,dict) and x.get("type")=="function_call_output"]
    return len(fc)==1 and len(out)==1 and fc[0].get("call_id")==calls[0].get("call_id") and fc[0].get("name")==calls[0].get("name") and fc[0].get("arguments")==calls[0].get("arguments") and out[0].get("call_id")==calls[0].get("call_id") and out[0].get("output")==materialized and state.get("materialized_analysis")==materialized
def main():
    p=argparse.ArgumentParser(); p.add_argument("--manifest",required=True); p.add_argument("--results",required=True); p.add_argument("--output",required=True)
    a=p.parse_args(); manifest,h=registry_examples(Path(a.manifest)); out=Path(a.results)
    run=json.loads((out/"run.json").read_text()); expected=sha256_file(a.manifest)
    if run.get("manifest_sha256")!=expected or run.get("protocol_config_sha256")!=config_hash() or run.get("model_sha256")!=hashlib.sha256(run.get("model","").encode()).hexdigest() or run.get("endpoint_snapshot_sha256")!=hashlib.sha256(run.get("endpoint_snapshot","").encode()).hexdigest() or run.get("tool_choice_mode")!="forced_name" or not run.get("python") or not run.get("openai_sdk") or not run.get("code_prompt_schema_sha256"): raise SystemExit("run metadata has model/snapshot/config/manifest/tool-choice/provenance drift")
    records=[]; errors=[]; models=set()
    for ex in manifest:
        cp=out/"checkpoints"/(ex["example_id"]+".json")
        if not cp.exists(): errors.append(ex["example_id"]+": missing checkpoint"); continue
        state=json.loads(cp.read_text())
        if state.get("example")!=ex: errors.append(ex["example_id"]+": example drift"); continue
        arms=state.get("arms",{})
        try:
            invalid=any(arms.get(x,{}).get("status")!="complete" or not isinstance(arms.get(x,{}).get("prediction"),int) or arms.get(x,{}).get("prediction") not in (0,1) or final_answer(arms[x].get("final_text",""))!=arms[x]["prediction"] or not arm_events_valid(arms[x],x,run) for x in ("baseline","structured"))
        except (ValueError,KeyError,TypeError):
            invalid=True
        if invalid:
            errors.append(ex["example_id"]+": incomplete/error/protocol-invalid arm"); continue
        for arm in ("baseline","structured"):
            models.update(e.get("response_model") for e in arms[arm].get("events",[]) if e.get("event")=="response" and e.get("response_model"))
        records.append((ex,arms["baseline"]["prediction"],arms["structured"]["prediction"]))
    extras=list((out/"checkpoints").glob("*.json")); expected_ids={x["example_id"] for x in manifest}
    if {x.stem for x in extras}!=expected_ids: errors.append("checkpoint set has extra or missing IDs")
    if len(models)!=1 or not next(iter(models),"").strip(): errors.append("exactly one nonempty response model ID is required across completed records: "+repr(sorted(models)))
    if errors: raise SystemExit("validation failed:\n"+"\n".join(errors))
    gold=[x[0]["gold_label"] for x in records]; base=[x[1] for x in records]; structured=[x[2] for x in records]
    b=sum(y!=p and y==s for y,p,s in zip(gold,base,structured)); c=sum(y==p and y!=s for y,p,s in zip(gold,base,structured))
    by_n={}
    for n in sorted({x[0]["num_variables"] for x in records}):
        rr=[x for x in records if x[0]["num_variables"]==n]
        by_n[str(n)]={"baseline":classification([x[0]["gold_label"] for x in rr],[x[1] for x in rr]),"structured":classification([x[0]["gold_label"] for x in rr],[x[2] for x in rr])}
    metric={"run":run,"n_valid_pairs":len(records),"validation_errors":errors,"response_model_ids":sorted(models),
      "request_interrupted_unknown_outcome_count":sum(e.get("event")=="request_interrupted_unknown_outcome" for ex in manifest for arm in ("baseline","structured") for e in json.loads((out/"checkpoints"/(ex["example_id"]+".json")).read_text()).get("arms",{}).get(arm,{}).get("events",[])),
      "baseline":classification(gold,base),"structured":classification(gold,structured),"per_num_variables":by_n,
      "paired_contingency":{"baseline_no_structured_no":sum(p==0 and s==0 for p,s in zip(base,structured)),"baseline_no_structured_yes":sum(p==0 and s==1 for p,s in zip(base,structured)),"baseline_yes_structured_no":sum(p==1 and s==0 for p,s in zip(base,structured)),"baseline_yes_structured_yes":sum(p==1 and s==1 for p,s in zip(base,structured))},
      "mcnemar_exact_two_sided_p":exact_mcnemar(b,c),"mcnemar_discordant":{"baseline_wrong_structured_right":b,"baseline_right_structured_wrong":c},"bootstrap":bootstrap(gold,base,structured)}
    atomic_json(a.output,metric)
if __name__=="__main__": main()
