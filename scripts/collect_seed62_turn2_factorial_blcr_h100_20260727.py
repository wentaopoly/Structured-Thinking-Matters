#!/usr/bin/env python3
"""Local post-collection contract: shard_valid requires terminal Ray, receipt, revalidation."""
from __future__ import annotations
import argparse, importlib.util, json, tarfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("v",ROOT/"analysis/validate_seed62_turn2_factorial_h100_20260727.py");v=importlib.util.module_from_spec(spec);assert spec.loader;spec.loader.exec_module(v)
def main():
 p=argparse.ArgumentParser();p.add_argument("--ray-terminal-json",required=True);p.add_argument("--receipt",required=True);p.add_argument("--artifact-dir",required=True);p.add_argument("--report",required=True);p.add_argument("--expected-submission-id",required=True);p.add_argument("--expected-s3-uri",required=True);a=p.parse_args();ray=json.loads(Path(a.ray_terminal_json).read_text());receipt=json.loads(Path(a.receipt).read_text());errors=[]
 if ray.get("submission_id")!=a.expected_submission_id or ray.get("status")!="SUCCEEDED" or ray.get("exit_code")!=0:errors.append("ray_not_succeeded_exit0")
 if receipt.get("status")!="SUCCESS" or receipt.get("stage")!="final" or receipt.get("s3_uri")!=a.expected_s3_uri:errors.append("final_receipt_invalid")
 check=v.validate_shard(Path(a.artifact_dir),ROOT/"datasets/corr2cause/test.csv",ROOT/"analysis/oracle_cpdag_id.json")
 if not check.get("shard_valid"):errors.append("independent_local_revalidation_failed")
 value={"shard_valid":not errors,"outcome_evidence":False,"validation_errors":errors,"ray_terminal":ray,"receipt":receipt,"independent_shard_validation":check};Path(a.report).parent.mkdir(parents=True,exist_ok=True);Path(a.report).write_text(json.dumps(value,indent=2,sort_keys=True)+"\n");print(json.dumps(value,sort_keys=True));return 0 if value["shard_valid"] else 1
if __name__=="__main__":raise SystemExit(main())
