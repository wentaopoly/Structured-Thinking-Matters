#!/usr/bin/env python3
"""Attested BLCR Ray submit contract for one H100 factorial shard.

It defaults to dry-run. --execute is the only path that invokes kubectl/Ray.
"""
from __future__ import annotations
import argparse, hashlib, json, os, re, subprocess, zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
ROOT=Path(__file__).resolve().parents[1]
RUNNER="scripts/ray_seed62_turn2_factorial_h100_20260727.py"; VALIDATOR="analysis/validate_seed62_turn2_factorial_h100_20260727.py"; BOOTSTRAP="scripts/ray_seed62_turn2_factorial_blcr_h100_bootstrap_20260727.py"; RECEIPT="scripts/s3_receipt_hook_graph_only_no_premise_a100_20260726.py"
REQUIRED=(RUNNER,VALIDATOR,BOOTSTRAP,RECEIPT,"scripts/ray_gold_cpdag_turn2_no_premise_20260726.py","scripts/ray_gold_cpdag_decomposition_20260724.py","scripts/ray_graph_only_validity_no_premise_blcr_a100_bootstrap_20260726.py","scripts/ray_run_qwen35_full_id_one.py","datasets/corr2cause/test.csv","analysis/oracle_cpdag_id.json","pyproject.toml","run.py","src/__init__.py","src/cladder.py","src/config.py","src/evaluate.py","src/pipeline.py","src/prompts.py","src/s3_artifacts.py","src/schema.py","experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62/results.json","experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62/frozen_plan.json","experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62_validation.json")
NAMESPACE="demo-nmlp-3cs"; HEAD_POD="blcr-ray-cluster-head-2vxf8"
def sha(p):
 h=hashlib.sha256();
 with Path(p).open("rb") as f:
  for b in iter(lambda:f.read(1<<20),b""):h.update(b)
 return h.hexdigest()
def attest_zip(path,hashes):
 if not path.is_absolute() or path.suffix!=".zip" or not path.is_file() or not zipfile.is_zipfile(path):raise SystemExit("--local-zip must be an existing absolute safe zip")
 with zipfile.ZipFile(path) as z:
  raw_names=[info.filename.rstrip("/") for info in z.infolist() if info.filename.rstrip("/")]
  if len(raw_names)!=len(set(raw_names)):raise SystemExit("duplicate zip member")
  names=set(raw_names)
  for name in REQUIRED:
   if name not in names or sha_bytes(z.read(name))!=hashes[name]:raise SystemExit("remote zip attestation mismatch")
  if any(PurePosixPath(n).is_absolute() or any(part in ("",".","..") for part in PurePosixPath(n).parts) for n in names):raise SystemExit("unsafe zip member")
 return {"path":str(path),"sha256":sha(path),"members":hashes}
