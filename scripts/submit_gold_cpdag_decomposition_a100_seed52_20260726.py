#!/usr/bin/env python3
"""Submit exactly one strictly durable UAT A100 gold-CPDAG seed-52 run.

The launcher has no outcome-dependent branches and never sends a stop request.
``--dry-run`` validates the frozen inputs and prints the exact Ray command
without contacting Ray or writing a manifest.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAY_CLI = "/Users/wentsun/ray-jobs/venv/bin/ray"
CAMPAIGN = "gold-cpdag-decomposition-a100-seed52-20260726-v3"
SUBMISSION_ID = "raysubmit_GoldA100S52V3"
MODEL_REVISION = "fc05daec18b0a78c049392ed2e771dde82bdf654"
DATASET_SHA256 = "c7bc74205a19627a9c185258d04317a42b5ed9088dce9f98cbdb76f6ce9520be"
ORACLE_SHA256 = "970fe2d254a71c727280989cd01b8697db43239c9e2e56a188fd25203f80319e"
TOOLCHAIN_ROOT = "/tmp/cornetto-conda-gcc-1140"
CC = f"{TOOLCHAIN_ROOT}/bin/x86_64-conda-linux-gnu-cc"
CXX = f"{TOOLCHAIN_ROOT}/bin/x86_64-conda-linux-gnu-g++"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def atomic_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    temporary.replace(path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--address", default="http://127.0.0.1:18265")
    parser.add_argument("--ray-cli", default=RAY_CLI)
    parser.add_argument("--working-dir", required=True, help="Frozen source bundle to upload to UAT Ray.")
    parser.add_argument("--campaign", default=CAMPAIGN)
    parser.add_argument("--s3-env-wait-seconds", type=int, default=120)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.campaign != CAMPAIGN:
        raise SystemExit("campaign is fixed to prevent accidental output-prefix reuse")
    if args.s3_env_wait_seconds < 1:
        raise SystemExit("S3 credential wait must be positive in strict durability mode")

    working_dir = Path(args.working_dir).resolve()
    expected = {
        "datasets/corr2cause/test.csv": DATASET_SHA256,
        "analysis/oracle_cpdag_id.json": ORACLE_SHA256,
    }
    for rel, expected_hash in expected.items():
        path = working_dir / rel
        if not path.is_file() or sha256(path) != expected_hash:
            raise SystemExit(f"frozen input mismatch: {rel}")
    owned = (
        "scripts/ray_gold_cpdag_decomposition_20260724.py",
        "scripts/ray_gold_cpdag_decomposition_a100_seed52_20260726.py",
        "scripts/ray_run_qwen35_full_id_one.py",
        "src/s3_artifacts.py",
        "src/pipeline.py",
    )
    source_hashes = {rel: sha256(working_dir / rel) for rel in owned}
    output = f"experiments/rebuttal_20260726/gold_decomposition/{args.campaign}/output"
    attempts = (args.s3_env_wait_seconds + 1) // 2
    entrypoint = (
        "attempt=0; while [ ! -s /tmp/.structured-thinking-s3.env ]; do "
        f"if [ \"$attempt\" -ge {attempts} ]; then "
        "echo 'S3 environment file did not appear before timeout' >&2; exit 76; fi; "
        "attempt=$((attempt + 1)); sleep 2; done; "
        "exec python scripts/ray_gold_cpdag_decomposition_a100_seed52_20260726.py "
        f"--out {output} --run-prefix {args.campaign}"
    )
    runtime_env = {
        "env_vars": {
            "QWEN_USE_UV_ENV": "1", "QWEN_UV_PYTHON": "3.11",
            "QWEN_UV_ENV_DIR": "/tmp/qwen35-attested-vllm0191-cu128-py311-env",
            "QWEN_VLLM_SPEC": "vllm==0.19.1", "QWEN_TRANSFORMERS_SPEC": "transformers==5.8.0",
            "QWEN_TORCH_BACKEND": "cu128", "QWEN_DOWNLOAD_DIR": "/tmp/qwen35-attested-hf-cache",
            "QWEN_HF_HOME": "/tmp/qwen35-attested-hf-cache", "QWEN_S3_ENV_FILE": "/tmp/.structured-thinking-s3.env",
            "QWEN_GDN_PREFILL_BACKEND": "triton", "QWEN_ENFORCE_EAGER": "1", "VLLM_USE_V1": "0",
            "CC": CC, "CXX": CXX, "PYTHONUNBUFFERED": "1",
        },
        "excludes": [".git/**", ".venv/**", "hf_models/**", "experiments/**", "**/__pycache__/**", "*.pyc", "*.log"],
    }
    metadata = {
        "project": "structured-thinking", "campaign": args.campaign, "accelerator": "A100", "cluster": "UAT",
        "seed": "52", "model_revision": MODEL_REVISION, "dataset_sha256": DATASET_SHA256, "oracle_sha256": ORACLE_SHA256,
        "sample_policy": "fixed_smoke16_then_tier128_no_outcome_selection",
    }
    command = [
        args.ray_cli, "job", "submit", "--address", args.address,
        "--submission-id", SUBMISSION_ID, "--working-dir", str(working_dir),
        "--entrypoint-num-gpus", "1", "--entrypoint-num-cpus", "8", "--entrypoint-resources", json.dumps({"accelerator_type:A100": 0.001}),
        "--metadata-json", json.dumps(metadata, separators=(",", ":")), "--runtime-env-json", json.dumps(runtime_env, separators=(",", ":")),
        "--no-wait", "--", "sh", "-lc", entrypoint,
    ]
    manifest: dict[str, object] = {
        "schema_version": 1, "campaign": args.campaign, "created_utc": datetime.now(timezone.utc).isoformat(),
        "cluster": "UAT Ray (uat-nmlp)", "ray_address": args.address, "working_dir": str(working_dir),
        "job": {"name": args.campaign, "accelerator": "A100", "seed": 52, "tensor_parallel_size": 1, "requested_submission_id": SUBMISSION_ID, "submission_id": None, "submit_status": "DRY_RUN" if args.dry_run else "SUBMITTING"},
        "model": {"id": "Qwen/Qwen3.5-27B", "revision": MODEL_REVISION},
        "dataset": {"sha256": DATASET_SHA256}, "oracle": {"sha256": ORACLE_SHA256}, "source_hashes": source_hashes,
        "sample_policy": {"smoke_n": 16, "tier_cap": 128, "fixed_tier": 128, "outcome_selection": "prohibited"},
        "runtime": {"vllm": "0.19.1", "transformers": "5.8.0", "max_model_len": 32768, "batch_size": 4, "gpu_memory_utilization": 0.80, "enforce_eager": True, "gdn_prefill_backend": "triton", "vllm_use_v1": False},
        "s3": {"run_prefix": args.campaign, "strict": True, "worker_env_file": "/tmp/.structured-thinking-s3.env", "credentials_in_runtime_env": False},
        "semantic_difference_from_nextron_seed42": "seed 52 (not 42); TP1 A100 rather than TP2 Nextron; A100 uses 0.80 memory utilization and eager mode. The frozen dataset/oracle, prompt, decoding parameters, max length, batch size, smoke IDs and 128-record tier are otherwise matched.",
    }
    if args.dry_run:
        print(json.dumps({"manifest": manifest, "ray_command": command}, indent=2, sort_keys=True))
        return 0

    manifest_path = ROOT / "experiments/rebuttal_20260726/gold_decomposition" / f"{args.campaign}.launch.json"
    if manifest_path.exists():
        raise SystemExit(f"refusing to overwrite existing manifest: {manifest_path}")
    atomic_json(manifest_path, manifest)
    result = subprocess.run(command, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
    import re
    match = re.search(r"raysubmit_[A-Za-z0-9]+", result.stdout)
    job = manifest["job"]
    assert isinstance(job, dict)
    job.update({"submission_id": match.group(0) if match else None, "submit_status": "SUBMITTED" if result.returncode == 0 and match else "FAILED", "returncode": result.returncode, "submitted_utc": datetime.now(timezone.utc).isoformat()})
    if result.returncode != 0 or not match:
        job["submit_output_tail"] = result.stdout[-4000:]
    atomic_json(manifest_path, manifest)
    print(json.dumps({"manifest": str(manifest_path), **job}, sort_keys=True))
    return 0 if result.returncode == 0 and match else (result.returncode or 1)


if __name__ == "__main__":
    raise SystemExit(main())
