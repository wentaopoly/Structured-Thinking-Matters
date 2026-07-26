#!/usr/bin/env python3
"""Descriptive 50-item auto-vs-forced Turn-1 compliance probe; not a cross-model claim."""
from __future__ import annotations
import argparse, concurrent.futures, json, os
from pathlib import Path
from gpt_matched_common import MODELS, atomic_json, read_jsonl, safe_base_url, sha256_file, utcnow
from gpt_matched_frozen_protocol import CAUSAL_ANALYSIS_TOOL, SYSTEM_STRUCTURED_V2_TURN1, exact_analysis, split_question

SMOKE="4aa1f11fd145a1a1e654d6bf1113ea865124530a92d235fc6013946e5d0e9553"
MAX_PAIRS_IN_FLIGHT=64
def validate_max_pairs_in_flight(value):
    if isinstance(value,bool):
        raise ValueError(f"max pairs in flight must be an integer from 1 to {MAX_PAIRS_IN_FLIGHT}")
    try: parsed=int(value)
    except (TypeError,ValueError) as error: raise ValueError(f"max pairs in flight must be an integer from 1 to {MAX_PAIRS_IN_FLIGHT}") from error
    if not 1<=parsed<=MAX_PAIRS_IN_FLIGHT: raise ValueError(f"max pairs in flight must be an integer from 1 to {MAX_PAIRS_IN_FLIGHT}")
    return parsed
def compliant(raw):
    calls=[x for x in raw.get("output",[]) if x.get("type")=="function_call"]
    try: return len(calls)==1 and calls[0].get("name")=="CausalAnalysis" and bool(exact_analysis(calls[0].get("arguments","")))
    except Exception: return False
def probe_order(example):
    return "auto_forced" if example["interleaving_order"]=="BS" else "forced_auto"
def probe_request(example,mode,model):
    premise,hypothesis=split_question(example["question"])
    return {"model":model,"input":[{"role":"system","content":SYSTEM_STRUCTURED_V2_TURN1},{"role":"user","content":f"Question: {premise}\nCan we deduce the following: {hypothesis}?"}],"reasoning":{"effort":"high"},"tools":[CAUSAL_ANALYSIS_TOOL],"tool_choice":"auto" if mode=="auto" else {"type":"function","name":"CausalAnalysis"},"max_output_tokens":32768}
def run_example(example,out,base,key,snapshot,model,max_pairs_in_flight):
    from openai import OpenAI
    path=out/(example["example_id"]+".json"); order=probe_order(example)
    expected={"example_id":example["example_id"],"order":order,"model":model,"endpoint":base,"endpoint_snapshot":snapshot,"max_pairs_in_flight":max_pairs_in_flight}
    state=json.loads(path.read_text()) if path.exists() else {**expected,"arms":{}}
    if any(state.get(k)!=v for k,v in expected.items()): raise RuntimeError("probe resume provenance drift")
    client=OpenAI(base_url=base,api_key=key,timeout=480)
    for mode in order.split("_"):
        if mode in state["arms"]: continue
        req=probe_request(example,mode,model); state["arms"][mode]={"request":req,"started_at":utcnow()}; atomic_json(path,state)
        try:
            response=client.responses.create(**req,timeout=480); raw=response.model_dump()
            state["arms"][mode].update({"response":raw,"response_model":response.model,"compliant":compliant(raw),"received_at":utcnow()})
        except Exception as error:
            state["arms"][mode].update({"transport_error":type(error).__name__,"received_at":utcnow()})
        atomic_json(path,state) # no semantic retry: auto text/malformed is one recorded noncompliance
    return path
def main():
    p=argparse.ArgumentParser(); p.add_argument("--manifest",default="manifests/corr2cause_smoke.jsonl"); p.add_argument("--model",required=True,choices=MODELS); p.add_argument("--output",required=True); p.add_argument("--max-pairs-in-flight",type=validate_max_pairs_in_flight,default=1); a=p.parse_args()
    if sha256_file(a.manifest)!=SMOKE: raise SystemExit("probe is registry-locked to shipped 50-item smoke manifest")
    base=safe_base_url(os.environ["LLM_PROXY_BASE_URL"]); key=os.environ.get("LLM_PROXY_API_KEY") or os.environ.get("API_KEY")
    snapshot=os.environ.get("GPT_MATCHED_ENDPOINT_SNAPSHOT")
    if not key or not snapshot: raise SystemExit("API key and GPT_MATCHED_ENDPOINT_SNAPSHOT are required")
    out=Path(a.output); out.mkdir(parents=True,exist_ok=True); examples=read_jsonl(a.manifest)
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.max_pairs_in_flight) as pool:
        list(pool.map(lambda example:run_example(example,out,base,key,snapshot,a.model,a.max_pairs_in_flight),examples))
    records=[json.loads((out/(ex["example_id"]+".json")).read_text()) for ex in examples]
    report={"model":a.model,"endpoint_snapshot":snapshot,"manifest_sha256":SMOKE,"max_pairs_in_flight":a.max_pairs_in_flight,"n_examples":len(records),"order_counts":{"auto_forced":sum(x["order"]=="auto_forced" for x in records),"forced_auto":sum(x["order"]=="forced_auto" for x in records)},"arms":{}}
    for m in ("auto","forced"):
        present=sum(m in x["arms"] for x in records); successful=sum("response" in x["arms"].get(m,{}) for x in records); compliant_n=sum(x["arms"].get(m,{}).get("compliant",False) for x in records)
        models=sorted({x["arms"][m].get("response_model") for x in records if x["arms"].get(m,{}).get("response_model")})
        report["arms"][m]={"n_present":present,"n_successful_response":successful,"n_transport_error":sum("transport_error" in x["arms"].get(m,{}) for x in records),"n_compliant":compliant_n,"compliance_rate_among_successful":compliant_n/successful if successful else None,"response_model_ids":models}
    atomic_json(out/"compliance_report.json",report)
if __name__=="__main__": main()
