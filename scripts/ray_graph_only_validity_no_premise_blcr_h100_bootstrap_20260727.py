#!/usr/bin/env python3
"""Fail-closed BLCR H100 bootstrap for one graph-only race shard."""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from scripts import ray_graph_only_validity_no_premise_blcr_a100_bootstrap_20260726 as base

RUNNER = ROOT / "scripts/run_graph_only_validity_no_premise_h100_20260727.py"
RECEIPT_HOOK = ROOT / "scripts/s3_receipt_hook_graph_only_no_premise_a100_20260726.py"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    parser.add_argument("--s3-uri", required=True)
    parser.add_argument("--runner-sha256", required=True)
    parser.add_argument("--receipt-hook-sha256", required=True)
    parser.add_argument("--num-shards", type=int, required=True)
    parser.add_argument("--shard-index", type=int, required=True)
    parser.add_argument("--s3-env-file", default="/tmp/.structured-thinking-s3.env")
    parser.add_argument("--allow-pinned-model-download", action="store_true")
    args = parser.parse_args(argv)
    if not args.allow_pinned_model_download:
        parser.error("--allow-pinned-model-download is required")
    if args.num_shards != 2 or args.shard_index not in (0, 1):
        parser.error("only one complete deterministic shard of the two-shard probe is allowed")
    if not args.s3_uri.startswith("s3://") or f"shard{args.shard_index}of2" not in args.s3_uri:
        parser.error("--s3-uri must be an independent, shard-indexed S3 prefix")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    from scripts.ray_run_qwen35_full_id_one import _maybe_reexec_in_uv_env
    _maybe_reexec_in_uv_env(target_script=Path(__file__).resolve(), target_args=sys.argv[1:] if argv is None else argv)
    if os.environ.get("VLLM_USE_V1") != "0" or os.environ.get("QWEN_ENFORCE_EAGER") != "1":
        raise RuntimeError("worker requires VLLM_USE_V1=0 and QWEN_ENFORCE_EAGER=1")
    toolchain = base.attest_system_toolchain()
    base.attest_file(RUNNER, args.runner_sha256, "H100 runner")
    base.attest_file(RECEIPT_HOOK, args.receipt_hook_sha256, "receipt hook")
    base.load_private_s3_env(args.s3_env_file)
    snapshot, downloaded = base.resolve_or_download_snapshot(args.allow_pinned_model_download)
    prepare = [sys.executable, str(RUNNER), "prepare", "--out", args.out, "--num-shards", "2", "--shard-index", str(args.shard_index)]
    if subprocess.run(prepare, cwd=ROOT, check=False).returncode:
        return 1
    attestation = Path(args.out) / "blcr_h100_bootstrap_attestation.json"
    base.atomic_json(attestation, {"accelerator": "H100", "model_id": base.MODEL_ID, "model_revision": base.MODEL_REVISION,
        "config_sha256": base.MODEL_CONFIG_SHA256, "weight_index_sha256": base.MODEL_WEIGHT_INDEX_SHA256,
        "resolved_snapshot": str(snapshot), "download_performed": downloaded, "runner_sha256": args.runner_sha256,
        "receipt_hook_sha256": args.receipt_hook_sha256, "system_toolchain": toolchain})
    command = [sys.executable, str(RUNNER), "run", "--out", args.out, "--s3-uri", args.s3_uri,
        "--s3-receipt-hook", str(RECEIPT_HOOK), "--model-path", str(snapshot), "--tp", "1", "--gpu-util", "0.80",
        "--seed", "42", "--temperature", "0.6", "--top-p", "0.95", "--max-tokens", "16384", "--batch-size", "4",
        "--num-shards", "2", "--shard-index", str(args.shard_index)]
    return subprocess.run(command, cwd=ROOT, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
