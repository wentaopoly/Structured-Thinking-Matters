#!/usr/bin/env python3
"""Local-only (never Ray/S3) matched no-premise Turn-2 runner."""
from __future__ import annotations
import argparse,csv,hashlib,importlib.util,json,os,re,sys,time
from pathlib import Path
from typing import Any
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
PROTOCOL="gold-cpdag-turn2-no-premise-v2"; ARMS=("predicted_graph","gold_graph")
def sha256(p):
 h=hashlib.sha256()
 with Path(p).open("rb") as f:
  for b in iter(lambda:f.read(1<<20),b""):h.update(b)
 return h.hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def write(p,x):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True); t=p.with_suffix(p.suffix+".tmp");t.write_text(json.dumps(x,indent=2,sort_keys=True)+"\n");t.replace(p)
def extract_answer(t):
 m=list(re.finditer(r"Answer:\s*(Yes|No)\b",re.sub(r"<think>.*?</think>","",t or "",flags=re.S),re.I));return None if not m else int(m[-1].group(1).lower()=="yes")
def reference():
 s=importlib.util.spec_from_file_location("ref",ROOT/"scripts/ray_gold_cpdag_decomposition_20260724.py");m=importlib.util.module_from_spec(s);assert s.loader;s.loader.exec_module(m);return m
def metric(labels,preds):return reference().metric(labels,preds)
def transitions(labels,p,g):
 okp=[x==y for x,y in zip(p,labels)];okg=[x==y for x,y in zip(g,labels)]
 return {"rescued_by_gold":sum(not a and b for a,b in zip(okp,okg)),"degraded_by_gold":sum(a and not b for a,b in zip(okp,okg)),"both_correct":sum(a and b for a,b in zip(okp,okg)),"both_wrong_or_unparsed":sum(not a and not b for a,b in zip(okp,okg))}
def strict_graph(g):
 return isinstance(g,dict) and not reference().semantic_sets(g)[1]
def dot(g):
 try:
  from src.schema import analysis_to_dot
  return analysis_to_dot(g)
 except ModuleNotFoundError: # CI has no GPU runtime dependencies; preserve real edge payload.
  lines=["digraph CPDAG {"]+[f'  "{v}";' for v in g["variables"]]+[f'  "{x.split("->")[0]}" -> "{x.split("->")[1]}";' for x in g["directed"]]+[f'  "{x.split("-")[0]}" -> "{x.split("-")[1]}" [dir=none];' for x in g["undirected"]]
  return "\n".join(lines+["}"])
def user_no_premise(text):
 # Byte-for-byte src.pipeline._make_turn2_user(_split_question(text),"no_premise").
 parts=text.split("Hypothesis:",1);hyp=parts[1].strip() if len(parts)>1 else ""
 return f'Can we deduce the following: {hyp}? Answer "Yes" or "No".\n'
def build_messages(text,g,task_id):
 from src.prompts import SYSTEM_STRUCTURED_V2,make_tool_result_v2
 premise=text.split("Hypothesis:",1)[0].replace("Premise:","").strip();user=user_no_premise(text)
 if premise and premise in user:raise RuntimeError("no-premise leak")
 call=f"call{task_id:05d}";d=dot(g)
 return [{"role":"system","content":SYSTEM_STRUCTURED_V2},{"role":"user","content":user},{"role":"assistant","content":None,"tool_calls":[{"id":call,"type":"function","function":{"name":"CausalAnalysis","arguments":json.dumps(g,sort_keys=True)}}]},{"role":"tool","name":"CausalAnalysis","tool_call_id":call,"content":make_tool_result_v2(g,d)}]
