#!/usr/bin/env python3
"""Forced-tool Responses runner. Every attempt/result is atomically checkpointed."""
from __future__ import annotations
import argparse, concurrent.futures, csv, hashlib, importlib.metadata, json, os, sys, time, traceback
from pathlib import Path
from typing import Any
from gpt_matched_common import MANIFEST_REGISTRY, MODELS, PROTOCOL, atomic_json, config_hash, read_jsonl, redact, safe_base_url, sha256_file, utcnow
from gpt_matched_frozen_protocol import CAUSAL_ANALYSIS_TOOL, SYSTEM_BASELINE_TWO_TURN_FREE_ANALYSIS, SYSTEM_BASELINE_TWO_TURN_FREE_ANSWER, SYSTEM_STRUCTURED_V2_TURN1, SYSTEM_STRUCTURED_V2_TURN2, exact_analysis, free_analysis_prompt, free_answer_prompt, split_question, tool_result_v2

ROOT=Path(__file__).resolve().parent
MAX_PAIRS_IN_FLIGHT=64
def code_hashes(): return {p.name:sha256_file(p) for p in (ROOT/"gpt_matched_frozen_protocol.py",ROOT/"gpt_matched_runner.py",ROOT/"gpt_matched_common.py")}
def validate_max_pairs_in_flight(value):
    if isinstance(value,bool):
        raise ValueError(f"max pairs in flight must be an integer from 1 to {MAX_PAIRS_IN_FLIGHT}")
    try: parsed=int(value)
    except (TypeError,ValueError) as error: raise ValueError(f"max pairs in flight must be an integer from 1 to {MAX_PAIRS_IN_FLIGHT}") from error
    if not 1<=parsed<=MAX_PAIRS_IN_FLIGHT: raise ValueError(f"max pairs in flight must be an integer from 1 to {MAX_PAIRS_IN_FLIGHT}")
    return parsed
def require_env():
    base=os.environ.get("LLM_PROXY_BASE_URL"); key=os.environ.get("LLM_PROXY_API_KEY") or os.environ.get("API_KEY"); snapshot=os.environ.get("GPT_MATCHED_ENDPOINT_SNAPSHOT")
    if not base or not key or not snapshot: raise SystemExit("LLM_PROXY_BASE_URL, LLM_PROXY_API_KEY (or API_KEY), and GPT_MATCHED_ENDPOINT_SNAPSHOT are required")
    return safe_base_url(base),key,snapshot
def dumped(x): return x.model_dump() if hasattr(x,"model_dump") else x
def persisted_response(response):
    raw=dumped(response)
    if not isinstance(raw,dict): return raw
    text=get(response,"output_text",None)
    return {**raw,"output_text":text} if isinstance(text,str) else raw
def get(x,key,default=None): return x.get(key,default) if isinstance(x,dict) else getattr(x,key,default)
def output_items(x): return list(get(x,"output",[]) or [])
def output_text(x): return get(x,"output_text","") or ""
def final_answer(text):
    stripped=text.rstrip(); lowered=stripped.lower()
    suffixes=(("**answer: yes**",1),("**answer: no**",0),("answer: yes",1),("answer: no",0))
    for suffix,prediction in suffixes:
        if lowered.endswith(suffix):
            start=len(stripped)-len(suffix)
            if start==0 or stripped[start-1].isspace(): return prediction
    lines=[line.strip().lower().rstrip(".!") for line in text.splitlines() if line.strip()]
    if lines and lines[-1] in {"yes","no"}: return int(lines[-1]=="yes")
    raise ValueError("unresolved final answer: missing or ambiguous final Yes/No")
def one_call(response):
    calls=[x for x in output_items(response) if get(x,"type")=="function_call"]
    if len(calls)!=1 or get(calls[0],"name")!="CausalAnalysis": raise ValueError("structured turn 1 requires exactly one CausalAnalysis function_call")
    exact_analysis(get(calls[0],"arguments","")); return calls[0]
