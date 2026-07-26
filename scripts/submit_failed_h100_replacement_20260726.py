#!/usr/bin/env python3
"""Fail-closed single-job H100 replacements for known pre-inference failures.

This launcher deliberately knows about only the six authoritative BLCR jobs
that failed before inference after JobSupervisor's 900-second resource wait.
It never stops source jobs.  A caller gets at most one replacement per
invocation, and a campaign manifest is written atomically immediately before
and immediately after a submission attempt.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_DIR = ROOT / "experiments/rebuttal_20260726/full_seed_matched"
RAY_CLI = "/Users/wentsun/ray-jobs/venv/bin/ray"
MODEL_ID = "Qwen/Qwen3.5-27B"
MODEL_REVISION = "fc05daec18b0a78c049392ed2e771dde82bdf654"
FULL_DATASET_SHA256 = (
    "c7bc74205a19627a9c185258d04317a42b5ed9088dce9f98cbdb76f6ce9520be"
)
SHARD_SHA256 = {
    0: "7c43a1f48140fc2432ea2179b26a39b0b51caf21b8a52bfcc4fc2a396b419b07",
    3: "7364dfe604edf22564e06fef9729deb8ef6bb87edc2fd7dea72af3a3734c5192",
}

# This whitelist is intentionally independent of mutable collection/status
# files.  Do not broaden it from live Ray state.
FAILED_SOURCE_IDS = {
    ("structured_enhanced", 42, 0): "raysubmit_rDdrn1AKYzU1KZir",
    ("baseline_enhanced", 52, 0): "raysubmit_cnwkPgkMsD3cruyn",
    ("baseline_enhanced", 62, 0): "raysubmit_hcJAtyDfBtSUj7ap",
    ("baseline_enhanced", 52, 3): "raysubmit_Q35H100S03V5CB52",
    ("structured_enhanced", 52, 3): "raysubmit_Q35H100S03V5CS52",
    ("structured_enhanced", 62, 3): "raysubmit_Q35H100S03V5CS62",
}
PRIORITY_LOGICAL_KEY = ("structured_enhanced", 42, 0)
SOURCE_FAILURE_REASON = "JobSupervisor 900-second resource-wait timeout"
SOURCE_FAILURE_PHASE = "pre-inference"
TOOLCHAIN_ROOT = "/tmp/cornetto-conda-gcc-1140"
CC = os.environ.get(
    "QWEN_LAUNCH_CC", f"{TOOLCHAIN_ROOT}/bin/x86_64-conda-linux-gnu-cc"
)
CXX = os.environ.get(
    "QWEN_LAUNCH_CXX", f"{TOOLCHAIN_ROOT}/bin/x86_64-conda-linux-gnu-g++"
)
CAMPAIGN_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{2,127}$")
SUBMISSION_ID_RE = re.compile(r"^raysubmit_[A-Za-z0-9]+$")
KUBERNETES_NAME_RE = re.compile(r"^[a-z0-9]([-a-z0-9]*[a-z0-9])?$")
REMOTE_ZIP_RE = re.compile(r"^/[A-Za-z0-9][A-Za-z0-9._/-]*\.zip$")
REMOTE_RAY_ADDRESS = "http://127.0.0.1:8265"
REMOTE_ZIP_TRANSPORT = "kubectl_exec_remote_zip"
LOCAL_RAY_TRANSPORT = "local_ray_cli"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    temporary.replace(path)


def parse_logical_key(raw: str) -> tuple[str, int, int]:
    try:
        method, raw_seed, raw_shard = raw.split(":")
        key = (method, int(raw_seed), int(raw_shard))
    except ValueError as error:
        raise SystemExit(
            "--logical-key must be exactly METHOD:SEED:SHARD"
        ) from error
    if key not in FAILED_SOURCE_IDS:
        raise SystemExit("logical key is not an authorized failed H100 source")
    return key


def verify_local_hashes(working_dir: Path, shard: int) -> None:
    full_dataset = working_dir / "datasets/corr2cause/test.csv"
    shard_dataset = (
        working_dir
        / "datasets/corr2cause_shards/attested_fullid_weighted4"
        / f"shard_{shard:02d}.csv"
    )
    try:
        full_hash = sha256(full_dataset)
        shard_hash = sha256(shard_dataset)
    except OSError as error:
        raise SystemExit(f"unable to attest local frozen dataset: {error}") from error
    if full_hash != FULL_DATASET_SHA256:
        raise SystemExit("frozen full dataset SHA mismatch")
    if shard_hash != SHARD_SHA256[shard]:
        raise SystemExit(f"frozen shard-{shard:02d} SHA mismatch")


def frozen_runtime_env(
    campaign: str, method: str, seed: int, shard: int, name: str
) -> dict[str, Any]:
    """The frozen migration runtime, including vLLM locks and S3 strictness."""
    return {
        "env_vars": {
            "QWEN_CAMPAIGN": campaign,
            "QWEN_METHOD": method,
            "QWEN_SEED": str(seed),
            "QWEN_EXPERIMENT_NAME": name,
            "QWEN_DATASET_PATH": (
                "datasets/corr2cause_shards/attested_fullid_weighted4/"
                f"shard_{shard:02d}.csv"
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
            ".git/**", ".venv/**", "hf_models/**", "experiments/**",
            "**/__pycache__/**", "*.pyc", "*.log",
        ],
    }


def s3_wait_entrypoint(wait_seconds: int) -> list[str]:
    if wait_seconds <= 0:
        return ["python", "scripts/ray_run_qwen35_full_id_one.py"]
    attempts = max(1, (wait_seconds + 1) // 2)
    command = (
        "attempt=0; while [ ! -s /tmp/.structured-thinking-s3.env ]; do "
        f"if [ \"$attempt\" -ge {attempts} ]; then "
        "echo 'S3 environment file did not appear before timeout' >&2; exit 76; fi; "
        "attempt=$((attempt + 1)); sleep 2; done; "
        "exec python scripts/ray_run_qwen35_full_id_one.py"
    )
    return ["sh", "-lc", command]


def ray_submit_argv(
    ray_cli: str, address: str, working_dir: str, args: argparse.Namespace,
    payload: dict[str, Any], *, allow_shell_wait: bool,
) -> list[str]:
    job = payload["jobs"][0]
    non_string_metadata = {
        key: type(value).__name__
        for key, value in job["metadata"].items()
        if not isinstance(value, str)
    }
    if non_string_metadata:
        raise SystemExit(
            "Ray metadata values must all be strings: "
            + json.dumps(non_string_metadata, sort_keys=True)
        )
    command = [
        ray_cli, "job", "submit", "--address", address,
        "--working-dir", working_dir,
        "--entrypoint-num-gpus", "1", "--entrypoint-num-cpus", "8",
        "--entrypoint-resources", json.dumps({"accelerator_type:H100": 0.001}),
        "--metadata-json", json.dumps(job["metadata"], separators=(",", ":")),
        "--runtime-env-json", json.dumps(job["runtime_env"], separators=(",", ":")),
    ]
    if args.submission_id:
        command.extend(["--submission-id", args.submission_id])
    if not allow_shell_wait and args.s3_env_wait_seconds:
        raise SystemExit(
            "remote zip submission does not permit sh -lc; "
            "set --s3-env-wait-seconds 0 after provisioning the S3 environment"
        )
    command.extend(["--no-wait", "--", *s3_wait_entrypoint(args.s3_env_wait_seconds)])
    return command


def build_command(args: argparse.Namespace, payload: dict[str, Any]) -> list[str]:
    """Build a subprocess argv list; the remote transport never invokes a shell."""
    if not args.remote_zip_submit:
        return ray_submit_argv(
            args.ray_cli, args.address, payload["working_dir"], args, payload,
            allow_shell_wait=True,
        )
    ray_command = ray_submit_argv(
        "ray", REMOTE_RAY_ADDRESS, args.remote_zip, args, payload,
        allow_shell_wait=False,
    )
    return [
        args.kubectl, "--kubeconfig", args.remote_kubeconfig,
        "--namespace", args.remote_namespace, "exec", args.remote_head_pod,
        "--", *ray_command,
    ]


def local_package_attestation(args: argparse.Namespace) -> dict[str, str] | None:
    if not args.remote_zip_submit:
        return None
    local_zip = Path(args.local_zip)
    if not local_zip.is_absolute() or local_zip.suffix != ".zip":
        raise SystemExit("--local-zip must be an absolute existing .zip file")
    try:
        if not local_zip.is_file() or not zipfile.is_zipfile(local_zip):
            raise SystemExit("--local-zip must be an existing valid .zip file")
        digest = sha256(local_zip)
    except OSError as error:
        raise SystemExit(f"unable to attest --local-zip: {error}") from error
    return {"path": str(local_zip), "sha256": digest}


def request_identity(
    args: argparse.Namespace, key: tuple[str, int, int], working_dir: Path,
    package: dict[str, str] | None = None,
) -> dict[str, Any]:
    method, seed, shard = key
    identity = {
        "logical_key": f"{method}:{seed}:{shard}",
        "source_submission_id": FAILED_SOURCE_IDS[key],
        "campaign": args.campaign,
        "target": {
            "address": args.address,
            "cluster": args.target_cluster,
            "namespace": args.target_namespace,
            "working_dir": str(working_dir),
        },
        "requested_submission_id": args.submission_id,
        "model_revision": MODEL_REVISION,
        "full_dataset_sha256": FULL_DATASET_SHA256,
        "shard_sha256": SHARD_SHA256[shard],
    }
    # Preserve the legacy request identity exactly, so old manifests retain
    # their documented idempotent dry-run behavior.  Remote requests include
    # their immutable transport identity to avoid cross-transport reuse.
    if package is not None:
        identity["transport"] = {
            "kind": REMOTE_ZIP_TRANSPORT,
            "local_package_sha256": package["sha256"],
            "remote_zip": args.remote_zip,
            "remote_namespace": args.remote_namespace,
            "remote_head_pod": args.remote_head_pod,
        }
    return identity


def build_payload(
    args: argparse.Namespace, key: tuple[str, int, int], working_dir: Path,
    package: dict[str, str] | None = None,
) -> dict[str, Any]:
    method, seed, shard = key
    source_submission_id = FAILED_SOURCE_IDS[key]
    name = f"qwen35-attested-{method}-s{seed}-shard{shard:02d}-fc05daec-v1-h100-replacement"
    runtime_env = frozen_runtime_env(args.campaign, method, seed, shard, name)
    metadata = {
        "project": "structured-thinking",
        "campaign": args.campaign,
        "logical_key": f"{method}:{seed}:{shard}",
        "source_cluster": "BLCR",
        "source_submission_id": source_submission_id,
        "source_status": "FAILED",
        "source_failure_reason": SOURCE_FAILURE_REASON,
        "source_failure_phase": SOURCE_FAILURE_PHASE,
        # Ray 2.39 rejects non-string metadata values before creating a job.
        # Preserve the audited absence explicitly without weakening that wire
        # contract.
        "source_driver": "none",
        "source_log_count": "0",
        "method": method,
        "seed": str(seed),
        "shard": f"{shard:02d}",
        "accelerator": "H100",
        "cluster": args.target_cluster,
        "namespace": args.target_namespace,
        "model_revision": MODEL_REVISION,
        "dataset_sha256": FULL_DATASET_SHA256,
        "shard_sha256": SHARD_SHA256[shard],
        "transport": REMOTE_ZIP_TRANSPORT if args.remote_zip_submit else LOCAL_RAY_TRANSPORT,
    }
    if package is not None:
        # The remote archive is copied before this launcher is invoked.  Its
        # expected digest is the digest of the local archive that was copied;
        # this launcher intentionally does not use a shell to inspect it.
        metadata.update({
            "local_package_sha256": package["sha256"],
            "remote_package_sha256": package["sha256"],
        })
    job = {
        "name": name,
        "method": method,
        "seed": seed,
        "shard": shard,
        "accelerator": "H100",
        "source_submission_id": source_submission_id,
        "source_failure": {
            "status": "FAILED", "reason": SOURCE_FAILURE_REASON,
            "phase": SOURCE_FAILURE_PHASE, "driver": None, "log_count": 0,
        },
        "priority": key == PRIORITY_LOGICAL_KEY,
        "requested_submission_id": args.submission_id,
        "submission_id": None,
        "submitted_utc": None,
        "submit_status": "DRY_RUN" if args.dry_run else "SUBMITTING",
        "metadata": metadata,
        "runtime_env": runtime_env,
    }
    return {
        "schema_version": 1,
        "campaign": args.campaign,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "working_dir": str(working_dir),
        "ray_address": args.address,
        "cluster": f"{args.target_cluster} Ray ({args.target_namespace})",
        "target": {"cluster": args.target_cluster, "namespace": args.target_namespace},
        "request": request_identity(args, key, working_dir, package),
        "replacement": {
            "source_cluster": "BLCR", "source_job_disposition": "untouched",
            "stop_operation_available": False,
            "priority_key": "structured_enhanced:42:0",
            "priority_selected": key == PRIORITY_LOGICAL_KEY,
        },
        "model": {"id": MODEL_ID, "revision": MODEL_REVISION},
        "dataset": {
            "path": "datasets/corr2cause/test.csv",
            "full_sha256": FULL_DATASET_SHA256,
            "shard": shard,
            "shard_sha256": SHARD_SHA256[shard],
        },
        "toolchain": {"cc": CC, "cxx": CXX},
        "transport": {
            "kind": REMOTE_ZIP_TRANSPORT if args.remote_zip_submit else LOCAL_RAY_TRANSPORT,
            "local_package": package,
            "remote_package": (
                {
                    "path": args.remote_zip,
                    "sha256": package["sha256"],
                    "sha256_source": "expected_from_local_package",
                }
                if package is not None else None
            ),
            "kubectl": (
                {
                    "path": args.kubectl,
                    "kubeconfig": args.remote_kubeconfig,
                    "namespace": args.remote_namespace,
                    "head_pod": args.remote_head_pod,
                }
                if args.remote_zip_submit else None
            ),
        },
        "s3": {
            "worker_env_file": "/tmp/.structured-thinking-s3.env",
            "strict": True, "run_prefix": args.campaign,
            "wait_seconds": args.s3_env_wait_seconds,
            "credentials_in_runtime_env": False,
        },
        "jobs": [job],
    }


def existing_campaign_manifests(campaign: str) -> list[Path]:
    matches: list[Path] = []
    if not MANIFEST_DIR.exists():
        return matches
    for path in MANIFEST_DIR.glob("*.launch.json"):
        try:
            if json.loads(path.read_text()).get("campaign") == campaign:
                matches.append(path)
        except (OSError, json.JSONDecodeError):
            # An unreadable manifest makes uniqueness unknowable, so fail closed.
            raise SystemExit(f"unable to verify campaign uniqueness: {path}")
    return matches


def canonical_manifest_path(campaign: str) -> Path:
    return MANIFEST_DIR / f"{campaign}.failed-h100-replacement.launch.json"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--logical-key", action="append", required=True,
        metavar="METHOD:SEED:SHARD",
    )
    parser.add_argument("--campaign", required=True)
    parser.add_argument("--address", required=True)
    parser.add_argument("--target-cluster", required=True)
    parser.add_argument("--target-namespace", required=True)
    parser.add_argument("--working-dir", required=True)
    parser.add_argument("--ray-cli", default=RAY_CLI)
    parser.add_argument("--remote-zip-submit", action="store_true")
    parser.add_argument("--kubectl", default="kubectl")
    parser.add_argument("--remote-kubeconfig")
    parser.add_argument("--remote-namespace")
    parser.add_argument("--remote-head-pod")
    parser.add_argument("--remote-zip")
    parser.add_argument("--local-zip")
    parser.add_argument("--submission-id")
    parser.add_argument("--s3-env-wait-seconds", type=int)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if len(args.logical_key) != 1:
        parser.error("supply exactly one --logical-key")
    args.logical_key = args.logical_key[0]
    if not CAMPAIGN_RE.fullmatch(args.campaign):
        parser.error("--campaign must be a safe unique campaign identifier")
    if args.submission_id and not SUBMISSION_ID_RE.fullmatch(args.submission_id):
        parser.error("--submission-id must be a Ray raysubmit_ identifier")
    # The original transport keeps its 900-second wait.  Remote zip mode is
    # intentionally shell-free, so callers must pre-provision its S3 file.
    if args.s3_env_wait_seconds is None:
        args.s3_env_wait_seconds = 0 if args.remote_zip_submit else 900
    if args.s3_env_wait_seconds < 0:
        parser.error("--s3-env-wait-seconds must be non-negative")
    if args.remote_zip_submit:
        required = {
            "--remote-kubeconfig": args.remote_kubeconfig,
            "--remote-namespace": args.remote_namespace,
            "--remote-head-pod": args.remote_head_pod,
            "--remote-zip": args.remote_zip,
            "--local-zip": args.local_zip,
        }
        missing = [flag for flag, value in required.items() if not value]
        if missing:
            parser.error("--remote-zip-submit requires " + ", ".join(missing))
        kubeconfig = Path(args.remote_kubeconfig)
        if not kubeconfig.is_absolute() or not kubeconfig.is_file():
            parser.error("--remote-kubeconfig must be an existing absolute file")
        if not KUBERNETES_NAME_RE.fullmatch(args.remote_namespace):
            parser.error("--remote-namespace must be a Kubernetes namespace")
        if not KUBERNETES_NAME_RE.fullmatch(args.remote_head_pod):
            parser.error("--remote-head-pod must be a Kubernetes pod name")
        if args.remote_namespace != args.target_namespace:
            parser.error("--remote-namespace must match --target-namespace")
        if args.address != REMOTE_RAY_ADDRESS:
            parser.error(
                f"--remote-zip-submit requires --address {REMOTE_RAY_ADDRESS}"
            )
        remote_zip = Path(args.remote_zip)
        if (
            not remote_zip.is_absolute()
            or not REMOTE_ZIP_RE.fullmatch(args.remote_zip)
            or ".." in remote_zip.parts
        ):
            parser.error("--remote-zip must be a safe absolute .zip path")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    key = parse_logical_key(args.logical_key)
    working_dir = Path(args.working_dir).resolve()
    if not working_dir.is_dir():
        raise SystemExit("--working-dir must name an existing local frozen bundle")
    verify_local_hashes(working_dir, key[2])
    package = local_package_attestation(args)
    payload = build_payload(args, key, working_dir, package)
    existing = existing_campaign_manifests(args.campaign)
    if existing:
        if len(existing) != 1:
            raise SystemExit("campaign is not unique: multiple manifests already exist")
        existing_payload = json.loads(existing[0].read_text())
        if args.dry_run and existing_payload.get("request") == payload["request"]:
            print(json.dumps({"manifest": str(existing[0]), "idempotent_dry_run": True}, sort_keys=True))
            return 0
        raise SystemExit("campaign manifest already exists; only exact idempotent --dry-run is allowed")

    manifest_path = canonical_manifest_path(args.campaign)
    command = build_command(args, payload)
    if args.dry_run:
        print(json.dumps({"manifest": str(manifest_path), "command": command, "payload": payload}, sort_keys=True))
        return 0

    # Persist intent before the only mutating operation, then persist the result.
    atomic_json(manifest_path, payload)
    record = payload["jobs"][0]
    try:
        result = subprocess.run(
            command, cwd=ROOT, check=False, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        )
        output = result.stdout
        returncode: int | None = result.returncode
    except OSError as error:
        output = str(error)
        returncode = None
    match = re.search(r"raysubmit_[A-Za-z0-9]+", output)
    actual_id = match.group(0) if match else None
    record["submitted_utc"] = datetime.now(timezone.utc).isoformat()
    # A non-zero return cannot attest that a Ray submission succeeded, even if
    # the command happened to print a raysubmit-looking token.
    record["returncode"] = returncode
    requested_id = args.submission_id
    succeeded = returncode == 0 and actual_id is not None
    if requested_id is not None and actual_id != requested_id:
        succeeded = False
    record["submit_status"] = "SUBMITTED" if succeeded else "FAILED"
    record["submission_id"] = actual_id if succeeded else None
    if not succeeded:
        record["submit_output_tail"] = output[-4000:]
    atomic_json(manifest_path, payload)
    print(json.dumps(record, sort_keys=True), flush=True)
    return 0 if succeeded else (returncode or 1)


if __name__ == "__main__":
    raise SystemExit(main())