def sha_bytes(data):return hashlib.sha256(data).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument("--campaign",required=True);p.add_argument("--submission-id",required=True);p.add_argument("--s3-uri",required=True);p.add_argument("--shard-index",type=int,required=True);p.add_argument("--gate",required=True);p.add_argument("--local-zip",required=True);p.add_argument("--remote-zip",required=True);p.add_argument("--kubeconfig",required=True);p.add_argument("--namespace",required=True);p.add_argument("--head-pod",required=True);p.add_argument("--manifest",required=True);p.add_argument("--execute",action="store_true");a=p.parse_args()
 if a.shard_index not in (0,1) or not re.fullmatch(r"raysubmit_[A-Za-z0-9]+",a.submission_id) or f"shard{a.shard_index}of2" not in a.campaign or not a.s3_uri.rstrip("/").endswith(a.campaign):p.error("unique shard-indexed campaign/ID/S3 identity required")
 if a.namespace!=NAMESPACE or a.head_pod!=HEAD_POD or not Path(a.kubeconfig).is_absolute() or not Path(a.kubeconfig).is_file():p.error("exact BLCR namespace/head and an existing absolute kubeconfig are required")
 remote_zip=Path(a.remote_zip)
 if not remote_zip.is_absolute() or remote_zip.suffix!=".zip" or ".." in remote_zip.parts:p.error("--remote-zip must be a safe absolute zip path")
 gate=json.loads(Path(a.gate).read_text());created=datetime.fromisoformat(gate["created_utc"].replace("Z","+00:00"));candidate=gate.get("candidate",{})
 age=(datetime.now(timezone.utc)-created).total_seconds()
 common_gate=("operational_attestation_fresh","compiler_runtime","ray_job_id_absent","output_prefix_empty")
 gate_fields=gate.get("gate",{});mode=gate.get("submission_mode","immediate")
 capacity_ok=(mode=="immediate" and gate_fields.get("physical_h100_idle") is True and gate_fields.get("logical_ray_idle") is True) or (mode=="queue_for_next_h100" and gate_fields.get("queue_admissible") is True)
 if gate.get("passed") is not True or age < -30 or age>300 or not capacity_ok or any(gate_fields.get(key) is not True for key in common_gate) or gate.get("validation_errors") or gate.get("scheduling_outcome_metrics_used") is not False or candidate!={"campaign":a.campaign,"job_id":a.submission_id,"output_prefix":a.s3_uri}:raise SystemExit("fresh <=300s external gate does not bind and prove this candidate")
 hashes={x:sha(ROOT/x) for x in REQUIRED};package=attest_zip(Path(a.local_zip),hashes);runtime={"env_vars":{"QWEN_USE_UV_ENV":"1","QWEN_UV_PYTHON":"3.11","QWEN_UV_ENV_DIR":"/tmp/qwen35-attested-vllm0191-cu128-py311-env","QWEN_VLLM_SPEC":"vllm==0.19.1","QWEN_TRANSFORMERS_SPEC":"transformers==5.8.0","QWEN_TORCH_BACKEND":"cu128","QWEN_DOWNLOAD_DIR":"/tmp/qwen35-attested-hf-cache","QWEN_HF_HOME":"/tmp/qwen35-attested-hf-cache","QWEN_S3_ENV_FILE":"/tmp/.structured-thinking-s3.env","QWEN_GDN_PREFILL_BACKEND":"triton","QWEN_ENFORCE_EAGER":"1","VLLM_USE_V1":"0","CC":"/usr/bin/gcc","CXX":"/usr/bin/g++","PYTHONUNBUFFERED":"1"},"excludes":[".git/**",".venv/**","hf_models/**","**/__pycache__/**","*.pyc","*.log"]}
 metadata={"campaign":a.campaign,"accelerator":"H100","tensor_parallel_size":"1","shard":f"{a.shard_index}of2","model_revision":"fc05daec18b0a78c049392ed2e771dde82bdf654","runner_sha256":hashes[RUNNER],"validator_sha256":hashes[VALIDATOR],"bootstrap_sha256":hashes[BOOTSTRAP],"source_results_sha256":hashes["experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62/results.json"],"automatic_loser_stop":"false"};cmd=["kubectl","--kubeconfig",a.kubeconfig,"--namespace",a.namespace,"exec",a.head_pod,"--","ray","job","submit","--address","http://127.0.0.1:8265","--submission-id",a.submission_id,"--working-dir",a.remote_zip,"--entrypoint-num-gpus","1","--entrypoint-num-cpus","8","--entrypoint-resources",json.dumps({"accelerator_type:H100":.001}),"--runtime-env-json",json.dumps(runtime,separators=(",",":")),"--metadata-json",json.dumps(metadata,separators=(",",":")),"--no-wait","--","python",BOOTSTRAP,"--out",f"experiments/rebuttal_20260726/gold_cpdag_decomposition/{a.campaign}","--s3-uri",a.s3_uri,"--shard-index",str(a.shard_index),"--runner-sha256",hashes[RUNNER],"--validator-sha256",hashes[VALIDATOR],"--receipt-hook-sha256",hashes[RECEIPT],"--allow-pinned-model-download"]
 value={"status":"SUBMITTING" if a.execute else "DRY_RUN_LOCAL_ONLY","created_utc":datetime.now(timezone.utc).isoformat(),"campaign":a.campaign,"request":{"submission_id":a.submission_id,"s3_uri":a.s3_uri,"shard_index":a.shard_index},"gate":{"path":a.gate,"sha256":sha(a.gate)},"package":package,"source_hashes":hashes,"job":{"resources":{"accelerator_type:H100":.001,"num_gpus":1},"runtime_env":runtime,"metadata":metadata,"submission_id":None},"automatic_loser_stop":False,"command":cmd}
 if Path(a.manifest).exists():raise SystemExit("refusing to overwrite launch manifest")
 Path(a.manifest).parent.mkdir(parents=True,exist_ok=True);Path(a.manifest).write_text(json.dumps(value,indent=2,sort_keys=True)+"\n")
 if not a.execute:print(json.dumps({"status":value["status"],"manifest":a.manifest},sort_keys=True));return 0
 result=subprocess.run(cmd,cwd=ROOT,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=False);value["job"].update({"returncode":result.returncode,"submission_id":a.submission_id if result.returncode==0 and a.submission_id in result.stdout else None,"submit_output_tail":result.stdout[-4000:]});value["status"]="SUBMITTED" if value["job"]["submission_id"] else "FAILED";Path(a.manifest).write_text(json.dumps(value,indent=2,sort_keys=True)+"\n");return 0 if value["status"]=="SUBMITTED" else 1
if __name__=="__main__":raise SystemExit(main())
