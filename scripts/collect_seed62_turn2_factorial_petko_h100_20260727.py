#!/usr/bin/env python3
"""Petko shard1 collection guard layered on the audited local collector.

It performs no network access.  The Ray terminal JSON and final S3 receipt
must be obtained by an authorized operator and supplied as local files.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE_COLLECTOR = ROOT / "scripts/collect_seed62_turn2_factorial_blcr_h100_20260727.py"
NAMESPACE = "demo-nmlp-3cs"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--launch-manifest", required=True); parser.add_argument("--ray-terminal-json", required=True)
    parser.add_argument("--receipt", required=True); parser.add_argument("--artifact-dir", required=True); parser.add_argument("--report", required=True)
    parser.add_argument("--expected-submission-id", required=True); parser.add_argument("--expected-s3-uri", required=True)
    args = parser.parse_args(argv)
    launch = json.loads(Path(args.launch_manifest).read_text())
    request, target = launch.get("request", {}), launch.get("target", {})
    if (launch.get("status") != "SUBMITTED" or target.get("cluster") != "petko" or target.get("namespace") != NAMESPACE
            or request.get("submission_id") != args.expected_submission_id or request.get("s3_uri") != args.expected_s3_uri
            or request.get("shard") != {"num_shards": 2, "shard_index": 1, "start": 64, "stop_exclusive": 128}):
        raise SystemExit("launch manifest is not a submitted Petko positions64:128 shard1 binding")
    command = [sys.executable, str(BASE_COLLECTOR), "--ray-terminal-json", args.ray_terminal_json, "--receipt", args.receipt,
        "--artifact-dir", args.artifact_dir, "--report", args.report, "--expected-submission-id", args.expected_submission_id,
        "--expected-s3-uri", args.expected_s3_uri]
    result = subprocess.run(command, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
    report = json.loads(Path(args.report).read_text()) if Path(args.report).is_file() else {"shard_valid": False, "validation_errors": ["base_collector_did_not_write_report"]}
    errors = list(report.get("validation_errors", []))
    try:
        frozen = json.loads((Path(args.artifact_dir) / "frozen_manifest.json").read_text())
        if frozen.get("shard") != {"num_shards": 2, "shard_index": 1, "assignment": "contiguous_ordered_id_slice", "start": 64, "stop_exclusive": 128, "all_four_arms_per_item_same_h100": True}:
            errors.append("artifact_not_positions64_128_shard1")
    except (OSError, json.JSONDecodeError):
        errors.append("artifact_frozen_manifest_unreadable")
    report.update({"shard_valid": result.returncode == 0 and not errors, "validation_errors": errors,
                   "petko_collection_binding": {"campaign": launch.get("campaign"), "positions": [64, 128], "namespace": NAMESPACE}})
    Path(args.report).write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"shard_valid": report["shard_valid"], "validation_errors": errors}, sort_keys=True))
    return 0 if report["shard_valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
