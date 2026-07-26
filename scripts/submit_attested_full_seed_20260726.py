#!/usr/bin/env python3
"""Submit the frozen 3-seed x 2-arm Corr2Cause campaign to Ray.

S3 credentials are deliberately absent from Ray runtime_env.  Before using
this launcher, copy the approved mode-0600 env file to
``/tmp/.structured-thinking-s3.env`` on each Ray worker.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RAY = "/Users/wentsun/ray-jobs/venv/bin/ray"
MODEL_REVISION = "fc05daec18b0a78c049392ed2e771dde82bdf654"
FULL_DATASET_SHA256 = "c7bc74205a19627a9c185258d04317a42b5ed9088dce9f98cbdb76f6ce9520be"
SHARD_DIR = Path("datasets/corr2cause_shards/attested_fullid_weighted4")
METHODS = ("baseline_enhanced", "structured_enhanced")
SEEDS = (42, 52, 62)
ACCELERATOR_BY_SHARD = {0: "H100", 1: "H100", 2: "H100", 3: "A100"}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def atomic_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    temp.replace(path)


def source_hashes() -> dict[str, str]:
    paths = (
        ".rayignore",
        "run.py",
        "pyproject.toml",
        "src/config.py",
        "src/pipeline.py",
        "src/prompts.py",
        "src/schema.py",
        "src/evaluate.py",
        "src/s3_artifacts.py",
        "scripts/ray_run_qwen35_full_id_one.py",
        "scripts/submit_attested_full_seed_20260726.py",
    )
    return {path: sha256(ROOT / path) for path in paths}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--address", default="http://127.0.0.1:18265")
    parser.add_argument("--ray-cli", default=DEFAULT_RAY)
    parser.add_argument(
        "--working-dir",
        default=str(ROOT),
        help="Minimal frozen source directory uploaded to Ray.",
    )
    parser.add_argument(
        "--campaign",
        default="qwen35-attested-fullid-fc05daec-20260726-v1",
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--max-samples", type=int, default=0)
    args = parser.parse_args()

    if sha256(ROOT / "datasets/corr2cause/test.csv") != FULL_DATASET_SHA256:
        raise SystemExit("frozen full dataset SHA-256 mismatch")
    shard_hashes = {}
    for shard in range(4):
        rel = SHARD_DIR / f"shard_{shard:02d}.csv"
        shard_hashes[shard] = sha256(ROOT / rel)

    campaign_dir = ROOT / "experiments/rebuttal_20260726/full_seed_matched"
    manifest_path = campaign_dir / f"{args.campaign}.launch.json"
    payload = {
        "schema_version": 1,
        "campaign": args.campaign,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "ray_address": args.address,
        "ray_working_dir": str(Path(args.working_dir).resolve()),
        "model": {
            "id": "Qwen/Qwen3.5-27B",
            "revision": MODEL_REVISION,
        },
        "dataset": {
            "path": "datasets/corr2cause/test.csv",
            "sha256": FULL_DATASET_SHA256,
            "expected_n": 1162,
            "shard_dir": str(SHARD_DIR),
            "shard_sha256": {f"{key:02d}": value for key, value in shard_hashes.items()},
        },
        "matrix": {
            "methods": list(METHODS),
            "seeds": list(SEEDS),
            "shards": 4,
            "accelerator_by_shard": {
                f"{key:02d}": value for key, value in ACCELERATOR_BY_SHARD.items()
            },
        },
        "runtime": {
            "python": "3.11",
            "vllm": "0.19.1",
            "transformers": "5.8.0",
            "torch_backend": "cu128",
            "temperature": 0.6,
            "top_p": 0.95,
            "top_k": 0,
            "min_p": 0.0,
            "max_model_len": 32768,
            "max_tokens_kg": 16384,
            "max_tokens_answer": 16384,
            "batch_size": 16,
            "constrained_decoding": True,
        },
        "source_sha256": source_hashes(),
        "s3": {
            "run_prefix": args.campaign,
            "worker_env_file": "/tmp/.structured-thinking-s3.env",
            "strict": True,
            "credentials_in_runtime_env": False,
        },
        "max_samples": args.max_samples,
        "jobs": [],
    }
    atomic_json(manifest_path, payload)

    for seed in SEEDS:
        for method in METHODS:
            for shard in range(4):
                shard_text = f"{shard:02d}"
                accelerator = ACCELERATOR_BY_SHARD[shard]
                name = (
                    f"qwen35-attested-{method}-s{seed}-"
                    f"shard{shard_text}-fc05daec-v1"
                )
                env_vars = {
                    "QWEN_CAMPAIGN": args.campaign,
                    "QWEN_METHOD": method,
                    "QWEN_SEED": str(seed),
                    "QWEN_EXPERIMENT_NAME": name,
                    "QWEN_DATASET_PATH": str(SHARD_DIR / f"shard_{shard_text}.csv"),
                    "QWEN_EXPECTED_FULL_DATASET_SHA256": FULL_DATASET_SHA256,
                    "QWEN_EXPECTED_SHARD_SHA256": shard_hashes[shard],
                    "QWEN_MODEL_REVISION": MODEL_REVISION,
                    "QWEN_TP": "1",
                    "QWEN_BATCH_SIZE": "16",
                    "QWEN_GPU_UTIL": "0.88",
                    "QWEN_MAX_MODEL_LEN": "32768",
                    "QWEN_MAX_TOKENS_KG": "16384",
                    "QWEN_MAX_TOKENS_ANSWER": "16384",
                    "QWEN_GDN_PREFILL_BACKEND": "triton",
                    "QWEN_USE_UV_ENV": "1",
                    "QWEN_UV_PYTHON": "3.11",
                    "QWEN_UV_ENV_DIR": "/tmp/qwen35-attested-vllm0191-cu128-py311-env",
                    "QWEN_VLLM_SPEC": "vllm==0.19.1",
                    "QWEN_TRANSFORMERS_SPEC": "transformers==5.8.0",
                    "QWEN_TORCH_BACKEND": "cu128",
                    "QWEN_VLLM_USE_V1": "0",
                    "QWEN_HF_HOME": "/tmp/qwen35-attested-hf-cache",
                    "QWEN_DOWNLOAD_DIR": "/tmp/qwen35-attested-hf-cache",
                    "QWEN_S3_ENV_FILE": "/tmp/.structured-thinking-s3.env",
                    "QWEN_S3_RESTORE": "1",
                    "QWEN_S3_SYNC_INTERVAL": "300",
                    "QWEN_S3_TIMEOUT": "120",
                    "QWEN_S3_STRICT": "1",
                    "QWEN_S3_RUN_PREFIX": args.campaign,
                    "QWEN_MAX_SAMPLES": str(args.max_samples),
                    "PYTHONUNBUFFERED": "1",
                }
                runtime_env = {
                    "env_vars": env_vars,
                    "excludes": [
                        ".git/**",
                        ".venv/**",
                        "hf_models/**",
                        "experiments/**",
                        "**/__pycache__/**",
                        "*.pyc",
                        "*.log",
                    ],
                }
                metadata = {
                    "project": "structured-thinking",
                    "campaign": args.campaign,
                    "method": method,
                    "seed": str(seed),
                    "shard": shard_text,
                    "accelerator": accelerator,
                    "model_revision": MODEL_REVISION,
                    "dataset_sha256": FULL_DATASET_SHA256,
                    "shard_sha256": shard_hashes[shard],
                }
                cmd = [
                    args.ray_cli,
                    "job",
                    "submit",
                    "--address",
                    args.address,
                    "--working-dir",
                    str(Path(args.working_dir).resolve()),
                    "--entrypoint-num-gpus",
                    "1",
                    "--entrypoint-num-cpus",
                    "8",
                    "--entrypoint-resources",
                    json.dumps({f"accelerator_type:{accelerator}": 0.001}),
                    "--metadata-json",
                    json.dumps(metadata, separators=(",", ":")),
                    "--runtime-env-json",
                    json.dumps(runtime_env, separators=(",", ":")),
                    "--no-wait",
                    "--",
                    "python",
                    "scripts/ray_run_qwen35_full_id_one.py",
                ]
                record = {
                    "name": name,
                    "method": method,
                    "seed": seed,
                    "shard": shard,
                    "accelerator": accelerator,
                    "submitted_utc": None,
                    "submission_id": None,
                    "submit_status": "DRY_RUN" if args.dry_run else "SUBMITTING",
                }
                payload["jobs"].append(record)
                atomic_json(manifest_path, payload)
                if args.dry_run:
                    print(json.dumps(record, sort_keys=True))
                    continue
                result = subprocess.run(
                    cmd,
                    cwd=ROOT,
                    check=False,
                    text=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                )
                match = re.search(r"raysubmit_[A-Za-z0-9]+", result.stdout)
                record["submitted_utc"] = datetime.now(timezone.utc).isoformat()
                record["submission_id"] = match.group(0) if match else None
                record["submit_status"] = (
                    "SUBMITTED" if result.returncode == 0 and match else "FAILED"
                )
                record["returncode"] = result.returncode
                if record["submit_status"] == "FAILED":
                    record["submit_output_tail"] = result.stdout[-4000:]
                atomic_json(manifest_path, payload)
                print(json.dumps(record, sort_keys=True), flush=True)
                if record["submit_status"] == "FAILED":
                    return result.returncode or 1

    print(json.dumps({"manifest": str(manifest_path), "jobs": len(payload["jobs"])}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
