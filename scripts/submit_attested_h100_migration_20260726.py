#!/usr/bin/env python3
"""Move the authoritative shard-01 and shard-02 H100 jobs to an H100 Ray cluster.

The launcher verifies the frozen BLCR campaign before submitting its exact
two-shard, three-seed, two-method matrix.  It deliberately has no job-stop
operation: the source jobs remain untouched.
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
MODEL_ID = "Qwen/Qwen3.5-27B"
MODEL_REVISION = "fc05daec18b0a78c049392ed2e771dde82bdf654"
FULL_DATASET_SHA256 = (
    "c7bc74205a19627a9c185258d04317a42b5ed9088dce9f98cbdb76f6ce9520be"
)
SHARD_SHA256 = {
    1: "f3598bd80ee37e44d8b4bd67eff4879d3a12ccd21d456b0d2170b3d82b5059e3",
    2: "e72abaa64692db31d20038ab05d793f4b86e3e976d2a657310194fc0f6399873",
}
SOURCE_CAMPAIGN = "qwen35-attested-fullid-fc05daec-20260726-v3-blcr-head"
DEFAULT_CAMPAIGN = "qwen35-attested-fullid-fc05daec-20260726-v3-uat-h100"
TOOLCHAIN_ROOT = "/tmp/cornetto-conda-gcc-1140"
CC = os.environ.get(
    "QWEN_LAUNCH_CC", f"{TOOLCHAIN_ROOT}/bin/x86_64-conda-linux-gnu-cc"
)
CXX = os.environ.get(
    "QWEN_LAUNCH_CXX", f"{TOOLCHAIN_ROOT}/bin/x86_64-conda-linux-gnu-g++"
)
METHODS = ("baseline_enhanced", "structured_enhanced")
SEEDS = (42, 52, 62)
SHARDS = (1, 2)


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


def frozen_runtime_env(
    campaign: str, method: str, seed: int, shard: int, name: str
) -> dict:
    return {
        "env_vars": {
            "QWEN_CAMPAIGN": campaign,
            "QWEN_METHOD": method,
            "QWEN_SEED": str(seed),
            "QWEN_EXPERIMENT_NAME": name,
            "QWEN_DATASET_PATH": (
                "datasets/corr2cause_shards/"
                f"attested_fullid_weighted4/shard_{shard:02d}.csv"
            ),
            "QWEN_EXPECTED_FULL_DATASET_SHA256": FULL_DATASET_SHA256,
            "QWEN_EXPECTED_SHARD_SHA256": SHARD_SHA256[shard],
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
            "QWEN_S3_RUN_PREFIX": campaign,
            "QWEN_MAX_SAMPLES": "0",
            "CC": CC,
            "CXX": CXX,
            "PYTHONUNBUFFERED": "1",
        },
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


def verify_origin(origin: dict, origin_path: Path) -> dict[tuple[int, str, int], dict]:
    expected = {(shard, method, seed) for shard in SHARDS for method in METHODS for seed in SEEDS}
    if origin.get("campaign") != SOURCE_CAMPAIGN or len(origin.get("jobs", [])) != 24:
        raise SystemExit("refusing unexpected origin launch manifest")
    if origin.get("model") != {"id": MODEL_ID, "revision": MODEL_REVISION}:
        raise SystemExit("frozen source model revision mismatch")
    dataset = origin.get("dataset", {})
    if dataset.get("sha256") != FULL_DATASET_SHA256:
        raise SystemExit("frozen source full dataset SHA mismatch")
    if {int(shard): dataset.get("shard_sha256", {}).get(f"{shard:02d}") for shard in SHARDS} != SHARD_SHA256:
        raise SystemExit("frozen source shard SHA mismatch")

    selected_raw = [
        job
        for job in origin["jobs"]
        if job.get("accelerator") == "H100" and int(job["shard"]) in SHARDS
    ]
    selected = {
        (int(job["shard"]), job["method"], int(job["seed"])): job
        for job in selected_raw
    }
    if len(selected_raw) != len(expected) or set(selected) != expected:
        raise SystemExit("origin manifest does not contain exactly the expected 12 H100 jobs")
    if any(not job.get("submission_id") for job in selected.values()):
        raise SystemExit("origin H100 jobs must have source submission IDs")
    return selected


def verify_superseded(path: Path) -> tuple[dict, dict[tuple[int, str, int], dict]]:
    manifest = json.loads(path.read_text())
    expected = {
        (shard, method, seed)
        for shard in SHARDS
        for method in METHODS
        for seed in SEEDS
    }
    selected_raw = [
        job
        for job in manifest.get("jobs", [])
        if int(job["shard"]) in SHARDS
    ]
    selected = {
        (int(job["shard"]), job["method"], int(job["seed"])): job
        for job in selected_raw
    }
    if len(selected_raw) != len(expected) or set(selected) != expected:
        raise SystemExit("superseded manifest does not contain the expected 12 jobs")
    if manifest.get("model") != {"id": MODEL_ID, "revision": MODEL_REVISION}:
        raise SystemExit("superseded manifest model revision mismatch")
    dataset = manifest.get("dataset", {})
    if dataset.get("full_sha256") != FULL_DATASET_SHA256:
        raise SystemExit("superseded manifest full dataset SHA mismatch")
    if any(not job.get("submission_id") for job in selected.values()):
        raise SystemExit("superseded jobs must have submission IDs")
    return manifest, selected


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--address", default="http://127.0.0.1:18265")
    parser.add_argument("--ray-cli", default=RAY_CLI)
    parser.add_argument(
        "--working-dir",
        required=True,
        help="Required frozen source bundle uploaded to UAT Ray.",
    )
    parser.add_argument("--campaign", default=DEFAULT_CAMPAIGN)
    parser.add_argument("--target-cluster", default="UAT")
    parser.add_argument("--target-namespace", default="uat-nmlp")
    parser.add_argument("--job-name-suffix", default="uat-h100")
    parser.add_argument(
        "--superseded-manifest",
        help="Optional prior replacement manifest whose exact jobs were stopped.",
    )
    parser.add_argument(
        "--include-job",
        action="append",
        default=[],
        metavar="SHARD:SEED:METHOD",
        help="Submit only this matrix key; repeat as needed. Default: all 12.",
    )
    parser.add_argument(
        "--append-manifest",
        action="store_true",
        help="Append new matrix keys to an existing campaign manifest.",
    )
    parser.add_argument(
        "--s3-env-wait-seconds",
        type=int,
        default=0,
        help=(
            "Before starting the runner, wait up to this many seconds for the "
            "worker-local S3 environment file. This changes no inference setting."
        ),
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
    origin_path = Path(args.origin_manifest).resolve()
    origin = json.loads(origin_path.read_text())
    origin_jobs = verify_origin(origin, origin_path)
    superseded_manifest = None
    superseded_jobs: dict[tuple[int, str, int], dict] = {}
    superseded_path = None
    if args.superseded_manifest:
        superseded_path = Path(args.superseded_manifest).resolve()
        superseded_manifest, superseded_jobs = verify_superseded(superseded_path)
    if sha256(working_dir / "datasets/corr2cause/test.csv") != FULL_DATASET_SHA256:
        raise SystemExit("frozen full dataset SHA mismatch")
    for shard, expected_hash in SHARD_SHA256.items():
        shard_path = (
            working_dir
            / "datasets/corr2cause_shards/attested_fullid_weighted4"
            / f"shard_{shard:02d}.csv"
        )
        if sha256(shard_path) != expected_hash:
            raise SystemExit(f"frozen shard-{shard:02d} SHA mismatch")

    manifest_path = (
        ROOT
        / "experiments/rebuttal_20260726/full_seed_matched"
        / f"{args.campaign}.launch.json"
    )
    included_keys: set[tuple[int, str, int]] | None = None
    if args.include_job:
        included_keys = set()
        for raw_key in args.include_job:
            try:
                raw_shard, raw_seed, method = raw_key.split(":", 2)
                key = (int(raw_shard), method, int(raw_seed))
            except ValueError as error:
                raise SystemExit(f"invalid --include-job value: {raw_key}") from error
            if key not in origin_jobs:
                raise SystemExit(f"unknown --include-job matrix key: {raw_key}")
            included_keys.add(key)
    selected_keys = included_keys if included_keys is not None else set(origin_jobs)
    payload = {
        "schema_version": 1,
        "campaign": args.campaign,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "cluster": f"{args.target_cluster} Ray ({args.target_namespace})",
        "ray_address": args.address,
        "working_dir": str(working_dir),
        "migration": {
            "source_campaign": SOURCE_CAMPAIGN,
            "source_manifest": str(origin_path),
            "source_manifest_sha256": sha256(origin_path),
            "source_cluster": "BLCR",
            "target_cluster": args.target_cluster,
            "target_accelerator": "H100",
            "shards": sorted({key[0] for key in selected_keys}),
            "job_count": len(selected_keys),
            "source_job_disposition": "external_stop_requested_before_target_submit",
            "source_jobs_left_running": False,
        },
        "model": {"id": MODEL_ID, "revision": MODEL_REVISION},
        "dataset": {
            "path": "datasets/corr2cause/test.csv",
            "full_sha256": FULL_DATASET_SHA256,
            "shard_dir": "datasets/corr2cause_shards/attested_fullid_weighted4",
            "shard_sha256": {f"{shard:02d}": value for shard, value in SHARD_SHA256.items()},
        },
        "runtime": origin["runtime"],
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
        payload["migration"]["superseded_campaign"] = superseded_manifest["campaign"]
        payload["migration"]["superseded_manifest"] = str(superseded_path)
        payload["migration"]["superseded_manifest_sha256"] = sha256(superseded_path)
        payload["migration"]["superseded_jobs_stop_requested_before_target_submit"] = True
    if args.append_manifest and manifest_path.exists() and not args.dry_run:
        existing_payload = json.loads(manifest_path.read_text())
        if (
            existing_payload.get("campaign") != args.campaign
            or existing_payload.get("model") != payload["model"]
            or existing_payload.get("dataset") != payload["dataset"]
        ):
            raise SystemExit("refusing to append to incompatible campaign manifest")
        payload = existing_payload
        payload["updated_utc"] = datetime.now(timezone.utc).isoformat()

    existing_keys = {
        (int(job["shard"]), job["method"], int(job["seed"]))
        for job in payload["jobs"]
    }
    newly_selected = 0

    for shard in SHARDS:
        for seed in SEEDS:
            for method in METHODS:
                matrix_key = (shard, method, seed)
                if included_keys is not None and matrix_key not in included_keys:
                    continue
                if matrix_key in existing_keys:
                    continue
                newly_selected += 1
                source_job = origin_jobs[(shard, method, seed)]
                name = (
                    f"qwen35-attested-{method}-s{seed}-"
                    f"shard{shard:02d}-fc05daec-v1-{args.job_name_suffix}"
                )
                runtime_env = frozen_runtime_env(args.campaign, method, seed, shard, name)
                metadata = {
                    "project": "structured-thinking",
                    "campaign": args.campaign,
                    "source_campaign": SOURCE_CAMPAIGN,
                    "source_submission_id": source_job["submission_id"],
                    "method": method,
                    "seed": str(seed),
                    "shard": f"{shard:02d}",
                    "accelerator": "H100",
                    "cluster": args.target_cluster,
                    "model_revision": MODEL_REVISION,
                    "dataset_sha256": FULL_DATASET_SHA256,
                    "shard_sha256": SHARD_SHA256[shard],
                }
                superseded_job = superseded_jobs.get(matrix_key)
                if superseded_job is not None:
                    metadata["superseded_submission_id"] = superseded_job["submission_id"]
                entrypoint = [
                    "python",
                    "scripts/ray_run_qwen35_full_id_one.py",
                ]
                if args.s3_env_wait_seconds > 0:
                    attempts = max(1, (args.s3_env_wait_seconds + 1) // 2)
                    wait_command = (
                        "attempt=0; "
                        "while [ ! -s /tmp/.structured-thinking-s3.env ]; do "
                        f"if [ \"$attempt\" -ge {attempts} ]; then "
                        "echo 'S3 environment file did not appear before timeout' >&2; "
                        "exit 76; fi; "
                        "attempt=$((attempt + 1)); sleep 2; "
                        "done; "
                        "exec python scripts/ray_run_qwen35_full_id_one.py"
                    )
                    entrypoint = ["sh", "-lc", wait_command]
                command = [
                    args.ray_cli,
                    "job",
                    "submit",
                    "--address",
                    args.address,
                    "--working-dir",
                    str(working_dir),
                    "--entrypoint-num-gpus",
                    "1",
                    "--entrypoint-num-cpus",
                    "8",
                    "--entrypoint-resources",
                    json.dumps({"accelerator_type:H100": 0.001}),
                    "--metadata-json",
                    json.dumps(metadata, separators=(",", ":")),
                    "--runtime-env-json",
                    json.dumps(runtime_env, separators=(",", ":")),
                    "--no-wait",
                    "--",
                    *entrypoint,
                ]
                record = {
                    "name": name,
                    "method": method,
                    "seed": seed,
                    "shard": shard,
                    "accelerator": "H100",
                    "source_submission_id": source_job["submission_id"],
                    "migration_provenance": {
                        "source_campaign": SOURCE_CAMPAIGN,
                        "source_job_name": source_job["name"],
                    },
                    "submitted_utc": None,
                    "submission_id": None,
                    "submit_status": "DRY_RUN" if args.dry_run else "SUBMITTING",
                }
                if superseded_job is not None:
                    record["superseded_submission_id"] = superseded_job["submission_id"]
                payload["jobs"].append(record)
                payload["migration"]["job_count"] = len(payload["jobs"])
                payload["migration"]["shards"] = sorted(
                    {int(item["shard"]) for item in payload["jobs"]}
                )
                if args.dry_run:
                    print(json.dumps(record, sort_keys=True))
                    continue
                atomic_json(manifest_path, payload)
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

    if not args.dry_run:
        atomic_json(manifest_path, payload)
    print(
        json.dumps(
            {
                "manifest": str(manifest_path),
                "jobs": len(payload["jobs"]),
                "newly_selected": newly_selected,
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
