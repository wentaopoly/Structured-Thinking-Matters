#!/usr/bin/env python3
"""Make deterministic source-bound Corr2Cause manifests."""
from __future__ import annotations
import argparse, csv, hashlib
from pathlib import Path
from gpt_matched_common import DATASET_ROWS, DATASET_SHA256, atomic_json, canonical, sha256_file

def proportional_allocation(groups, target=50):
    """At least one per nonempty stratum, then largest-remainder proportional allocation."""
    if target < len(groups): raise ValueError("smoke target cannot preserve every stratum")
    allocation={key:1 for key in groups}; remaining=target-len(groups)
    weights={key:max(0,len(value)-1) for key,value in groups.items()}; total=sum(weights.values())
    quotas={key:(remaining*weights[key]/total if total else 0) for key in groups}
    for key in groups: allocation[key]+=int(quotas[key])
    leftovers=target-sum(allocation.values())
    for key in sorted(groups,key=lambda k:(-(quotas[k]-int(quotas[k])),k))[:leftovers]: allocation[key]+=1
    return allocation
def rows(dataset: Path, mode: str):
    if sha256_file(dataset) != DATASET_SHA256: raise SystemExit("refusing non-frozen dataset SHA-256")
    with dataset.open(newline="", encoding="utf-8") as f: source = list(csv.DictReader(f))
    if len(source) != DATASET_ROWS: raise SystemExit("refusing dataset with wrong row count")
    result=[]
    for i,row in enumerate(source,1):
        q=row["input"]; qsha=hashlib.sha256(q.encode()).hexdigest()
        eid="corr2cause-"+hashlib.sha256(f"{i}:{qsha}".encode()).hexdigest()[:20]
        result.append({"example_id":eid,"source_row":i,"question":q,"question_sha256":qsha,
          "gold_label":int(row["label"]),"num_variables":int(row["num_variables"]),"template":row["template"]})
    if mode == "smoke":
        groups={key:[x for x in result if (x["gold_label"],x["num_variables"])==key] for key in sorted({(x["gold_label"],x["num_variables"]) for x in result})}
        allocation=proportional_allocation(groups,50); chosen=[]
        for key,pool in groups.items():
            chosen += sorted(pool,key=lambda x:hashlib.sha256(x["example_id"].encode()).hexdigest())[:allocation[key]]
        result=sorted(chosen,key=lambda x:x["source_row"])
    # Stable ID ranking makes the two arm orders exactly balanced when n is even (off by
    # at most one for odd-sized smoke sets), without using mutable run-time state.
    for rank,x in enumerate(sorted(result,key=lambda x:x["example_id"])):
        x["interleaving_order"]="BS" if rank%2==0 else "SB"
    return result
def main():
    p=argparse.ArgumentParser(); p.add_argument("--dataset",default="data/corr2cause_test.csv"); p.add_argument("--output",required=True)
    p.add_argument("--mode",choices=("smoke","full"),required=True); a=p.parse_args()
    r=rows(Path(a.dataset),a.mode); out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text("".join(canonical(x)+"\n" for x in r),encoding="utf-8")
    atomic_json(str(out)+".meta.json", {"dataset_sha256":DATASET_SHA256,"dataset_rows":DATASET_ROWS,"mode":a.mode,
      "manifest_sha256":sha256_file(out),"n_examples":len(r),"stratification":"(gold_label,num_variables); deterministic SHA-256 rank; 50-item min-one proportional largest-remainder smoke"})
if __name__ == "__main__": main()