class Caller:
    def __init__(self,base,key,model,snapshot,state,arm,save,client=None):
        if client is None:
            from openai import OpenAI
            client=OpenAI(base_url=base,api_key=key,timeout=480)
        self.client,self.base,self.key,self.model,self.snapshot,self.state,self.arm,self.save=client,base,key,model,snapshot,state,arm,save
    def call(self,turn,input_items,tools=None):
        arm=self.state["arms"].setdefault(self.arm,{"status":"running","turns":{},"events":[]}); old=arm["turns"].get(str(turn))
        if old and "response" in old: return old["response"] # never regenerate a saved successful turn
        request={"model":self.model,"input":input_items,"reasoning":{"effort":"high"},"max_output_tokens":PROTOCOL[f"turn{turn}_max_output_tokens"]}
        if tools is not None: request.update({"tools":tools,"tool_choice":{"type":"function","name":"CausalAnalysis"}})
        attempts=[e for e in arm["events"] if e.get("turn")==turn]; start=len(attempts)+1
        # A process can die after the durable request_started write but before it can
        # persist either a response or an exception. Preserve that attempt as an
        # unknown outcome and consume its retry slot; never pretend it did not happen.
        recovered=False
        for event in attempts:
            if event.get("event")=="request_started":
                event.update({"event":"request_interrupted_unknown_outcome","recovered_at":utcnow()})
                recovered=True
        if recovered: self.save()
        for attempt in range(start,6):
            event={"timestamp":utcnow(),"event":"request_started","api":"responses","turn":turn,"attempt":attempt,"endpoint":self.base,"endpoint_snapshot":self.snapshot,"request":request}; arm["events"].append(event); self.save()
            try:
                response=self.client.responses.create(**request,timeout=480); raw=persisted_response(response)
                arm["turns"][str(turn)]={"request":request,"response":raw,"saved_at":utcnow()}; event.update({"event":"response","response_id":get(response,"id"),"response_model":get(response,"model"),"received_at":utcnow()}); self.save(); return raw
            except Exception as e:
                event.update({"event":"request_error","error_type":type(e).__name__,"error":redact(str(e),self.key),"received_at":utcnow()}); self.save()
                if attempt < 5: time.sleep((1,2.2,4.4,8.6)[attempt-1])
        raise ConnectionError("transport failure after 5 attempts")
def execute_arm(caller,arm,example):
    premise,hypothesis=split_question(example["question"]); state=caller.state["arms"].setdefault(arm,{"status":"running","turns":{},"events":[]})
    if arm=="baseline":
        first=caller.call(1,[{"role":"system","content":SYSTEM_BASELINE_TWO_TURN_FREE_ANALYSIS},{"role":"user","content":free_analysis_prompt(premise,hypothesis)}]); materialized=output_text(first)
        second=caller.call(2,[{"role":"system","content":SYSTEM_BASELINE_TWO_TURN_FREE_ANSWER},{"role":"user","content":free_answer_prompt(premise,hypothesis,materialized)}])
    else:
        first=caller.call(1,[{"role":"system","content":SYSTEM_STRUCTURED_V2_TURN1},{"role":"user","content":f"Question: {premise}\nCan we deduce the following: {hypothesis}? Answer \"Yes\" or \"No\".\n"}],[CAUSAL_ANALYSIS_TOOL]); call=one_call(first); analysis=exact_analysis(get(call,"arguments","")); materialized=tool_result_v2(analysis); call_raw=dumped(call)
        second=caller.call(2,[{"role":"system","content":SYSTEM_STRUCTURED_V2_TURN2},{"role":"user","content":f"Question: {premise}\nCan we deduce the following: {hypothesis}? Answer \"Yes\" or \"No\".\n"},call_raw,{"type":"function_call_output","call_id":get(call,"call_id"),"output":materialized}])
    final=output_text(second); state.update({"status":"complete","completed_at":utcnow(),"materialized_analysis":materialized,"final_text":final,"prediction":final_answer(final)})
    caller.save()
