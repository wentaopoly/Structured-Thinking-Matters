#!/usr/bin/env python3
"""BLCR worker bootstrap for one seed62 factorial shard; no stop path exists."""
from __future__ import annotations
import argparse, hashlib, importlib.metadata, json, os, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
from scripts import ray_graph_only_validity_no_premise_blcr_a100_bootstrap_20260726 as base
RUNNER=ROOT/"scripts/ray_seed62_turn2_factorial_h100_20260727.py"
VALIDATOR=ROOT/"analysis/validate_seed62_turn2_factorial_h100_20260727.py"
RECEIPT=ROOT/"scripts/s3_receipt_hook_graph_only_no_premise_a100_20260726.py"
def sha(path):
 h=hashlib.sha256();
 with path.open("rb") as f:
  for b in iter(lambda:f.read(1<<20),b""): h.update(b)
 return h.hexdigest()
def args():
 p=argparse.ArgumentParser();p.add_argument("--out",required=True);p.add_argument("--s3-uri",required=True);p.add_argument("--shard-index",type=int,required=True);p.add_argument("--runner-sha256",required=True);p.add_argument("--validator-sha256",required=True);p.add_argument("--receipt-hook-sha256",required=True);p.add_argument("--s3-env-file",default="/tmp/.structured-thinking-s3.env");p.add_argument("--allow-pinned-model-download",action="store_true");a=p.parse_args()
 if a.shard_index not in (0,1) or f"shard{a.shard_index}of2" not in a.s3_uri or not a.allow_pinned_model_download:p.error("requires one shard-indexed S3 prefix and explicit pinned model download authorization")
 return a
def main():
 a=args();from scripts.ray_run_qwen35_full_id_one import _maybe_reexec_in_uv_env
 _maybe_reexec_in_uv_env(target_script=Path(__file__).resolve(),target_args=sys.argv[1:])
 if os.environ.get("VLLM_USE_V1")!="0" or os.environ.get("QWEN_ENFORCE_EAGER")!="1":raise RuntimeError("requires eager vLLM V0")
 toolchain=base.attest_system_toolchain();base.attest_file(RUNNER,a.runner_sha256,"factorial runner");base.attest_file(VALIDATOR,a.validator_sha256,"factorial validator");base.attest_file(RECEIPT,a.receipt_hook_sha256,"receipt hook")
 hardware=subprocess.check_output(["nvidia-smi","--query-gpu=name,driver_version,memory.total","--format=csv,noheader"],text=True).splitlines()
 if len(hardware)!=1 or "H100" not in hardware[0].upper():raise RuntimeError(f"requires exactly one Ray-visible H100, got {hardware}")
 # Credentials enter only here, after code/runtime attestation, and are never persisted.
 base.load_private_s3_env(a.s3_env_file);snapshot,downloaded=base.resolve_or_download_snapshot(True)
 import torch
 runtime={"toolchain":toolchain,"hardware":hardware,"vllm":importlib.metadata.version("vllm"),"transformers":importlib.metadata.version("transformers"),"python":sys.version,"cuda":torch.version.cuda}
 fingerprint=hashlib.sha256(json.dumps(runtime,sort_keys=True).encode()).hexdigest()
 command=[sys.executable,str(RUNNER),"--source-results",str(ROOT/"experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62/results.json"),"--source-plan",str(ROOT/"experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62/frozen_plan.json"),"--source-validation",str(ROOT/"experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62_validation.json"),"--expected-source-sha256","f3eb2a5427cf6c768a058d4f9a2aed352053db9ce8ea8fed75f248093d8a8ae4","--expected-plan-sha256","e311077f59d08ed9232394261d479caad717de658fe661d054301cdf92d8db90","--expected-source-validation-sha256","fdadab607fc2ce233ec288d5fd6ba33a7979174d564f72f58d5d90f8b57cac98","--model-path",str(snapshot),"--model-revision",base.MODEL_REVISION,"--seed","62","--tp","1","--num-shards","2","--shard-index",str(a.shard_index),"--runtime-fingerprint",fingerprint,"--out",a.out]
 if subprocess.run(command,cwd=ROOT,check=False).returncode:return 1
 Path(a.out,"blcr_bootstrap_attestation.json").write_text(json.dumps({"accelerator":"H100","runtime_fingerprint":fingerprint,"runtime":runtime,"model_revision":base.MODEL_REVISION,"download_performed":downloaded,"runner_sha256":a.runner_sha256,"validator_sha256":a.validator_sha256,"receipt_hook_sha256":a.receipt_hook_sha256},indent=2,sort_keys=True)+"\n")
 if subprocess.run([sys.executable,str(VALIDATOR),"--out",a.out,"--shard-only"],cwd=ROOT,check=False).returncode:return 1
 return subprocess.run([sys.executable,str(RECEIPT),"final",a.out,a.s3_uri],cwd=ROOT,check=False).returncode
if __name__=="__main__":raise SystemExit(main())
