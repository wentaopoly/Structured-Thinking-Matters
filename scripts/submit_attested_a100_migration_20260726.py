#!/usr/bin/env python3
"""Move the six authoritative shard-03 A100 jobs from BLCR to UAT.

This launcher preserves the frozen model, data, prompts, runtime settings, and
method/seed matrix.  It changes only the Ray cluster and the S3 run prefix, so
the migrated jobs cannot collide with a BLCR job that was not stopped.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RAY_CLI = "/Users/wentsun/ray-jobs/venv/bin/ray"
MODEL_REVISION = "fc05daec18b0a78c049392ed2e771dde82bdf654"
FULL_DATASET_SHA256 = (
    "c7bc74205a19627a9c185258d04317a42b5ed9088dce9f98cbdb76f6ce9520be"
)
SHARD_SHA256 = (
    "7364dfe604edf22564e06fef9729deb8ef6bb87edc2fd7dea72af3a3734c5192"
)
SOURCE_CAMPAIGN = "qwen35-attested-fullid-fc05daec-20260726-v3-blcr-head"
DEFAULT_CAMPAIGN = "qwen35-attested-fullid-fc05daec-20260726-v3-uat-a100"
TOOLCHAIN_ROOT = "/tmp/cornetto-conda-gcc-1140"
CC = os.environ.get(
    "QWEN_LAUNCH_CC", f"{TOOLCHAIN_ROOT}/bin/x86_64-conda-linux-gnu-cc"
)
CXX = os.environ.get(
    "QWEN_LAUNCH_CXX", f"{TOOLCHAIN_ROOT}/bin/x86_64-conda-linux-gnu-g++"
)
METHODS = ("baseline_enhanced", "structured_enhanced")
SEEDS = (42, 52, 62)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def atomic_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    temporary.replace(path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--address", default="http://127.0.0.1:18265")
    parser.add_argument("--ray-cli", default=RAY_CLI)
    parser.add_argument("--working-dir", required=True)
    parser.add_argument(
        "--ray-working-dir-uri",
        default="",
        help=(
            "Optional pre-uploaded gcs://_ray_pkg_*.zip URI. Local --working-dir "
            "is still used for frozen-data validation and manifest provenance."
        ),
    )
    parser.add_argument(
        "--submission-id-prefix",
        default="",
        help=(
            "Optional alphanumeric prefix used to create deterministic Ray job "
            "IDs. The final IDs are raysubmit_<prefix><B|S><seed>."
        ),
    )
    parser.add_argument("--campaign", default=DEFAULT_CAMPAIGN)
    parser.add_argument("--target-accelerator", default="A100")
    parser.add_argument("--target-cluster", default="UAT")
    parser.add_argument("--target-namespace", default="uat-nmlp")
    parser.add_argument("--job-name-suffix", default="uat-a100")
    parser.add_argument("--gpu-util", type=float, default=0.80)
    parser.add_argument(
        "--enforce-eager",
        action=argparse.BooleanOptionalAction,
        default=True,
    )
    parser.add_argument(
        "--migration-reason",
        default="Use the only currently idle A100 without preempting other jobs",
    )
    parser.add_argument(
        "--superseded-manifest",
        help="Optional prior replacement manifest superseded by this campaign.",
    )
    parser.add_argument(
        "--origin-manifest",
        default=str(
            ROOT
            / "experiments/rebuttal_20260726/full_seed_matched"
            / f"{SOURCE_CAMPAIGN}.launch.json"
        ),
    )
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    working_dir = Path(args.working_dir).resolve()
    ray_working_dir = args.ray_working_dir_uri or str(working_dir)
    if args.ray_working_dir_uri and not re.fullmatch(
        r"gcs://_ray_pkg_[0-9a-f]+\.zip", args.ray_working_dir_uri
    ):
        raise SystemExit("ray-working-dir-uri must be a pinned Ray gcs package URI")
    if args.submission_id_prefix and not re.fullmatch(
        r"[A-Za-z0-9]+", args.submission_id_prefix
    ):
        raise SystemExit("submission-id-prefix must be alphanumeric")
    origin_path = Path(args.origin_manifest).resolve()
    origin = json.loads(origin_path.read_text())
    if origin.get("campaign") != SOURCE_CAMPAIGN or len(origin.get("jobs", [])) != 24:
        raise SystemExit("refusing unexpected origin launch manifest")
    if sha256(working_dir / "datasets/corr2cause/test.csv") != FULL_DATASET_SHA256:
        raise SystemExit("frozen full dataset SHA mismatch")
    shard_path = (
        working_dir
        / "datasets/corr2cause_shards/attested_fullid_weighted4/shard_03.csv"
    )
    if sha256(shard_path) != SHARD_SHA256:
        raise SystemExit("frozen shard-03 SHA mismatch")

    origin_a100 = {
        (job["method"], int(job["seed"])): job
        for job in origin["jobs"]
        if job["accelerator"] == "A100" and int(job["shard"]) == 3
    }
    expected = {(method, seed) for seed in SEEDS for method in METHODS}
    if set(origin_a100) != expected:
        raise SystemExit("origin manifest does not contain the expected six A100 jobs")
    superseded_manifest = None
    superseded_jobs: dict[tuple[str, int], dict] = {}
    superseded_path = None
    if args.superseded_manifest:
        superseded_path = Path(args.superseded_manifest).resolve()
        superseded_manifest = json.loads(superseded_path.read_text())
        superseded_jobs = {
            (job["method"], int(job["seed"])): job
            for job in superseded_manifest.get("jobs", [])
            if int(job["shard"]) == 3
        }
        if set(superseded_jobs) != expected or any(
            not job.get("submission_id") for job in superseded_jobs.values()
        ):
            raise SystemExit("superseded manifest does not contain six submitted jobs")

    manifest_path = (
        ROOT
        / "experiments/rebuttal_20260726/full_seed_matched"
        / f"{args.campaign}.launch.json"
    )
    payload = {
        "schema_version": 1,
        "campaign": args.campaign,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "cluster": f"{args.target_cluster} Ray ({args.target_namespace})",
        "ray_address": args.address,
        "working_dir": str(working_dir),
        "ray_working_dir": ray_working_dir,
        "source_campaign": SOURCE_CAMPAIGN,
        "source_manifest": str(origin_path),
        "source_manifest_sha256": sha256(origin_path),
        "migration_reason": args.migration_reason,
        "model": {
            "id": "Qwen/Qwen3.5-27B",
            "revision": MODEL_REVISION,
        },
        "dataset": {
            "full_sha256": FULL_DATASET_SHA256,
            "shard": 3,
            "shard_sha256": SHARD_SHA256,
        },
        "runtime": origin["runtime"],
        "target_runtime_overrides": {
            "gpu_memory_utilization": args.gpu_util,
            "enforce_eager": args.enforce_eager,
            "scope": f"all {args.target_accelerator} methods and seeds",
            "reason": (
                "Hardware-specific execution override applied symmetrically "
                "to every method and seed"
            ),
        },
        "toolchain": {
            "cc": CC,
            "cxx": CXX,
            "reason": (
                "Explicit compiler paths for Triton runtime compilation on "
                f"{args.target_cluster} workers"
            ),
        },
        "s3": {
            "run_prefix": args.campaign,
            "worker_env_file": "/tmp/.structured-thinking-s3.env",
            "strict": True,
            "credentials_in_runtime_env": False,
        },
        "jobs": [],
    }
    if superseded_manifest is not None and superseded_path is not None:
        payload["superseded_campaign"] = superseded_manifest["campaign"]
        payload["superseded_manifest"] = str(superseded_path)
        payload["superseded_manifest_sha256"] = sha256(superseded_path)
        payload["selection_rule"] = (
            "Use this complete H100 campaign if all six jobs finish; otherwise "
            "retain the complete A100 campaign. Never select by answer metrics."
        )
    atomic_json(manifest_path, payload)

    for seed in SEEDS:
        for method in METHODS:
            source_job = origin_a100[(method, seed)]
            name = (
                f"qwen35-attested-{method}-s{seed}-"
                f"shard03-fc05daec-v1-{args.job_name_suffix}"
            )
            env_vars = {
                "QWEN_CAMPAIGN": args.campaign,
                "QWEN_METHOD": method,
                "QWEN_SEED": str(seed),
                "QWEN_EXPERIMENT_NAME": name,
                "QWEN_DATASET_PATH": (
                    "datasets/corr2cause_shards/"
                    "attested_fullid_weighted4/shard_03.csv"
                ),
                "QWEN_EXPECTED_FULL_DATASET_SHA256": FULL_DATASET_SHA256,
                "QWEN_EXPECTED_SHARD_SHA256": SHARD_SHA256,
                "QWEN_MODEL_REVISION": MODEL_REVISION,
                "QWEN_TP": "1",
                "QWEN_BATCH_SIZE": "16",
                "QWEN_GPU_UTIL": str(args.gpu_util),
                "QWEN_MAX_MODEL_LEN": "32768",
                "QWEN_MAX_TOKENS_KG": "16384",
                "QWEN_MAX_TOKENS_ANSWER": "16384",
                "QWEN_GDN_PREFILL_BACKEND": "triton",
                "QWEN_ENFORCE_EAGER": "1" if args.enforce_eager else "0",
                "QWEN_USE_UV_ENV": "1",
                "QWEN_UV_PYTHON": "3.11",
                "QWEN_UV_ENV_DIR": (
                    "/tmp/qwen35-attested-vllm0191-cu128-py311-env"
                ),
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
                "QWEN_MAX_SAMPLES": "0",
                "CC": CC,
                "CXX": CXX,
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
                "source_campaign": SOURCE_CAMPAIGN,
                "source_submission_id": source_job["submission_id"],
                "method": method,
                "seed": str(seed),
                "shard": "03",
                "accelerator": args.target_accelerator,
                "cluster": args.target_cluster,
                "model_revision": MODEL_REVISION,
                "dataset_sha256": FULL_DATASET_SHA256,
                "shard_sha256": SHARD_SHA256,
            }
            command = [
                args.ray_cli,
                "job",
                "submit",
                "--address",
                args.address,
                "--working-dir",
                ray_working_dir,
                "--entrypoint-num-gpus",
                "1",
                "--entrypoint-num-cpus",
                "8",
                "--entrypoint-resources",
                json.dumps({f"accelerator_type:{args.target_accelerator}": 0.001}),
                "--metadata-json",
                json.dumps(metadata, separators=(",", ":")),
                "--runtime-env-json",
                json.dumps(runtime_env, separators=(",", ":")),
                "--no-wait",
                "--",
                "python",
                "scripts/ray_run_qwen35_full_id_one.py",
            ]
            deterministic_submission_id = None
            if args.submission_id_prefix:
                method_code = "B" if method == "baseline_enhanced" else "S"
                deterministic_submission_id = (
                    f"raysubmit_{args.submission_id_prefix}{method_code}{seed}"
                )
                command[command.index("--working-dir"):command.index("--working-dir")] = [
                    "--submission-id",
                    deterministic_submission_id,
                ]
            record = {
                "name": name,
                "method": method,
                "seed": seed,
                "shard": 3,
                "accelerator": args.target_accelerator,
                "source_submission_id": source_job["submission_id"],
                "submitted_utc": None,
                "submission_id": None,
                "submit_status": "DRY_RUN" if args.dry_run else "SUBMITTING",
            }
            if deterministic_submission_id is not None:
                record["requested_submission_id"] = deterministic_submission_id
            superseded_job = superseded_jobs.get((method, seed))
            if superseded_job is not None:
                metadata["superseded_submission_id"] = superseded_job["submission_id"]
                record["superseded_submission_id"] = superseded_job["submission_id"]
            payload["jobs"].append(record)
            atomic_json(manifest_path, payload)
            if args.dry_run:
                print(json.dumps(record, sort_keys=True))
                continue
            result = subprocess.run(
                command,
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
                "SUBMITTED"
                if result.returncode == 0 and match is not None
                else "FAILED"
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