def stable_message(m):return digest([{"role":x["role"],"content":x.get("content")} for x in m[:2]]+[{"role":"assistant","tool":"CausalAnalysis"},{"role":"tool","name":"CausalAnalysis"}])
def preflight(sr,sp,data,oracle,*,expected_source_sha256,expected_plan_sha256,model_path,model_revision,decoder):
 sr,sp,data,oracle=map(Path,(sr,sp,data,oracle))
 if sha256(sr)!=expected_source_sha256:raise RuntimeError("source results hash mismatch")
 if sha256(sp)!=expected_plan_sha256:raise RuntimeError("source plan hash mismatch")
 source=json.loads(sr.read_text());plan=json.loads(sp.read_text());
 with data.open() as f: rows=list(csv.DictReader(f))
 o=json.loads(oracle.read_text());ids=plan.get("tier_ids",{}).get("128");rs=source.get("records")
 if not isinstance(ids,list) or len(ids)!=128 or len(set(ids))!=128 or [r.get("idx") for r in rs or []]!=ids:raise RuntimeError("source IDs are not exact ordered unique tier128")
 if plan.get("dataset_sha256")!=sha256(data) or plan.get("oracle_sha256")!=sha256(oracle):raise RuntimeError("dataset/oracle hash drift")
 sel=[];msgs=[]
 for j,(idx,r) in enumerate(zip(ids,rs)):
  if not isinstance(idx,int) or not 0<=idx<len(rows) or r.get("label")!=int(float(rows[idx]["label"])):raise RuntimeError("source label mismatch")
  gold=o[idx];pred=r.get("predicted_graph") # raw is intentionally ignored.
  if r.get("gold_graph")!=gold or not strict_graph(gold):raise RuntimeError("gold graph mismatch/semantic invalid")
  if pred is not None and not strict_graph(pred):raise RuntimeError("selected predicted graph semantic invalid")
  pm=build_messages(rows[idx]["input"],pred,j) if pred is not None else None;gm=build_messages(rows[idx]["input"],gold,j)
  if pm and stable_message(pm)!=stable_message(gm):raise RuntimeError("paired messages differ beyond graph")
  sel.append({"idx":idx,"label":r["label"],"predicted_available":pred is not None,"predicted_graph_sha256":digest(pred) if pred is not None else None,"gold_graph_sha256":digest(gold),"predicted_message_sha256":digest(pm) if pm else None,"gold_message_sha256":digest(gm)}) ;msgs.append((pm,gm))
 model=Path(model_path);config=model/"config.json";index=model/"model.safetensors.index.json"
 manifest={"protocol_version":PROTOCOL,"status":"FROZEN_BEFORE_TURN2_OUTCOMES","source_results":str(sr),"source_results_sha256":sha256(sr),"source_plan":str(sp),"source_plan_sha256":sha256(sp),"dataset_sha256":sha256(data),"oracle_sha256":sha256(oracle),"ordered_ids":ids,"ordered_ids_sha256":digest(ids),"n":128,"selected":sel,"predicted_graph_prompt_available":sum(x["predicted_available"] for x in sel),"arm_prompt_counts":{"predicted_graph":sum(x["predicted_available"] for x in sel),"gold_graph":128,"total_first_round":128+sum(x["predicted_available"] for x in sel)},"model":{"path":str(model),"revision":model_revision,"config_sha256":sha256(config) if config.is_file() else None,"weight_index_sha256":sha256(index) if index.is_file() else None},"decoder":decoder,"tools":None,"turn1_called":False,"retry_policy":"paired: replay both once if either parse fails; missing predicted: replay only unparsed gold once","render_message_sha256":digest(msgs)}
 return manifest,msgs,rows
def chat(pipe,messages,params,chunk,timings,phase):
 out=[]
 for i in range(0,len(messages),chunk):
  t=time.monotonic();z=pipe.llm.chat(messages[i:i+chunk],sampling_params=params);e=time.monotonic()-t;timings.append({"phase":phase,"start":i,"n":len(z),"elapsed_s":e});out += [x.outputs[0].text for x in z]
 return out
