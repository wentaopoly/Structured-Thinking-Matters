#!/usr/bin/env python3
"""Fail-closed UAT Ray submission supervisor for exactly one A100 graph shard.

This script has no stop/cancel operation.  It only supports the audited
remote-zip transport and writes a local intent/result manifest around the one
submission attempt.  ``--dry-run`` is read-only and is idempotent only when
its complete request identity matches the one already recorded for campaign.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import stat
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from pathlib import PurePosixPath
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_DIR = ROOT / "experiments/rebuttal_20260726/graph_only_validity_probe_a100_tp1_no_premise_uat_20260726"
RAY_ADDRESS = "http://127.0.0.1:8265"
MODEL_REVISION = "fc05daec18b0a78c049392ed2e771dde82bdf654"
MODEL_CONFIG_SHA256 = "f8d190c5b89c1521220f935d2567a587d6e291ed69066a45a106560b05a2174c"
MODEL_WEIGHT_INDEX_SHA256 = "b3737e9d00bda0e37f0b873629d98bf9b407bef35735b9193c23d9844bcc96a6"
TOOLCHAIN_ROOT = "/tmp/cornetto-conda-gcc-1140"
CC = f"{TOOLCHAIN_ROOT}/bin/x86_64-conda-linux-gnu-cc"
CXX = f"{TOOLCHAIN_ROOT}/bin/x86_64-conda-linux-gnu-g++"
FROZEN_SOURCE_SHA256 = "abfbb5e1ffee9dbd28241db71aa5b90ff9740b5356e38a8d44cb96d4f16249e9"
REFERENCE_PROBE_SHA256 = "4f4b6e2bfbda1d6a1e5c9a6dc37e1e87d7a22e2c7418e45ede1ba05ef3458eb2"
WORKER = "scripts/ray_graph_only_validity_no_premise_a100_worker_20260726.py"
RUNNER = "scripts/run_graph_only_validity_no_premise_a100_20260726.py"
FROZEN_SOURCE = "experiments/rebuttal_20260724/graph_only_validity_probe/pilot_192_frozen/frozen_manifest.json"
REFERENCE_PROBE = "analysis/validity_preserving_probe_20260723.py"
RECEIPT_HOOK = "scripts/s3_receipt_hook_graph_only_no_premise_a100_20260726.py"
S3_ARTIFACTS = "src/s3_artifacts.py"
REQUIRED_BUNDLE_PATHS = (WORKER, RUNNER, FROZEN_SOURCE, REFERENCE_PROBE, RECEIPT_HOOK, S3_ARTIFACTS)
CAMPAIGN_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{2,110}$")
SUBMISSION_RE = re.compile(r"^raysubmit_[A-Za-z0-9]+$")
K8S_RE = re.compile(r"^[a-z0-9]([-a-z0-9]*[a-z0-9])?$")
REMOTE_ZIP_RE = re.compile(r"^/[A-Za-z0-9][A-Za-z0-9._/-]*\.zip$")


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
    os.replace(temporary, path)


def shard_tag(num_shards: int, shard_index: int) -> str:
    if num_shards not in (1, 2) or not 0 <= shard_index < num_shards:
        raise SystemExit("only exactly one shard from --num-shards {1,2} may be submitted")
    return f"shard{shard_index}of{num_shards}"


def verify_bundle(working_dir: Path) -> dict[str, str]:
    hashes: dict[str, str] = {}
    for relative in REQUIRED_BUNDLE_PATHS:
        path = working_dir / relative
        if not path.is_file():
            raise SystemExit(f"frozen bundle lacks required file: {relative}")
        if relative == RECEIPT_HOOK and not stat.S_ISREG(path.stat().st_mode):
            raise SystemExit("audited receipt hook must be a regular file")
        hashes[relative] = sha256(path)
    if hashes[FROZEN_SOURCE] != FROZEN_SOURCE_SHA256:
        raise SystemExit("frozen graph-only manifest SHA-256 mismatch")
    if hashes[REFERENCE_PROBE] != REFERENCE_PROBE_SHA256:
        raise SystemExit("frozen reference probe SHA-256 mismatch")
    return hashes


def package_attestation(
    args: argparse.Namespace, working_dir: Path, source_hashes: dict[str, str]
) -> dict[str, Any]:
    """Bind the remote zip's unpack root and audited member bytes to this tree.

    Ray uses the zip's root as its ``working_dir``.  The remote argv therefore
    uses relative ``scripts/...`` paths only after proving every audited file
    is an exact, root-level archive member, rather than a nested repository
    directory which Ray would not execute from.
    """
    archive = Path(args.local_zip)
    if not archive.is_absolute() or archive.suffix != ".zip" or not archive.is_file() or not zipfile.is_zipfile(archive):
        raise SystemExit("--local-zip must be an existing absolute valid .zip file")
    try:
        with zipfile.ZipFile(archive) as handle:
            members: dict[str, zipfile.ZipInfo] = {}
            for info in handle.infolist():
                name = info.filename.rstrip("/")
                if not name:
                    continue
                parts = PurePosixPath(name).parts
                if name.startswith("/") or any(part in ("", ".", "..") for part in parts):
                    raise SystemExit("local zip has an unsafe member path")
                if name in members:
                    raise SystemExit(f"local zip has duplicate member: {name}")
                members[name] = info
            member_hashes: dict[str, str] = {}
            for relative in REQUIRED_BUNDLE_PATHS:
                info = members.get(relative)
                if info is None or info.is_dir():
                    raise SystemExit(f"local zip must unpack {relative} at its working-dir root")
                actual = hashlib.sha256(handle.read(info)).hexdigest()
                if actual != source_hashes[relative]:
                    raise SystemExit(f"local zip member SHA mismatch: {relative}")
                member_hashes[relative] = actual
    except (OSError, zipfile.BadZipFile) as exc:
        raise SystemExit(f"unable to inspect local zip: {exc}") from exc
    return {"path": str(archive), "sha256": sha256(archive), "unpack_root": "zip_root",
            "verified_members": member_hashes}


def request_identity(args: argparse.Namespace, package: dict[str, str], source_hashes: dict[str, str]) -> dict[str, Any]:
    tag = shard_tag(args.num_shards, args.shard_index)
    return {
        "campaign": args.campaign, "submission_id": args.submission_id, "s3_uri": args.s3_uri,
        "shard": {"num_shards": args.num_shards, "shard_index": args.shard_index, "tag": tag},
        "transport": {"kind": "kubectl_exec_remote_zip", "ray_address": args.address,
                      "namespace": args.remote_namespace, "head_pod": args.remote_head_pod,
                      "remote_zip": args.remote_zip, "local_package_sha256": package["sha256"],
                      "remote_package_sha256": package["sha256"]},
        "source_hashes": source_hashes,
    }


def build_payload(args: argparse.Namespace, working_dir: Path, source_hashes: dict[str, str], package: dict[str, str]) -> dict[str, Any]:
    tag = shard_tag(args.num_shards, args.shard_index)
    metadata = {
        "project": "structured-thinking", "campaign": args.campaign, "logical_shard": tag,
        "accelerator": "A100", "tensor_parallel_size": "1", "gpu_memory_utilization": "0.80",
        "enforce_eager": "true", "model_revision": MODEL_REVISION,
        "model_config_sha256": MODEL_CONFIG_SHA256, "model_weight_index_sha256": MODEL_WEIGHT_INDEX_SHA256,
        "frozen_source_sha256": FROZEN_SOURCE_SHA256, "reference_probe_sha256": REFERENCE_PROBE_SHA256,
        "worker_sha256": source_hashes[WORKER], "runner_sha256": source_hashes[RUNNER],
        "receipt_hook_sha256": source_hashes[RECEIPT_HOOK], "s3_artifacts_sha256": source_hashes[S3_ARTIFACTS],
        "cc": CC, "cxx": CXX,
        "local_package_sha256": package["sha256"], "remote_package_sha256": package["sha256"],
        "transport": "kubectl_exec_remote_zip", "remote_zip_unpack_root": "zip_root", "s3_prefix": args.s3_uri,
        "worker_s3_env_file": "/tmp/.structured-thinking-s3.env", "credentials_in_runtime_env": "false",
    }
    if any(not isinstance(value, str) for value in metadata.values()):
        raise RuntimeError("Ray metadata must contain only strings")
    runtime_env = {"env_vars": {
        "QWEN_USE_UV_ENV": "1", "QWEN_UV_PYTHON": "3.11",
        "QWEN_UV_ENV_DIR": "/tmp/qwen35-attested-vllm0191-cu128-py311-env",
        "QWEN_VLLM_SPEC": "vllm==0.19.1", "QWEN_TRANSFORMERS_SPEC": "transformers==5.8.0",
        "QWEN_TORCH_BACKEND": "cu128", "QWEN_DOWNLOAD_DIR": "/tmp/qwen35-attested-hf-cache",
        "QWEN_HF_HOME": "/tmp/qwen35-attested-hf-cache", "QWEN_S3_ENV_FILE": "/tmp/.structured-thinking-s3.env",
        "QWEN_ENFORCE_EAGER": "1", "VLLM_USE_V1": "0", "QWEN_GDN_PREFILL_BACKEND": "triton",
        "CC": CC, "CXX": CXX, "PYTHONUNBUFFERED": "1",
    }, "excludes": [".git/**", ".venv/**", "hf_models/**", "experiments/**", "**/__pycache__/**", "*.pyc", "*.log"]}
    return {
        "schema_version": 1, "campaign": args.campaign, "created_utc": datetime.now(timezone.utc).isoformat(),
        "request": request_identity(args, package, source_hashes), "working_dir": str(working_dir),
        "source_hashes": source_hashes, "model": {"id": "Qwen/Qwen3.5-27B", "revision": MODEL_REVISION,
            "cache": "/tmp/qwen35-attested-hf-cache", "config_sha256": MODEL_CONFIG_SHA256,
            "weight_index_sha256": MODEL_WEIGHT_INDEX_SHA256, "resolution": "worker_local_cache_only"},
        "s3": {"run_prefix": args.s3_uri, "worker_env_file": "/tmp/.structured-thinking-s3.env",
               "worker_env_mode": "0600", "credentials_in_runtime_env": False},
        "transport": {"kind": "kubectl_exec_remote_zip", "local_package": package,
            "remote_package": {"path": args.remote_zip, "sha256": package["sha256"], "sha256_source": "expected_from_local_package", "unpack_root": "zip_root", "verified_members": package["verified_members"]},
            "kubectl": {"path": args.kubectl, "kubeconfig": args.remote_kubeconfig, "namespace": args.remote_namespace, "head_pod": args.remote_head_pod}},
        "job": {"requested_submission_id": args.submission_id, "submission_id": None,
            "submit_status": "DRY_RUN" if args.dry_run else "SUBMITTING", "shard": {"num_shards": args.num_shards, "shard_index": args.shard_index},
            "resources": {"accelerator_type:A100": 0.001, "num_gpus": 1, "num_cpus": 8},
            "runtime_env": runtime_env, "metadata": metadata, "stop_operation_available": False},
    }


def build_command(args: argparse.Namespace, payload: dict[str, Any]) -> list[str]:
    job = payload["job"]
    assert isinstance(job, dict)
    runtime_env, metadata = job["runtime_env"], job["metadata"]
    source_hashes = payload["source_hashes"]
    assert isinstance(source_hashes, dict)
    entrypoint = ["python", WORKER, "--out", f"experiments/rebuttal_20260726/graph_only_validity_probe_a100_tp1_no_premise_uat_20260726/{args.campaign}",
                  "--s3-uri", args.s3_uri, "--receipt-hook-sha256", source_hashes[RECEIPT_HOOK],
                  "--model-cache", "/tmp/qwen35-attested-hf-cache", "--model-revision", MODEL_REVISION,
                  "--s3-env-file", "/tmp/.structured-thinking-s3.env", "--num-shards", str(args.num_shards), "--shard-index", str(args.shard_index)]
    ray = ["ray", "job", "submit", "--address", args.address, "--submission-id", args.submission_id,
           "--working-dir", args.remote_zip, "--entrypoint-num-gpus", "1", "--entrypoint-num-cpus", "8",
           "--entrypoint-resources", json.dumps({"accelerator_type:A100": 0.001}),
           "--metadata-json", json.dumps(metadata, separators=(",", ":")),
           "--runtime-env-json", json.dumps(runtime_env, separators=(",", ":")), "--no-wait", "--", *entrypoint]
    # Deliberately direct argv: neither the kubectl transport nor Ray's remote
    # entrypoint accepts sh/-c/-lc.
    return [args.kubectl, "--kubeconfig", args.remote_kubeconfig, "--namespace", args.remote_namespace,
            "exec", args.remote_head_pod, "--", *ray]


def existing_manifests() -> list[tuple[Path, dict[str, Any]]]:
    if not MANIFEST_DIR.exists():
        return []
    found: list[tuple[Path, dict[str, Any]]] = []
    for path in MANIFEST_DIR.glob("*.graph-only-a100.launch.json"):
        try:
            found.append((path, json.loads(path.read_text())))
        except (OSError, json.JSONDecodeError) as exc:
            raise SystemExit(f"unable to verify campaign uniqueness: {path}: {exc}") from exc
    return found


def existing_campaign_manifests(campaign: str) -> list[Path]:
    return [path for path, payload in existing_manifests() if payload.get("campaign") == campaign]


def canonical_manifest_path(campaign: str) -> Path:
    return MANIFEST_DIR / f"{campaign}.graph-only-a100.launch.json"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--campaign", required=True); parser.add_argument("--submission-id", required=True)
    parser.add_argument("--s3-uri", required=True); parser.add_argument("--num-shards", type=int, action="append", required=True)
    parser.add_argument("--shard-index", type=int, action="append", required=True)
    parser.add_argument("--address", default=RAY_ADDRESS); parser.add_argument("--kubectl", default="kubectl")
    parser.add_argument("--remote-kubeconfig", required=True); parser.add_argument("--remote-namespace", required=True)
    parser.add_argument("--remote-head-pod", required=True); parser.add_argument("--remote-zip", required=True); parser.add_argument("--local-zip", required=True)
    parser.add_argument("--working-dir", required=True); parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if len(args.num_shards) != 1 or len(args.shard_index) != 1:
        parser.error("supply exactly one --num-shards and exactly one --shard-index")
    args.num_shards, args.shard_index = args.num_shards[0], args.shard_index[0]
    tag = shard_tag(args.num_shards, args.shard_index)
    if not CAMPAIGN_RE.fullmatch(args.campaign) or not args.campaign.endswith("-" + tag):
        parser.error(f"--campaign must be a safe unique identifier ending in -{tag}")
    if not SUBMISSION_RE.fullmatch(args.submission_id): parser.error("--submission-id must be a raysubmit_ identifier")
    if args.address != RAY_ADDRESS: parser.error(f"remote zip transport requires --address {RAY_ADDRESS}")
    for flag, value in (("--remote-namespace", args.remote_namespace), ("--remote-head-pod", args.remote_head_pod)):
        if not K8S_RE.fullmatch(value): parser.error(f"{flag} must be a Kubernetes name")
    kubeconfig = Path(args.remote_kubeconfig)
    if not kubeconfig.is_absolute() or not kubeconfig.is_file(): parser.error("--remote-kubeconfig must be an existing absolute file")
    remote = Path(args.remote_zip)
    if not remote.is_absolute() or not REMOTE_ZIP_RE.fullmatch(args.remote_zip) or ".." in remote.parts: parser.error("--remote-zip must be a safe absolute .zip path")
    if not args.s3_uri.startswith("s3://") or not args.s3_uri.rstrip("/").endswith("/" + args.campaign): parser.error("--s3-uri must be an S3 prefix ending in the unique campaign")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    working_dir = Path(args.working_dir).resolve()
    if not working_dir.is_dir(): raise SystemExit("--working-dir must be an existing frozen source bundle")
    source_hashes = verify_bundle(working_dir)
    package = package_attestation(args, working_dir, source_hashes)
    payload = build_payload(args, working_dir, source_hashes, package)
    all_existing = existing_manifests()
    # Campaign, S3 destination and Ray submission id are all exclusive.  A
    # second campaign that reuses either of the latter two would make later
    # evidence collection ambiguous even if the Ray call itself succeeds.
    conflicts = []
    for path, prior in all_existing:
        request = prior.get("request", {})
        if prior.get("campaign") != args.campaign and (
            request.get("submission_id") == args.submission_id or request.get("s3_uri") == args.s3_uri
        ):
            conflicts.append(path)
    if conflicts:
        raise SystemExit("submission ID or S3 prefix is already reserved by another campaign manifest")
    existing = [path for path, prior in all_existing if prior.get("campaign") == args.campaign]
    if existing:
        if len(existing) != 1: raise SystemExit("campaign is not unique: multiple manifests already exist")
        old = json.loads(existing[0].read_text())
        if args.dry_run and old.get("request") == payload["request"]:
            print(json.dumps({"manifest": str(existing[0]), "idempotent_dry_run": True}, sort_keys=True)); return 0
        raise SystemExit("campaign manifest already exists; only exact idempotent --dry-run is allowed")
    command, manifest_path = build_command(args, payload), canonical_manifest_path(args.campaign)
    if args.dry_run:
        print(json.dumps({"manifest": str(manifest_path), "command": command, "payload": payload}, sort_keys=True)); return 0
    atomic_json(manifest_path, payload)
    record = payload["job"]
    try:
        result = subprocess.run(command, cwd=ROOT, check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        output, returncode = result.stdout, result.returncode
    except OSError as exc:
        output, returncode = str(exc), None
    actual = re.search(r"raysubmit_[A-Za-z0-9]+", output)
    succeeded = returncode == 0 and actual is not None and actual.group(0) == args.submission_id
    record.update({"submitted_utc": datetime.now(timezone.utc).isoformat(), "returncode": returncode,
                   "submit_status": "SUBMITTED" if succeeded else "FAILED", "submission_id": args.submission_id if succeeded else None})
    if not succeeded: record["submit_output_tail"] = output[-4000:]
    atomic_json(manifest_path, payload)
    print(json.dumps(record, sort_keys=True))
    return 0 if succeeded else (returncode or 1)


if __name__ == "__main__":
    raise SystemExit(main())
