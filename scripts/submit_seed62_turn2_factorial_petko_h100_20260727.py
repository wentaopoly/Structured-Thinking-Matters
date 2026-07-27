#!/usr/bin/env python3
"""Fail-closed Petko H100 submission contract for seed62 Turn-2 shard1.

The default is a local dry run.  Only ``--execute`` can invoke kubectl/Ray.
The kubeconfig is deliberately treated as an opaque command-line path: this
tool neither opens it nor records it in the launch manifest.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
RUNNER = "scripts/ray_seed62_turn2_factorial_h100_20260727.py"
VALIDATOR = "analysis/validate_seed62_turn2_factorial_h100_20260727.py"
BOOTSTRAP = "scripts/ray_seed62_turn2_factorial_blcr_h100_bootstrap_20260727.py"
RECEIPT = "scripts/s3_receipt_hook_graph_only_no_premise_a100_20260726.py"
REQUIRED = (
    RUNNER, VALIDATOR, BOOTSTRAP, RECEIPT,
    "scripts/ray_gold_cpdag_turn2_no_premise_20260726.py",
    "scripts/ray_gold_cpdag_decomposition_20260724.py",
    "scripts/ray_graph_only_validity_no_premise_blcr_a100_bootstrap_20260726.py",
    "scripts/ray_run_qwen35_full_id_one.py", "datasets/corr2cause/test.csv",
    "analysis/oracle_cpdag_id.json", "pyproject.toml", "run.py", "src/__init__.py",
    "src/cladder.py", "src/config.py", "src/evaluate.py", "src/pipeline.py", "src/prompts.py",
    "src/s3_artifacts.py", "src/schema.py",
    "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62/results.json",
    "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62/frozen_plan.json",
    "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62_validation.json",
)
NAMESPACE = "demo-nmlp-3cs"
RAY_ADDRESS = "http://127.0.0.1:8265"
PETKO_HEAD_POD = "petko-image-test-cluster-head-txt27"
SHARD_INDEX, SHARD_START, SHARD_STOP = 1, 64, 128
CAMPAIGN_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{2,110}-petko-h100-shard1of2$")
SUBMISSION_RE = re.compile(r"^raysubmit_[A-Za-z0-9]+$")
K8S_RE = re.compile(r"^[a-z0-9]([-a-z0-9]*[a-z0-9])?$")
REMOTE_ZIP_RE = re.compile(r"^/[A-Za-z0-9][A-Za-z0-9._/-]*\.zip$")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def safe_zip_attestation(path: Path, source_hashes: dict[str, str]) -> dict[str, Any]:
    if not path.is_absolute() or path.suffix != ".zip" or not path.is_file() or not zipfile.is_zipfile(path):
        raise SystemExit("--local-zip must be an existing absolute valid .zip")
    try:
        with zipfile.ZipFile(path) as archive:
            members: dict[str, zipfile.ZipInfo] = {}
            for info in archive.infolist():
                name = info.filename.rstrip("/")
                if not name:
                    continue
                parts = PurePosixPath(name).parts
                is_symlink = (info.external_attr >> 16) & 0o170000 == 0o120000
                if (name.startswith("/") or any(part in ("", ".", "..") for part in parts)
                        or name in members or info.flag_bits & 0x1 or is_symlink):
                    raise SystemExit("local zip has an unsafe, encrypted, symlink, or duplicate member")
                members[name] = info
            verified = {}
            for relative in REQUIRED:
                info = members.get(relative)
                if info is None or info.is_dir():
                    raise SystemExit(f"local zip lacks required root member: {relative}")
                actual = hashlib.sha256(archive.read(info)).hexdigest()
                if actual != source_hashes[relative]:
                    raise SystemExit(f"local zip member SHA mismatch: {relative}")
                verified[relative] = actual
    except (OSError, zipfile.BadZipFile) as exc:
        raise SystemExit(f"unable to inspect --local-zip: {exc}") from exc
    return {"path": str(path), "sha256": sha256(path), "verified_members": verified}


def parse_allowlist(value: str) -> list[str]:
    allowlist = value.split(",")
    if not allowlist or any(not K8S_RE.fullmatch(item) for item in allowlist) or len(set(allowlist)) != len(allowlist):
        raise argparse.ArgumentTypeError("--head-pod-allowlist must be a unique comma-separated exact pod-name allowlist")
    return allowlist


def validate_gate(gate: dict[str, Any], args: argparse.Namespace, package: dict[str, Any]) -> None:
    """Require one fresh, externally produced gate bound to every remote fact."""
    try:
        created = datetime.fromisoformat(gate["created_utc"].replace("Z", "+00:00"))
        age = (datetime.now(timezone.utc) - created).total_seconds()
    except (KeyError, TypeError, ValueError) as exc:
        raise SystemExit("gate has no valid created_utc") from exc
    expected_candidate = {"campaign": args.campaign, "job_id": args.submission_id, "output_prefix": args.s3_uri}
    fields = gate.get("gate", {})
    mode = gate.get("submission_mode", "immediate")
    capacity_ok = ((mode == "immediate" and fields.get("physical_h100_idle") is True and fields.get("logical_ray_idle") is True)
                   or (mode == "queue_for_next_h100" and fields.get("queue_admissible") is True))
    remote_zip = gate.get("remote_zip", {})
    target = gate.get("target", {})
    expected_target = {"cluster": "petko", "namespace": NAMESPACE, "head_pod": args.head_pod,
                       "head_pod_allowlist": args.head_pod_allowlist, "ray_address": RAY_ADDRESS}
    required = ("operational_attestation_fresh", "compiler_runtime", "ray_job_id_absent", "output_prefix_empty")
    if (gate.get("passed") is not True or age < -30 or age > 300 or not capacity_ok
            or any(fields.get(name) is not True for name in required) or gate.get("validation_errors")
            or gate.get("scheduling_outcome_metrics_used") is not False
            or gate.get("candidate") != expected_candidate
            or remote_zip != {"path": args.remote_zip, "sha256": package["sha256"], "present": True}
            or target != expected_target):
        raise SystemExit("fresh gate must bind candidate, exact Petko head allowlist, and remote zip SHA/presence")


def build_command(args: argparse.Namespace, hashes: dict[str, str]) -> list[str]:
    runtime = {"env_vars": {"QWEN_USE_UV_ENV": "1", "QWEN_UV_PYTHON": "3.11",
        "QWEN_UV_ENV_DIR": "/tmp/qwen35-attested-vllm0191-cu128-py311-env", "QWEN_VLLM_SPEC": "vllm==0.19.1",
        "QWEN_TRANSFORMERS_SPEC": "transformers==5.8.0", "QWEN_TORCH_BACKEND": "cu128",
        "QWEN_DOWNLOAD_DIR": "/tmp/qwen35-attested-hf-cache", "QWEN_HF_HOME": "/tmp/qwen35-attested-hf-cache",
        "QWEN_S3_ENV_FILE": "/tmp/.structured-thinking-s3.env", "QWEN_GDN_PREFILL_BACKEND": "triton",
        "QWEN_ENFORCE_EAGER": "1", "VLLM_USE_V1": "0", "CC": "/usr/bin/gcc", "CXX": "/usr/bin/g++",
        "PYTHONUNBUFFERED": "1"}, "excludes": [".git/**", ".venv/**", "hf_models/**", "**/__pycache__/**", "*.pyc", "*.log"]}
    metadata = {"project": "structured-thinking", "campaign": args.campaign, "target_cluster": "petko",
        "accelerator": "H100", "logical_shard": "shard1of2", "positions": "64:128", "tensor_parallel_size": "1",
        "model_revision": "fc05daec18b0a78c049392ed2e771dde82bdf654", "runner_sha256": hashes[RUNNER],
        "validator_sha256": hashes[VALIDATOR], "bootstrap_sha256": hashes[BOOTSTRAP], "automatic_loser_stop": "false"}
    entrypoint = ["python", BOOTSTRAP, "--out", f"experiments/rebuttal_20260726/gold_cpdag_decomposition/{args.campaign}",
        "--s3-uri", args.s3_uri, "--shard-index", "1", "--runner-sha256", hashes[RUNNER],
        "--validator-sha256", hashes[VALIDATOR], "--receipt-hook-sha256", hashes[RECEIPT], "--allow-pinned-model-download"]
    ray = ["ray", "job", "submit", "--address", RAY_ADDRESS, "--submission-id", args.submission_id,
        "--working-dir", args.remote_zip, "--entrypoint-num-gpus", "1", "--entrypoint-num-cpus", "8",
        "--entrypoint-resources", json.dumps({"accelerator_type:H100": 0.001}), "--runtime-env-json",
        json.dumps(runtime, separators=(",", ":")), "--metadata-json", json.dumps(metadata, separators=(",", ":")),
        "--no-wait", "--", *entrypoint]
    return ["kubectl", "--kubeconfig", args.kubeconfig, "--namespace", NAMESPACE, "exec", args.head_pod, "--", *ray]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    for name in ("campaign", "submission-id", "s3-uri", "gate", "local-zip", "remote-zip", "kubeconfig", "head-pod", "manifest"):
        parser.add_argument(f"--{name}", required=True)
    parser.add_argument("--namespace", required=True); parser.add_argument("--shard-index", type=int, required=True)
    parser.add_argument("--head-pod-allowlist", required=True, type=parse_allowlist); parser.add_argument("--execute", action="store_true")
    args = parser.parse_args(argv)
    if (not CAMPAIGN_RE.fullmatch(args.campaign) or not SUBMISSION_RE.fullmatch(args.submission_id)
            or args.shard_index != SHARD_INDEX or args.namespace != NAMESPACE or args.head_pod != PETKO_HEAD_POD
            or args.head_pod_allowlist != [PETKO_HEAD_POD]
            or not args.s3_uri.startswith("s3://") or not args.s3_uri.rstrip("/").endswith("/" + args.campaign)):
        parser.error("requires Petko shard1of2 campaign, unique identity/S3 binding, exact namespace, and allowed head pod")
    if not Path(args.kubeconfig).is_absolute(): parser.error("--kubeconfig must be an absolute opaque CLI path")
    remote = Path(args.remote_zip)
    if not remote.is_absolute() or not REMOTE_ZIP_RE.fullmatch(args.remote_zip) or ".." in remote.parts:
        parser.error("--remote-zip must be a safe absolute .zip path")
    manifest = Path(args.manifest)
    if manifest.exists(): raise SystemExit("refusing to overwrite launch manifest")
    hashes = {item: sha256(ROOT / item) for item in REQUIRED}
    package = safe_zip_attestation(Path(args.local_zip), hashes)
    try: gate = json.loads(Path(args.gate).read_text())
    except (OSError, json.JSONDecodeError) as exc: raise SystemExit(f"cannot read valid gate JSON: {exc}") from exc
    validate_gate(gate, args, package)
    command = build_command(args, hashes)
    value = {"status": "SUBMITTING" if args.execute else "DRY_RUN_LOCAL_ONLY", "created_utc": datetime.now(timezone.utc).isoformat(),
        "campaign": args.campaign, "request": {"submission_id": args.submission_id, "s3_uri": args.s3_uri,
        "shard": {"num_shards": 2, "shard_index": 1, "start": SHARD_START, "stop_exclusive": SHARD_STOP}},
        "target": {"cluster": "petko", "namespace": NAMESPACE, "head_pod": args.head_pod, "head_pod_allowlist": args.head_pod_allowlist,
        "ray_address": RAY_ADDRESS, "no_worker_or_node_pod_pin": True}, "gate": {"path": args.gate, "sha256": sha256(Path(args.gate))},
        "package": package, "source_hashes": hashes, "job": {"resources": {"accelerator_type:H100": 0.001, "num_gpus": 1, "num_cpus": 8},
        "submission_id": None}, "kubeconfig": "opaque_cli_parameter_not_persisted", "automatic_loser_stop": False,
        "command_redacted": ["kubectl", "--kubeconfig", "<CLI_PATH>", "--namespace", NAMESPACE, "exec", args.head_pod, "--", "ray", "job", "submit"]}
    manifest.parent.mkdir(parents=True, exist_ok=True); manifest.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    if not args.execute:
        print(json.dumps({"status": value["status"], "manifest": str(manifest)}, sort_keys=True)); return 0
    try:
        result = subprocess.run(command, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
        returncode, output = result.returncode, result.stdout
    except OSError as exc:
        returncode, output = None, str(exc)
    succeeded = returncode == 0 and args.submission_id in output
    value["status"] = "SUBMITTED" if succeeded else "FAILED"; value["job"].update({"submission_id": args.submission_id if succeeded else None,
        "returncode": returncode, "submit_output_tail": output[-4000:]})
    manifest.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    return 0 if succeeded else 1


if __name__ == "__main__":
    raise SystemExit(main())