def run_local(manifest,msgs,rows,out,args,pipe=None):
 model=Path(args.model_path);config=model/"config.json";index=model/"model.safetensors.index.json"
 if not model.is_dir() or not config.is_file() or not index.is_file() or not model.name.endswith(args.model_revision):raise RuntimeError("pinned model directory/config/index/revision required")
 if pipe is None:
  from src.config import ExperimentConfig,ModelConfig
  from src.pipeline import Pipeline
  cfg=ExperimentConfig(model=ModelConfig(model_id=str(model),tensor_parallel_size=args.tp,gpu_memory_utilization=.88,max_model_len=32768,temperature=.6,top_p=.95,top_k=0,min_p=0,trust_remote_code=True,language_model_only=True),dataset_path=args.dataset,method="structured_enhanced",constrained_decoding=False,output_dir=str(out),name="turn2_no_premise",max_tokens_answer=16384,batch_size=args.batch_size,seed=args.seed);pipe=Pipeline(cfg);params=pipe._make_params(cfg.max_tokens_answer)
 else: params=pipe._make_params(16384)
 timings=[]; available=[x["predicted_available"] for x in manifest["selected"]];pidx=[i for i,x in enumerate(available) if x]
 pr=chat(pipe,[msgs[i][0] for i in pidx],params,args.batch_size,timings,"turn2_predicted");gr=chat(pipe,[x[1] for x in msgs],params,args.batch_size,timings,"turn2_gold")
 rawp=[None]*128;rawg=list(gr);pa=[None]*128;ga=[extract_answer(x) for x in rawg];pat=[0 if not x else 1 for x in available];gat=[1]*128
 for i,x in zip(pidx,pr):rawp[i]=x;pa[i]=extract_answer(x)
 retry=[i for i in pidx if pa[i] is None or ga[i] is None]
 if retry:
  x=chat(pipe,[msgs[i][0] for i in retry],params,args.batch_size,timings,"retry_predicted_paired");y=chat(pipe,[msgs[i][1] for i in retry],params,args.batch_size,timings,"retry_gold_paired")
  for i,a,b in zip(retry,x,y):rawp[i]=a;rawg[i]=b;pa[i]=extract_answer(a);ga[i]=extract_answer(b);pat[i]=gat[i]=2
 only=[i for i,x in enumerate(available) if not x and ga[i] is None]
 if only:
  x=chat(pipe,[msgs[i][1] for i in only],params,args.batch_size,timings,"retry_gold_missing_predicted")
  for i,a in zip(only,x):rawg[i]=a;ga[i]=extract_answer(a);gat[i]=2
 rec=[{"idx":s["idx"],"label":s["label"],"predicted_graph_prompt_available":available[i],"predicted_message_sha256":s["predicted_message_sha256"],"gold_message_sha256":s["gold_message_sha256"],"raw_predicted":rawp[i],"raw_gold":rawg[i],"predicted_graph_answer":pa[i],"gold_graph_answer":ga[i],"predicted_turn2_attempts":pat[i],"gold_turn2_attempts":gat[i]} for i,s in enumerate(manifest["selected"])]
 labels=[x["label"] for x in rec];paired=[i for i,x in enumerate(available) if x];summary={"status":"COMPLETE" if all(x in (0,1) for x in ga) and all(pa[i] in (0,1) for i in paired) else "INCOMPLETE","n":128,"ordered_ids_exact_frozen_match":True,"no_premise_guard":True,"turn1_called":False,"metrics":{"coverage_aware_all128":{"predicted_graph":metric(labels,pa),"gold_graph":metric(labels,ga)},"paired_only":{"n":len(paired),"predicted_graph":metric([labels[i] for i in paired],[pa[i] for i in paired]),"gold_graph":metric([labels[i] for i in paired],[ga[i] for i in paired])}},"transitions":transitions([labels[i] for i in paired],[pa[i] for i in paired],[ga[i] for i in paired]),"parse_complete":{"gold":all(x in (0,1) for x in ga),"predicted_where_available":all(pa[i] in (0,1) for i in paired)},"timings":timings}
 write(Path(out)/"results.json",{"records":rec});write(Path(out)/"summary.json",summary);return summary
def main():
 a=argparse.ArgumentParser();
 for x in ("source-results","source-plan","out","model-path","model-revision","expected-source-sha256","expected-plan-sha256"):a.add_argument("--"+x,required=True)
 a.add_argument("--dataset",default=str(ROOT/"datasets/corr2cause/test.csv"));a.add_argument("--oracle",default=str(ROOT/"analysis/oracle_cpdag_id.json"));a.add_argument("--seed",type=int,default=52);a.add_argument("--batch-size",type=int,default=4);a.add_argument("--tp",type=int,default=2);a.add_argument("--prepare-only",action="store_true");args=a.parse_args();out=Path(args.out)
 if out.exists() and any(out.iterdir()):raise RuntimeError("output directory must be empty")
 dec={"seed":args.seed,"batch_size":args.batch_size,"tensor_parallel_size":args.tp,"temperature":.6,"top_p":.95,"top_k":0,"min_p":0,"max_tokens_answer":16384};m,msgs,rows=preflight(args.source_results,args.source_plan,args.dataset,args.oracle,expected_source_sha256=args.expected_source_sha256,expected_plan_sha256=args.expected_plan_sha256,model_path=args.model_path,model_revision=args.model_revision,decoder=dec);write(out/"frozen_manifest.json",m)
 if args.prepare_only:print(json.dumps({"status":"PREPARED_ONLY","n":128,"predicted":m["predicted_graph_prompt_available"],"gold":128,"first_round_prompts":m["arm_prompt_counts"]["total_first_round"]},sort_keys=True));return 0
 s=run_local(m,msgs,rows,out,args);print(json.dumps({"status":s["status"],"n":128},sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
