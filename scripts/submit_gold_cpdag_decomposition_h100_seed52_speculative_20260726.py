#!/usr/bin/env python3
"""Submit one gated H100 *speculative duplicate* of the running A100 seed-52 run.

The program never queries live state to make its decision.  A human must
supply a fresh, complete local gate attestation immediately before invoking
it.  It never stops either racer; loser stopping is a separate offline
authorization script after independent artifact validation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from pathlib import PurePosixPath
from typing import Any

from scripts.gold_cpdag_seed52_speculative_race_protocol_20260726 import (
    A100, CC, CXX, DATASET_SHA256, H100, MODEL_REVISION, ORACLE_SHA256, RACE_ID,
    assert_distinct_race_identities, load_object, sha256, validate_submission_gate,
)

ROOT = Path(__file__).resolve().parents[1]
RAY_ADDRESS = "http://127.0.0.1:8265"
MANIFEST_DIR = ROOT / "experiments/rebuttal_20260726/gold_cpdag_decomposition"
REMOTE_ZIP_RE = re.compile(r"^/[A-Za-z0-9][A-Za-z0-9._/-]*\.zip$")
K8S_NAME_RE = re.compile(r"^[a-z0-9]([-a-z0-9]*[a-z0-9])?$")
FROZEN_INPUTS = {
    "datasets/corr2cause/test.csv": DATASET_SHA256,
    "analysis/oracle_cpdag_id.json": ORACLE_SHA256,
}
REQUIRED_SOURCES = (
    "pyproject.toml",
    "scripts/ray_gold_cpdag_decomposition_20260724.py",
    "scripts/ray_gold_cpdag_decomposition_a100_seed52_20260726.py",
    "scripts/ray_gold_cpdag_decomposition_h100_seed52_speculative_20260726.py",
    "scripts/gold_cpdag_seed52_speculative_race_protocol_20260726.py",
    "scripts/ray_run_qwen35_full_id_one.py",
    "src/__init__.py",
    "src/cladder.py",
    "src/config.py",
    "src/evaluate.py",
    "src/prompts.py",
    "src/schema.py",
    "src/s3_artifacts.py",
    "src/pipeline.py",
)
REQUIRED_BUNDLE_PATHS = tuple(FROZEN_INPUTS) + REQUIRED_SOURCES


def atomic_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    temporary.replace(path)


def verify_frozen_bundle(working_dir: Path) -> dict[str, str]:
    for relative, digest in FROZEN_INPUTS.items():
        path = working_dir / relative
        if not path.is_file() or sha256(path) != digest:
            raise SystemExit(f"frozen input mismatch: {relative}")
    missing = [
        relative for relative in REQUIRED_SOURCES
        if not (working_dir / relative).is_file()
    ]
    if missing:
        raise SystemExit("frozen source bundle missing: " + ", ".join(missing))
    return {
        relative: sha256(working_dir / relative)
        for relative in REQUIRED_BUNDLE_PATHS
    }


def local_zip_attestation(
    path: Path, source_hashes: dict[str, str]
) -> dict[str, Any]:
    if not path.is_absolute() or path.suffix != ".zip" or not path.is_file() or not zipfile.is_zipfile(path):
        raise SystemExit("--local-zip must be an existing absolute .zip file")
    try:
        with zipfile.ZipFile(path) as archive:
            members: dict[str, zipfile.ZipInfo] = {}
            for info in archive.infolist():
                name = info.filename.rstrip("/")
                if not name:
                    continue
                parts = PurePosixPath(name).parts
                if (
                    name.startswith("/")
                    or any(part in ("", ".", "..") for part in parts)
                    or name in members
                ):
                    raise SystemExit("local zip contains an unsafe or duplicate member")
                members[name] = info
            verified: dict[str, str] = {}
            for relative in REQUIRED_BUNDLE_PATHS:
                info = members.get(relative)
                if info is None or info.is_dir():
                    raise SystemExit(
                        f"local zip must contain root-level member: {relative}"
                    )
                observed = hashlib.sha256(archive.read(info)).hexdigest()
                if observed != source_hashes[relative]:
                    raise SystemExit(f"local zip member hash mismatch: {relative}")
                verified[relative] = observed
    except (OSError, zipfile.BadZipFile) as exc:
        raise SystemExit(f"unable to verify local zip: {exc}") from exc
    return {
        "path": str(path),
        "sha256": sha256(path),
        "unpack_root": "zip_root",
        "verified_members": verified,
    }


def build_payload(args: argparse.Namespace, working_dir: Path, gate: dict[str, Any], source_hashes: dict[str, str], package: dict[str, str]) -> dict[str, Any]:
    output = f"experiments/rebuttal_20260726/gold_decomposition/{H100['campaign']}/output"
    metadata = {
        "project": "structured-thinking", "campaign": H100["campaign"], "race_id": RACE_ID,
        "role": "speculative_duplicate", "accelerator": "H100", "tensor_parallel_size": "1",
        "seed": "52", "source_campaign": A100["campaign"],
        "source_submission_id": A100["submission_id"], "model_revision": MODEL_REVISION,
        "dataset_sha256": DATASET_SHA256, "oracle_sha256": ORACLE_SHA256,
        "s3_run_prefix": H100["s3_prefix"], "transport": "kubectl_exec_remote_zip",
        "local_package_sha256": package["sha256"], "remote_package_sha256": package["sha256"],
        "cc": CC, "cxx": CXX,
    }
    runtime_env = {"env_vars": {
        "QWEN_USE_UV_ENV": "1", "QWEN_UV_PYTHON": "3.11",
        "QWEN_UV_ENV_DIR": "/tmp/qwen35-attested-vllm0191-cu128-py311-env",
        "QWEN_VLLM_SPEC": "vllm==0.19.1", "QWEN_TRANSFORMERS_SPEC": "transformers==5.8.0",
        "QWEN_TORCH_BACKEND": "cu128", "QWEN_DOWNLOAD_DIR": "/tmp/qwen35-attested-hf-cache",
        "QWEN_HF_HOME": "/tmp/qwen35-attested-hf-cache", "QWEN_S3_ENV_FILE": "/tmp/.structured-thinking-s3.env",
        "QWEN_GDN_PREFILL_BACKEND": "triton", "QWEN_ENFORCE_EAGER": "1", "VLLM_USE_V1": "0",
        "CC": CC, "CXX": CXX, "PYTHONUNBUFFERED": "1",
    }, "excludes": [".git/**", ".venv/**", "hf_models/**", "experiments/**", "**/__pycache__/**", "*.pyc", "*.log"]}
    return {
        "schema_version": 1, "created_utc": datetime.now(timezone.utc).isoformat(), "campaign": H100["campaign"],
        "race_id": RACE_ID, "purpose": "one H100 speculative duplicate; not an A100 replication and not a full-seed job",
        "working_dir": str(working_dir), "source_hashes": source_hashes,
        "gate_attestation": {"path": args.gate_attestation, "sha256": sha256(Path(args.gate_attestation)), "content": gate},
        "transport": {"kind": "kubectl_exec_remote_zip", "address": RAY_ADDRESS, "local_package": package,
                      "remote_zip": args.remote_zip, "namespace": args.namespace, "head_pod": args.head_pod},
        "job": {"requested_submission_id": H100["submission_id"], "submission_id": None, "submit_status": "DRY_RUN" if args.dry_run else "SUBMITTING",
                "hardware": "H100", "tensor_parallel_size": 1, "metadata": metadata, "runtime_env": runtime_env,
                "output": output, "run_prefix": H100["s3_prefix"]},
        "race_protocol": {"a100": {"campaign": "gold-cpdag-decomposition-a100-seed52-20260726-v3", "submission_id": "raysubmit_GoldA100S52V3", "hardware": "A100"},
                          "h100": H100, "automatic_loser_stop": False,
                          "winner_requirement": "complete artifact + exit code 0 + independent gold validator pass"},
    }


def build_command(args: argparse.Namespace, payload: dict[str, Any]) -> list[str]:
    job = payload["job"]
    command = [args.kubectl, "--kubeconfig", args.kubeconfig, "--namespace", args.namespace, "exec", args.head_pod, "--",
               "ray", "job", "submit", "--address", RAY_ADDRESS, "--submission-id", H100["submission_id"],
               "--working-dir", args.remote_zip, "--entrypoint-num-gpus", "1", "--entrypoint-num-cpus", "8",
               "--entrypoint-resources", json.dumps({"accelerator_type:H100": 0.001}),
               "--metadata-json", json.dumps(job["metadata"], separators=(",", ":")),
               "--runtime-env-json", json.dumps(job["runtime_env"], separators=(",", ":")), "--no-wait", "--",
               "python", "scripts/ray_gold_cpdag_decomposition_h100_seed52_speculative_20260726.py",
               "--out", job["output"], "--run-prefix", H100["s3_prefix"]]
    return command


def manifest_path() -> Path:
    return MANIFEST_DIR / f"{H100['campaign']}.launch.json"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--working-dir", required=True)
    parser.add_argument("--gate-attestation", required=True, help="fresh local JSON; submitter never reads remote state")
    parser.add_argument("--max-gate-age-seconds", type=int, default=300)
    parser.add_argument("--kubeconfig", required=True)
    parser.add_argument("--namespace", required=True)
    parser.add_argument("--head-pod", required=True)
    parser.add_argument("--remote-zip", required=True)
    parser.add_argument("--local-zip", required=True)
    parser.add_argument("--kubectl", default="kubectl")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if args.max_gate_age_seconds < 1:
        parser.error("--max-gate-age-seconds must be positive")
    if not K8S_NAME_RE.fullmatch(args.namespace) or not K8S_NAME_RE.fullmatch(args.head_pod):
        parser.error("--namespace and --head-pod must be Kubernetes names")
    if args.namespace != H100["namespace"]:
        parser.error(f"--namespace must be {H100['namespace']} for this frozen race")
    if args.head_pod != "nmlp-uat-head-6nr9m":
        parser.error("--head-pod must be the frozen UAT Ray head nmlp-uat-head-6nr9m")
    remote_zip = Path(args.remote_zip)
    if not remote_zip.is_absolute() or ".." in remote_zip.parts or not REMOTE_ZIP_RE.fullmatch(args.remote_zip):
        parser.error("--remote-zip must be a safe absolute .zip path")
    if not Path(args.kubeconfig).is_absolute() or not Path(args.kubeconfig).is_file():
        parser.error("--kubeconfig must be an existing absolute file")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    assert_distinct_race_identities()
    working_dir = Path(args.working_dir).resolve()
    if not working_dir.is_dir():
        raise SystemExit("--working-dir must be an existing frozen source bundle")
    gate = load_object(Path(args.gate_attestation), "gate_attestation")
    errors = validate_submission_gate(gate, now=datetime.now(timezone.utc), max_age_seconds=args.max_gate_age_seconds)
    if errors:
        raise SystemExit("H100 speculative submission gate failed: " + ", ".join(errors))
    source_hashes = verify_frozen_bundle(working_dir)
    package = local_zip_attestation(Path(args.local_zip), source_hashes)
    payload = build_payload(args, working_dir, gate, source_hashes, package)
    path = manifest_path()
    if path.exists():
        raise SystemExit(f"refusing existing H100 speculative manifest: {path}")
    command = build_command(args, payload)
    if args.dry_run:
        print(json.dumps({"manifest": str(path), "command": command, "payload": payload}, indent=2, sort_keys=True))
        return 0
    atomic_json(path, payload)
    result = subprocess.run(command, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
    job = payload["job"]
    match = re.search(r"raysubmit_[A-Za-z0-9]+", result.stdout)
    succeeded = result.returncode == 0 and match is not None and match.group(0) == H100["submission_id"]
    job.update({"submission_id": H100["submission_id"] if succeeded else None, "submit_status": "SUBMITTED" if succeeded else "FAILED",
                "returncode": result.returncode, "submitted_utc": datetime.now(timezone.utc).isoformat()})
    if not succeeded:
        job["submit_output_tail"] = result.stdout[-4000:]
    atomic_json(path, payload)
    print(json.dumps({"manifest": str(path), **job}, sort_keys=True))
    return 0 if succeeded else (result.returncode or 1)


if __name__ == "__main__":
    raise SystemExit(main())
