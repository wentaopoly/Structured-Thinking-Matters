#!/usr/bin/env python3
"""Fail-closed BLCR A100 shard1-of-2 submission supervisor.

This is deliberately separate from the UAT supervisor.  Its dry run is fully
local: it only inspects an already-built zip and prints the direct argv that a
human may later execute after the remote preflight checklist has passed.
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
from pathlib import Path, PurePosixPath
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_DIR = ROOT / "experiments/rebuttal_20260726/graph_only_validity_probe_a100_tp1_no_premise_blcr_20260726"
RAY_ADDRESS = "http://127.0.0.1:8265"
MODEL_REVISION = "fc05daec18b0a78c049392ed2e771dde82bdf654"
MODEL_CONFIG_SHA256 = "f8d190c5b89c1521220f935d2567a587d6e291ed69066a45a106560b05a2174c"
MODEL_WEIGHT_INDEX_SHA256 = "b3737e9d00bda0e37f0b873629d98bf9b407bef35735b9193c23d9844bcc96a6"
CC, CXX = "/usr/bin/gcc", "/usr/bin/g++"
BOOTSTRAP = "scripts/ray_graph_only_validity_no_premise_blcr_a100_bootstrap_20260726.py"
RUNNER = "scripts/run_graph_only_validity_no_premise_a100_20260726.py"
UV_BOOTSTRAP = "scripts/ray_run_qwen35_full_id_one.py"
FROZEN_SOURCE = "experiments/rebuttal_20260724/graph_only_validity_probe/pilot_192_frozen/frozen_manifest.json"
REFERENCE_PROBE = "analysis/validity_preserving_probe_20260723.py"
RECEIPT_HOOK = "scripts/s3_receipt_hook_graph_only_no_premise_a100_20260726.py"
S3_ARTIFACTS = "src/s3_artifacts.py"
REFERENCE_SOLVER = "analysis/reference_cpdag_solver.py"
PROJECT_FILES = (
    "pyproject.toml",
    "run.py",
    "src/__init__.py",
    "src/config.py",
    "src/pipeline.py",
    "src/prompts.py",
    "src/schema.py",
    "src/evaluate.py",
    "src/cladder.py",
)
REQUIRED_BUNDLE_PATHS = (
    BOOTSTRAP,
    RUNNER,
    UV_BOOTSTRAP,
    FROZEN_SOURCE,
    REFERENCE_PROBE,
    REFERENCE_SOLVER,
    RECEIPT_HOOK,
    S3_ARTIFACTS,
    *PROJECT_FILES,
)
FROZEN_SOURCE_SHA256 = "abfbb5e1ffee9dbd28241db71aa5b90ff9740b5356e38a8d44cb96d4f16249e9"
REFERENCE_PROBE_SHA256 = "4f4b6e2bfbda1d6a1e5c9a6dc37e1e87d7a22e2c7418e45ede1ba05ef3458eb2"
CAMPAIGN_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{2,110}-blcr-a100-shard1of2$")
SUBMISSION_RE = re.compile(r"^raysubmit_[A-Za-z0-9]+$")
K8S_RE = re.compile(r"^[a-z0-9]([-a-z0-9]*[a-z0-9])?$")
REMOTE_ZIP_RE = re.compile(r"^/[A-Za-z0-9][A-Za-z0-9._/-]*\.zip$")
BLCR_NAMESPACE = "demo-nmlp-3cs"
BLCR_HEAD_POD = "blcr-ray-cluster-head-2vxf8"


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


def verify_bundle(working_dir: Path) -> dict[str, str]:
    hashes: dict[str, str] = {}
    for relative in REQUIRED_BUNDLE_PATHS:
        path = working_dir / relative
        if not path.is_file():
            raise SystemExit(f"frozen BLCR bundle lacks required file: {relative}")
        hashes[relative] = sha256(path)
    if hashes[FROZEN_SOURCE] != FROZEN_SOURCE_SHA256:
        raise SystemExit("frozen graph-only manifest SHA-256 mismatch")
    if hashes[REFERENCE_PROBE] != REFERENCE_PROBE_SHA256:
        raise SystemExit("frozen reference probe SHA-256 mismatch")
    return hashes


def package_attestation(args: argparse.Namespace, source_hashes: dict[str, str]) -> dict[str, Any]:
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
                if name.startswith("/") or any(part in ("", ".", "..") for part in parts) or name in members:
                    raise SystemExit("local zip has an unsafe or duplicate member path")
                members[name] = info
            verified: dict[str, str] = {}
            for relative in REQUIRED_BUNDLE_PATHS:
                info = members.get(relative)
                if info is None or info.is_dir():
                    raise SystemExit(f"local zip must unpack {relative} at its working-dir root")
                actual = hashlib.sha256(handle.read(info)).hexdigest()
                if actual != source_hashes[relative]:
                    raise SystemExit(f"local zip member SHA mismatch: {relative}")
                verified[relative] = actual
    except (OSError, zipfile.BadZipFile) as exc:
        raise SystemExit(f"unable to inspect local zip: {exc}") from exc
    return {"path": str(archive), "sha256": sha256(archive), "unpack_root": "zip_root", "verified_members": verified}


def request_identity(args: argparse.Namespace, package: dict[str, Any], source_hashes: dict[str, str]) -> dict[str, Any]:
    return {"campaign": args.campaign, "submission_id": args.submission_id, "s3_uri": args.s3_uri,
            "shard": {"num_shards": 2, "shard_index": 1, "tag": "shard1of2"},
            "target": {"cluster": "blcr", "namespace": args.remote_namespace, "head_pod": args.remote_head_pod,
                       "a100_resource": args.a100_resource, "cc": args.cc, "cxx": args.cxx},
            "transport": {"kind": "kubectl_exec_remote_zip", "ray_address": args.address, "remote_zip": args.remote_zip,
                          "local_package_sha256": package["sha256"], "remote_package_sha256": package["sha256"]},
            "source_hashes": source_hashes}


def build_payload(args: argparse.Namespace, source_hashes: dict[str, str], package: dict[str, Any]) -> dict[str, Any]:
    metadata = {"project": "structured-thinking", "campaign": args.campaign, "logical_shard": "shard1of2",
                "target_cluster": "blcr", "accelerator": "A100", "a100_resource": args.a100_resource,
                "tensor_parallel_size": "1", "gpu_memory_utilization": "0.80", "enforce_eager": "true",
                "model_revision": MODEL_REVISION, "model_config_sha256": MODEL_CONFIG_SHA256,
                "model_weight_index_sha256": MODEL_WEIGHT_INDEX_SHA256, "runner_sha256": source_hashes[RUNNER],
                "bootstrap_sha256": source_hashes[BOOTSTRAP], "receipt_hook_sha256": source_hashes[RECEIPT_HOOK],
                "cc": CC, "cxx": CXX, "cc_version_requirement": "GCC 11.4 series via --version",
                "cxx_version_requirement": "G++ 11.4 series via --version", "local_package_sha256": package["sha256"],
                "remote_package_sha256": package["sha256"], "pinned_download_explicitly_authorized": "true",
                "credentials_in_runtime_env": "false"}
    if any(not isinstance(value, str) for value in metadata.values()):
        raise RuntimeError("Ray metadata must contain only strings")
    runtime_env = {"env_vars": {
        "QWEN_USE_UV_ENV": "1", "QWEN_UV_PYTHON": "3.11", "QWEN_UV_ENV_DIR": "/tmp/qwen35-attested-vllm0191-cu128-py311-env",
        "QWEN_VLLM_SPEC": "vllm==0.19.1", "QWEN_TRANSFORMERS_SPEC": "transformers==5.8.0", "QWEN_TORCH_BACKEND": "cu128",
        "QWEN_DOWNLOAD_DIR": "/tmp/qwen35-attested-hf-cache", "QWEN_HF_HOME": "/tmp/qwen35-attested-hf-cache",
        "QWEN_S3_ENV_FILE": "/tmp/.structured-thinking-s3.env", "QWEN_ENFORCE_EAGER": "1", "VLLM_USE_V1": "0",
        "QWEN_GDN_PREFILL_BACKEND": "triton", "CC": CC, "CXX": CXX, "PYTHONUNBUFFERED": "1"},
        "excludes": [".git/**", ".venv/**", "hf_models/**", "experiments/**", "**/__pycache__/**", "*.pyc", "*.log"]}
    return {"schema_version": 1, "campaign": args.campaign, "created_utc": datetime.now(timezone.utc).isoformat(),
            "request": request_identity(args, package, source_hashes), "source_hashes": source_hashes,
            "model": {"id": "Qwen/Qwen3.5-27B", "revision": MODEL_REVISION, "cache": "/tmp/qwen35-attested-hf-cache",
                      "config_sha256": MODEL_CONFIG_SHA256, "weight_index_sha256": MODEL_WEIGHT_INDEX_SHA256,
                      "resolution": "explicit_pinned_download_then_hash_attestation"},
            "s3": {"run_prefix": args.s3_uri, "worker_env_file": "/tmp/.structured-thinking-s3.env", "worker_env_mode": "0600",
                   "credentials_in_runtime_env": False},
            "transport": {"kind": "kubectl_exec_remote_zip", "local_package": package,
                          "remote_package": {"path": args.remote_zip, "sha256": package["sha256"], "unpack_root": "zip_root",
                                             "verified_members": package["verified_members"]},
                          "kubectl": {"path": args.kubectl, "kubeconfig": args.remote_kubeconfig,
                                      "namespace": args.remote_namespace, "head_pod": args.remote_head_pod}},
            "job": {"requested_submission_id": args.submission_id, "submission_id": None,
                    "submit_status": "DRY_RUN" if args.dry_run else "SUBMITTING", "shard": {"num_shards": 2, "shard_index": 1},
                    "resources": {"accelerator_type:A100": 0.001, "num_gpus": 1, "num_cpus": 8},
                    "runtime_env": runtime_env, "metadata": metadata}}


def build_command(args: argparse.Namespace, payload: dict[str, Any]) -> list[str]:
    job = payload["job"]
    entrypoint = ["python", BOOTSTRAP, "--out", f"experiments/rebuttal_20260726/graph_only_validity_probe_a100_tp1_no_premise_blcr_20260726/{args.campaign}",
                  "--s3-uri", args.s3_uri, "--runner-sha256", payload["source_hashes"][RUNNER],
                  "--receipt-hook-sha256", payload["source_hashes"][RECEIPT_HOOK], "--allow-pinned-model-download"]
    ray = ["ray", "job", "submit", "--address", args.address, "--submission-id", args.submission_id,
           "--working-dir", args.remote_zip, "--entrypoint-num-gpus", "1", "--entrypoint-num-cpus", "8",
           "--entrypoint-resources", json.dumps({"accelerator_type:A100": 0.001}),
           "--metadata-json", json.dumps(job["metadata"], separators=(",", ":")),
           "--runtime-env-json", json.dumps(job["runtime_env"], separators=(",", ":")), "--no-wait", "--", *entrypoint]
    return [args.kubectl, "--kubeconfig", args.remote_kubeconfig, "--namespace", args.remote_namespace,
            "exec", args.remote_head_pod, "--", *ray]


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--campaign", required=True); parser.add_argument("--submission-id", required=True); parser.add_argument("--s3-uri", required=True)
    parser.add_argument("--remote-kubeconfig", required=True); parser.add_argument("--remote-namespace", required=True); parser.add_argument("--remote-head-pod", required=True)
    parser.add_argument("--remote-zip", required=True); parser.add_argument("--local-zip", required=True); parser.add_argument("--working-dir", required=True)
    parser.add_argument("--a100-resource", required=True); parser.add_argument("--cc", required=True); parser.add_argument("--cxx", required=True)
    parser.add_argument("--allow-pinned-model-download", action="store_true"); parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--address", default=RAY_ADDRESS); parser.add_argument("--kubectl", default="kubectl")
    args = parser.parse_args(argv)
    if not CAMPAIGN_RE.fullmatch(args.campaign): parser.error("--campaign must be a safe BLCR-only shard1of2 identifier")
    if not SUBMISSION_RE.fullmatch(args.submission_id): parser.error("--submission-id must be a raysubmit_ identifier")
    if args.address != RAY_ADDRESS: parser.error(f"BLCR remote zip transport requires --address {RAY_ADDRESS}")
    if not args.allow_pinned_model_download: parser.error("--allow-pinned-model-download is required, including for --dry-run")
    if args.a100_resource != "accelerator_type:A100=0.001": parser.error("--a100-resource must be accelerator_type:A100=0.001")
    if (args.cc, args.cxx) != (CC, CXX): parser.error("--cc and --cxx must attest the BLCR system GCC paths")
    if not K8S_RE.fullmatch(args.remote_namespace) or args.remote_namespace != BLCR_NAMESPACE:
        parser.error(f"--remote-namespace must be the attested BLCR namespace {BLCR_NAMESPACE}")
    if not K8S_RE.fullmatch(args.remote_head_pod) or args.remote_head_pod != BLCR_HEAD_POD:
        parser.error(f"--remote-head-pod must be the attested BLCR head {BLCR_HEAD_POD}")
    kubeconfig = Path(args.remote_kubeconfig)
    if not kubeconfig.is_absolute() or not kubeconfig.is_file(): parser.error("--remote-kubeconfig must be an existing absolute file")
    remote = Path(args.remote_zip)
    if not remote.is_absolute() or not REMOTE_ZIP_RE.fullmatch(args.remote_zip) or ".." in remote.parts: parser.error("--remote-zip must be a safe absolute .zip path")
    if not args.s3_uri.startswith("s3://") or not args.s3_uri.rstrip("/").endswith("/" + args.campaign): parser.error("--s3-uri must be an independent prefix ending in campaign")
    return args


def canonical_manifest_path(campaign: str) -> Path:
    return MANIFEST_DIR / f"{campaign}.graph-only-blcr-a100.launch.json"


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    working_dir = Path(args.working_dir).resolve()
    if not working_dir.is_dir(): raise SystemExit("--working-dir must be an existing frozen source bundle")
    hashes = verify_bundle(working_dir); package = package_attestation(args, hashes); payload = build_payload(args, hashes, package)
    manifest = canonical_manifest_path(args.campaign)
    if manifest.exists():
        old = json.loads(manifest.read_text())
        if args.dry_run and old.get("request") == payload["request"]:
            print(json.dumps({"manifest": str(manifest), "idempotent_dry_run": True}, sort_keys=True)); return 0
        raise SystemExit("BLCR campaign manifest already exists; only exact idempotent --dry-run is allowed")
    command = build_command(args, payload)
    if args.dry_run:
        print(json.dumps({"manifest": str(manifest), "command": command, "payload": payload}, sort_keys=True)); return 0
    atomic_json(manifest, payload)
    try:
        result = subprocess.run(command, cwd=ROOT, check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        output, returncode = result.stdout, result.returncode
    except OSError as exc:
        output, returncode = str(exc), None
    actual = re.search(r"raysubmit_[A-Za-z0-9]+", output)
    succeeded = returncode == 0 and actual is not None and actual.group(0) == args.submission_id
    job = payload["job"]; job.update({"submitted_utc": datetime.now(timezone.utc).isoformat(), "returncode": returncode,
                                       "submit_status": "SUBMITTED" if succeeded else "FAILED", "submission_id": args.submission_id if succeeded else None})
    if not succeeded: job["submit_output_tail"] = output[-4000:]
    atomic_json(manifest, payload); print(json.dumps(job, sort_keys=True))
    return 0 if succeeded else (returncode or 1)


if __name__ == "__main__":
    raise SystemExit(main())
