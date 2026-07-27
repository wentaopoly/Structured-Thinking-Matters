#!/usr/bin/env python3
"""Local-only launch-plan writer; it has no submit, network, or credential path."""
from __future__ import annotations
import argparse, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def main() -> int:
    p=argparse.ArgumentParser(); p.add_argument("--gate", required=True); p.add_argument("--campaign", required=True); p.add_argument("--job-id", required=True); p.add_argument("--output-prefix", required=True); p.add_argument("--shard-index", type=int, required=True); p.add_argument("--out", required=True); a=p.parse_args()
    gate=json.loads(Path(a.gate).read_text())
    if a.shard_index not in (0,1) or gate.get("passed") is not True or gate.get("candidate") != {"campaign":a.campaign,"job_id":a.job_id,"output_prefix":a.output_prefix}: raise SystemExit("fail-closed preflight gate mismatch")
    command="CUDA_VISIBLE_DEVICES=<RELEASED_H100_LOGICAL_DEVICE> MODEL_PATH=<PINNED_QWEN35_27B_FC05_PATH> OUT=<EMPTY_OUTPUT_DIRECTORY> SHARD_INDEX=%d RUNTIME_FINGERPRINT=<ATTESTED_RUNTIME_FINGERPRINT> PYTHON_BIN=<ATTESTED_PYTHON> bash scripts/run_seed62_turn2_factorial_h100_20260727.sh" % a.shard_index
    plan={"status":"LOCAL_ONLY_PREPARED_NOT_SUBMITTED","campaign":a.campaign,"job_id":a.job_id,"output_prefix":a.output_prefix,"shard":{"num_shards":2,"shard_index":a.shard_index,"items":64,"all_four_arms_same_h100":True},"runtime":{"accelerator":"H100","tensor_parallel_size":1,"model_revision":"fc05daec18b0a78c049392ed2e771dde82bdf654","seed":62,"temperature":0.6,"top_p":0.95},"entrypoint":"scripts/run_seed62_turn2_factorial_h100_20260727.sh","worker_command_after_external_gate":command,"automatic_loser_stop":False,"gate":gate,"no_credentials_or_kubeconfig_embedded":True}
    Path(a.out).parent.mkdir(parents=True,exist_ok=True); Path(a.out).write_text(json.dumps(plan,indent=2,sort_keys=True)+"\n"); print(json.dumps({"status":plan["status"],"job_id":a.job_id},sort_keys=True)); return 0
if __name__=="__main__": raise SystemExit(main())