def run_example(example,out,base,key,snapshot,model,retry_errors):
    cp=out/"checkpoints"/(example["example_id"]+".json"); state=json.loads(cp.read_text()) if cp.exists() else {"example":example,"arms":{}}
    if state.get("example")!=example: raise RuntimeError("checkpoint example drift")
    save=lambda:atomic_json(cp,state)
    for arm in ({"BS":["baseline","structured"],"SB":["structured","baseline"]}[example["interleaving_order"]]):
        old=state["arms"].get(arm,{})
        if old.get("status")=="complete" or old.get("terminal_protocol_error") or (old.get("status")=="transport_error" and not retry_errors): continue
        try: execute_arm(Caller(base,key,model,snapshot,state,arm,save),arm,example)
        except (ValueError,json.JSONDecodeError) as e:
            state["arms"].setdefault(arm,{}).update({"status":"protocol_error","terminal_protocol_error":True,"error":redact(str(e),key),"failed_at":utcnow()}); save()
        except Exception as e:
            state["arms"].setdefault(arm,{}).update({"status":"transport_error","error":redact(str(e),key),"failed_at":utcnow()}); save()
    return cp
def registry_examples(manifest):
    h=sha256_file(manifest); rows=read_jsonl(manifest)
    if MANIFEST_REGISTRY.get(h)!=len(rows): raise SystemExit("manifest is not one of the two shipped registry-locked manifests")
    dataset=ROOT/"data"/"corr2cause_test.csv"
    if sha256_file(dataset)!="c7bc74205a19627a9c185258d04317a42b5ed9088dce9f98cbdb76f6ce9520be": raise SystemExit("package CSV SHA drift")
    with dataset.open(newline="",encoding="utf8") as f: source=list(csv.DictReader(f))
    seen=set()
    for x in rows:
        required=("example_id","source_row","question","question_sha256","gold_label","num_variables","template","interleaving_order")
        if any(k not in x for k in required) or x["example_id"] in seen: raise SystemExit("invalid manifest identity binding")
        i=x["source_row"]-1
        if not isinstance(i,int) or i<0 or i>=len(source) or hashlib.sha256(x["question"].encode()).hexdigest()!=x["question_sha256"]: raise SystemExit("manifest question SHA/source row mismatch")
        row=source[i]
        if x["question"]!=row["input"] or x["gold_label"]!=int(row["label"]) or x["num_variables"]!=int(row["num_variables"]) or x["template"]!=row["template"]: raise SystemExit("manifest row binding mismatch")
        seen.add(x["example_id"])
    if abs(sum(x["interleaving_order"]=="BS" for x in rows)-sum(x["interleaving_order"]=="SB" for x in rows))>1: raise SystemExit("manifest order is not balanced")
    return rows,h
def main():
    p=argparse.ArgumentParser(); p.add_argument("--manifest",required=True); p.add_argument("--model",required=True,choices=MODELS); p.add_argument("--output",required=True); p.add_argument("--retry-errors",action="store_true"); p.add_argument("--max-pairs-in-flight",type=validate_max_pairs_in_flight,default=1); a=p.parse_args(); base,key,snapshot=require_env(); examples,mh=registry_examples(Path(a.manifest)); out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
    expected={"protocol_config_sha256":config_hash(),"manifest_sha256":mh,"model":a.model,"model_sha256":hashlib.sha256(a.model.encode()).hexdigest(),"endpoint_snapshot":snapshot,"endpoint_snapshot_sha256":hashlib.sha256(snapshot.encode()).hexdigest(),"endpoint":base,"max_pairs_in_flight":a.max_pairs_in_flight}
    runfile=out/"run.json"; prior=json.loads(runfile.read_text()) if runfile.exists() else None
    if prior and any(prior.get(k)!=v for k,v in expected.items()): raise SystemExit("refusing resume: provenance drift")
    if not prior: atomic_json(runfile,{**expected,"created_at":utcnow(),"n_examples":len(examples),"protocol":PROTOCOL,"tool_choice_mode":"forced_name","python":sys.version,"openai_sdk":importlib.metadata.version("openai"),"code_prompt_schema_sha256":code_hashes()})
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.max_pairs_in_flight) as pool: list(pool.map(lambda e:run_example(e,out,base,key,snapshot,a.model,a.retry_errors),examples))
    atomic_json(out/"results.json",{"run":json.loads(runfile.read_text()),"generated_at":utcnow(),"examples":[json.loads(x.read_text()) for x in sorted((out/"checkpoints").glob("*.json"))]})
if __name__=="__main__": main()
