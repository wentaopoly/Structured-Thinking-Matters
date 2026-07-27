#!/usr/bin/env python3
"""Submit one gated H100 graph-only speculative racer to BLCR.

No stop/cancel command exists here.  A completed H100 candidate is only a
potential winner after its durable artifacts pass the separate H100 validator.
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
MANIFEST_DIR = ROOT / "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727"
RAY_ADDRESS = "http://127.0.0.1:8265"
MODEL_REVISION = "fc05daec18b0a78c049392ed2e771dde82bdf654"
FROZEN_SOURCE = "experiments/rebuttal_20260724/graph_only_validity_probe/pilot_192_frozen/frozen_manifest.json"
FROZEN_SHA256 = "abfbb5e1ffee9dbd28241db71aa5b90ff9740b5356e38a8d44cb96d4f16249e9"
REFERENCE = "analysis/validity_preserving_probe_20260723.py"
REFERENCE_SHA256 = "4f4b6e2bfbda1d6a1e5c9a6dc37e1e87d7a22e2c7418e45ede1ba05ef3458eb2"
RUNNER = "scripts/run_graph_only_validity_no_premise_h100_20260727.py"
BOOTSTRAP = "scripts/ray_graph_only_validity_no_premise_blcr_h100_bootstrap_20260727.py"
RECEIPT = "scripts/s3_receipt_hook_graph_only_no_premise_a100_20260726.py"
REQUIRED = (RUNNER, BOOTSTRAP, RECEIPT, "scripts/run_graph_only_validity_no_premise_a100_20260726.py",
    "scripts/ray_graph_only_validity_no_premise_blcr_a100_bootstrap_20260726.py", "scripts/ray_run_qwen35_full_id_one.py",
    FROZEN_SOURCE, REFERENCE, "analysis/reference_cpdag_solver.py", "pyproject.toml", "run.py", "src/__init__.py",
    "src/config.py", "src/pipeline.py", "src/prompts.py", "src/schema.py", "src/evaluate.py", "src/cladder.py", "src/s3_artifacts.py")
SOURCE_IDENTITIES = {
    0: {"campaign": "qwen35-graph-only-no-premise-a100-tp1-uat-20260726-v3-shard0of2", "submission_id": "raysubmit_GraphOnlyNP0A100V3"},
    1: {"campaign": "qwen35-graph-only-no-premise-20260726-v2-blcr-a100-shard1of2", "submission_id": "raysubmit_GraphOnlyNP1BlcrA100V2"},
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def atomic_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name("." + path.name + ".tmp")
    temp.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    os.replace(temp, path)


def verify_bundle(working: Path) -> dict[str, str]:
    values = {}
    for relative in REQUIRED:
        path = working / relative
        if not path.is_file():
            raise SystemExit(f"required race bundle member missing: {relative}")
        values[relative] = sha256(path)
    if values[FROZEN_SOURCE] != FROZEN_SHA256 or values[REFERENCE] != REFERENCE_SHA256:
        raise SystemExit("frozen graph source or oracle validator hash drift")
    return values


def attest_zip(path: Path, hashes: dict[str, str]) -> dict[str, Any]:
    if not path.is_absolute() or path.suffix != ".zip" or not path.is_file() or not zipfile.is_zipfile(path):
        raise SystemExit("--local-zip must be an existing absolute zip")
    with zipfile.ZipFile(path) as archive:
        entries = {}
        for info in archive.infolist():
            name = info.filename.rstrip("/")
            if not name:
                continue
            parts = PurePosixPath(name).parts
            if name.startswith("/") or any(part in ("", ".", "..") for part in parts) or name in entries:
                raise SystemExit("zip has an unsafe or duplicate archive member")
            entries[name] = info
        verified = {}
        for relative in REQUIRED:
            info = entries.get(relative)
            parts = PurePosixPath(relative).parts
            if info is None or info.is_dir() or any(part in ("", ".", "..") for part in parts):
                raise SystemExit(f"zip lacks safe root-level member: {relative}")
            actual = hashlib.sha256(archive.read(info)).hexdigest()
            if actual != hashes[relative]:
                raise SystemExit(f"zip member hash mismatch: {relative}")
            verified[relative] = actual
    return {"path": str(path), "sha256": sha256(path), "verified_members": verified, "unpack_root": "zip_root"}


def load_source(path: Path, shard: int) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
        request, job, model = value["request"], value["job"], value["model"]
    except Exception as exc:
        raise SystemExit(f"invalid source launch manifest: {exc}") from exc
    expected = SOURCE_IDENTITIES[shard]
    if (value.get("campaign"), request.get("campaign"), request.get("submission_id"), job.get("submission_id")) != (expected["campaign"], expected["campaign"], expected["submission_id"], expected["submission_id"]):
        raise SystemExit("source campaign/submission identity is not the frozen live A100 source")
    if request.get("shard", {}).get("num_shards") != 2 or request.get("shard", {}).get("shard_index") != shard:
        raise SystemExit("source logical shard does not match candidate")
    if request.get("source_hashes", {}).get(FROZEN_SOURCE) != FROZEN_SHA256 or request.get("source_hashes", {}).get(REFERENCE) != REFERENCE_SHA256:
        raise SystemExit("source frozen data/oracle hashes drift")
    if model.get("revision") != MODEL_REVISION:
        raise SystemExit("source model revision drift")
    return {"path": str(path), "sha256": sha256(path), "campaign": expected["campaign"], "submission_id": expected["submission_id"],
            "shard_index": shard, "frozen_source_sha256": FROZEN_SHA256, "oracle_sha256": REFERENCE_SHA256,
            "model_revision": MODEL_REVISION, "source_runner_sha256": request["source_hashes"].get("scripts/run_graph_only_validity_no_premise_a100_20260726.py")}


def candidate_from_gate(gate: dict[str, Any], campaign: str, submission_id: str, s3_uri: str, shard: int) -> dict[str, Any]:
    if gate.get("passed") is not True or gate.get("cluster") != "blcr" or gate.get("namespace") != "demo-nmlp-3cs":
        raise SystemExit("submission gate did not pass for BLCR")
    if not all(item.get("running") is True for item in gate.get("sources", [])) or len(gate.get("sources", [])) != 2:
        raise SystemExit("gate does not prove both source A100 jobs remain RUNNING")
    created = datetime.fromisoformat(gate["created_utc"].replace("Z", "+00:00"))
    if (datetime.now(timezone.utc) - created).total_seconds() > 300:
        raise SystemExit("submission gate is older than 300 seconds")
    for item in gate.get("candidates", []):
        if (item.get("campaign"), item.get("submission_id"), item.get("s3_uri"), item.get("shard_index")) == (campaign, submission_id, s3_uri, shard):
            if item.get("submission_id_absent") is True and item.get("s3_prefix_empty") is True:
                return item
    raise SystemExit("gate does not prove this exact candidate ID and empty S3 prefix")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--campaign", required=True); parser.add_argument("--submission-id", required=True); parser.add_argument("--s3-uri", required=True)
    parser.add_argument("--shard-index", type=int, required=True); parser.add_argument("--source-launch", required=True); parser.add_argument("--gate", required=True)
    parser.add_argument("--working-dir", required=True); parser.add_argument("--local-zip", required=True); parser.add_argument("--remote-zip", required=True)
    parser.add_argument("--kubeconfig", required=True); parser.add_argument("--namespace", required=True); parser.add_argument("--head-pod", required=True); parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.shard_index not in SOURCE_IDENTITIES or not re.fullmatch(r"raysubmit_[A-Za-z0-9]+", args.submission_id):
        parser.error("invalid shard or submission ID")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{2,110}", args.campaign) or f"shard{args.shard_index}of2" not in args.campaign or not args.s3_uri.rstrip("/").endswith("/" + args.campaign):
        parser.error("campaign/S3 identity must be safe and shard-indexed")
    if args.namespace != "demo-nmlp-3cs" or args.head_pod != "blcr-ray-cluster-head-2vxf8" or not Path(args.kubeconfig).is_file() or not Path(args.remote_zip).is_absolute():
        parser.error("BLCR target attestation failed")
    working = Path(args.working_dir).resolve(); hashes = verify_bundle(working); package = attest_zip(Path(args.local_zip), hashes)
    source = load_source(Path(args.source_launch), args.shard_index); gate = json.loads(Path(args.gate).read_text())
    gate_item = candidate_from_gate(gate, args.campaign, args.submission_id, args.s3_uri, args.shard_index)
    manifest = MANIFEST_DIR / f"{args.campaign}.launch.json"
    if manifest.exists():
        raise SystemExit("refusing existing H100 race campaign manifest")
    for prior in MANIFEST_DIR.glob("*.launch.json") if MANIFEST_DIR.exists() else []:
        value = json.loads(prior.read_text())
        identity = value.get("request", {})
        if identity.get("submission_id") == args.submission_id or identity.get("s3_uri") == args.s3_uri:
            raise SystemExit("submission ID or S3 prefix already reserved locally")
    metadata = {"project": "structured-thinking", "campaign": args.campaign, "role": "speculative_h100_racer", "accelerator": "H100", "tensor_parallel_size": "1",
        "logical_shard": f"shard{args.shard_index}of2", "source_campaign": source["campaign"], "source_submission_id": source["submission_id"],
        "model_revision": MODEL_REVISION, "frozen_source_sha256": FROZEN_SHA256, "oracle_sha256": REFERENCE_SHA256,
        "runner_sha256": hashes[RUNNER], "bootstrap_sha256": hashes[BOOTSTRAP], "receipt_hook_sha256": hashes[RECEIPT],
        "cc": "/usr/bin/gcc", "cxx": "/usr/bin/g++", "s3_prefix": args.s3_uri, "automatic_loser_stop": "false"}
    runtime = {"env_vars": {"QWEN_USE_UV_ENV": "1", "QWEN_UV_PYTHON": "3.11", "QWEN_UV_ENV_DIR": "/tmp/qwen35-attested-vllm0191-cu128-py311-env", "QWEN_VLLM_SPEC": "vllm==0.19.1", "QWEN_TRANSFORMERS_SPEC": "transformers==5.8.0", "QWEN_TORCH_BACKEND": "cu128", "QWEN_DOWNLOAD_DIR": "/tmp/qwen35-attested-hf-cache", "QWEN_HF_HOME": "/tmp/qwen35-attested-hf-cache", "QWEN_S3_ENV_FILE": "/tmp/.structured-thinking-s3.env", "QWEN_ENFORCE_EAGER": "1", "VLLM_USE_V1": "0", "QWEN_GDN_PREFILL_BACKEND": "triton", "CC": "/usr/bin/gcc", "CXX": "/usr/bin/g++", "PYTHONUNBUFFERED": "1"}, "excludes": [".git/**", ".venv/**", "hf_models/**", "experiments/**", "**/__pycache__/**", "*.pyc", "*.log"]}
    output = f"experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/{args.campaign}"
    job = {"requested_submission_id": args.submission_id, "submission_id": None, "submit_status": "DRY_RUN" if args.dry_run else "SUBMITTING", "resources": {"accelerator_type:H100": 0.001, "num_gpus": 1, "num_cpus": 8}, "metadata": metadata, "runtime_env": runtime, "output": output}
    value = {"schema_version": 1, "created_utc": datetime.now(timezone.utc).isoformat(), "campaign": args.campaign, "request": {"submission_id": args.submission_id, "s3_uri": args.s3_uri, "shard_index": args.shard_index, "source": source}, "source_hashes": hashes, "package": package, "gate": {"path": args.gate, "sha256": sha256(Path(args.gate)), "candidate": gate_item}, "job": job, "race_protocol": {"automatic_loser_stop": False, "winner_requirement": "per logical shard, the first valid terminal candidate wins independent of answer metrics: Ray SUCCEEDED exit 0, complete durable artifacts, and independent H100 validator pass", "a100_stop_authorized": False}}
    command = ["kubectl", "--kubeconfig", args.kubeconfig, "--namespace", args.namespace, "exec", args.head_pod, "--", "ray", "job", "submit", "--address", RAY_ADDRESS, "--submission-id", args.submission_id, "--working-dir", args.remote_zip, "--entrypoint-num-gpus", "1", "--entrypoint-num-cpus", "8", "--entrypoint-resources", json.dumps({"accelerator_type:H100": 0.001}), "--metadata-json", json.dumps(metadata, separators=(",", ":")), "--runtime-env-json", json.dumps(runtime, separators=(",", ":")), "--no-wait", "--", "python", BOOTSTRAP, "--out", output, "--s3-uri", args.s3_uri, "--runner-sha256", hashes[RUNNER], "--receipt-hook-sha256", hashes[RECEIPT], "--num-shards", "2", "--shard-index", str(args.shard_index), "--allow-pinned-model-download"]
    if args.dry_run:
        print(json.dumps({"manifest": str(manifest), "command": command}, sort_keys=True)); return 0
    atomic_json(manifest, value)
    result = subprocess.run(command, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
    ok = result.returncode == 0 and args.submission_id in result.stdout
    job.update({"submitted_utc": datetime.now(timezone.utc).isoformat(), "returncode": result.returncode, "submission_id": args.submission_id if ok else None, "submit_status": "SUBMITTED" if ok else "FAILED"})
    if not ok: job["submit_output_tail"] = result.stdout[-4000:]
    atomic_json(manifest, value)
    print(json.dumps({"campaign": args.campaign, "submission_id": job["submission_id"], "submit_status": job["submit_status"]}, sort_keys=True))
    return 0 if ok else (result.returncode or 1)


if __name__ == "__main__":
    raise SystemExit(main())
