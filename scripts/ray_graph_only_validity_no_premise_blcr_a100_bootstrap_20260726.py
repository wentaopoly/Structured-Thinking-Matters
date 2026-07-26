#!/usr/bin/env python3
"""BLCR-only, fail-closed bootstrap for the pinned graph-only A100 shard.

Unlike the UAT worker, this entrypoint may populate an empty local model cache,
but only after the caller explicitly opts in.  It never accepts a different
revision, cache location, compiler, runner, or decoder contract.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "scripts/run_graph_only_validity_no_premise_a100_20260726.py"
RECEIPT_HOOK = ROOT / "scripts/s3_receipt_hook_graph_only_no_premise_a100_20260726.py"
MODEL_ID = "Qwen/Qwen3.5-27B"
MODEL_REVISION = "fc05daec18b0a78c049392ed2e771dde82bdf654"
MODEL_CONFIG_SHA256 = "f8d190c5b89c1521220f935d2567a587d6e291ed69066a45a106560b05a2174c"
MODEL_WEIGHT_INDEX_SHA256 = "b3737e9d00bda0e37f0b873629d98bf9b407bef35735b9193c23d9844bcc96a6"
MODEL_CACHE = Path("/tmp/qwen35-attested-hf-cache")
CC = Path("/usr/bin/gcc")
CXX = Path("/usr/bin/g++")
S3_ALLOWED_KEYS = frozenset({
    "PROJ_S3_ACCESS_KEY_ID", "PROJ_S3_SECRET_ACCESS_KEY", "PROJ_S3_ENDPOINT_URL",
    "PROJ_S3_SAVE_PATH", "PROJ_S3_REGION", "PROJ_S3_VERIFY_SSL",
})


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def atomic_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name("." + path.name + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    os.replace(temporary, path)


def load_private_s3_env(path_text: str) -> None:
    path = Path(path_text)
    try:
        status = path.lstat()
    except OSError as exc:
        raise RuntimeError(f"worker S3 environment is unavailable: {path}: {exc}") from exc
    if not stat.S_ISREG(status.st_mode) or stat.S_IMODE(status.st_mode) != 0o600:
        raise RuntimeError("worker S3 environment must be a regular mode-0600 file")
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        key, separator, value = line.partition("=")
        if not separator or key.strip() not in S3_ALLOWED_KEYS:
            raise RuntimeError("worker S3 environment contains a malformed or unapproved key")
        os.environ.setdefault(key.strip(), value.strip().strip("'\""))


def attest_system_toolchain() -> dict[str, str]:
    """Prove the declared BLCR system compiler paths and 11.4 series."""
    attestation: dict[str, str] = {}
    for name, executable in (("CC", CC), ("CXX", CXX)):
        if os.environ.get(name) != str(executable) or not executable.is_file() or not os.access(executable, os.X_OK):
            raise RuntimeError(f"{name} must be the BLCR-approved system compiler {executable}")
        try:
            version = subprocess.run([str(executable), "--version"], check=True, text=True,
                                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout.splitlines()[0]
        except (OSError, subprocess.CalledProcessError, IndexError) as exc:
            raise RuntimeError(f"unable to attest {name} at {executable}") from exc
        if not re.search(r"(?<![0-9])11\.4(?:\.[0-9]+)?(?![0-9])", version):
            raise RuntimeError(f"{name} is not the required GCC/G++ 11.4 series: {version!r}")
        attestation[name] = str(executable)
        attestation[f"{name.lower()}_version"] = version
    return attestation


def snapshot_candidates(cache: Path) -> tuple[Path, ...]:
    return (
        cache / "models--Qwen--Qwen3.5-27B" / "snapshots" / MODEL_REVISION,
        cache / "snapshots" / MODEL_REVISION,
        cache / MODEL_REVISION,
    )


def resolve_cached_snapshot() -> Path:
    cache = MODEL_CACHE.resolve()
    snapshots = [candidate.resolve() for candidate in snapshot_candidates(cache) if candidate.is_dir()]
    if len(snapshots) != 1:
        raise RuntimeError("attested local model snapshot is missing or ambiguous in the approved cache")
    snapshot = snapshots[0]
    try:
        snapshot.relative_to(cache)
    except ValueError as exc:
        raise RuntimeError("resolved snapshot escapes the approved cache") from exc
    config, index = snapshot / "config.json", snapshot / "model.safetensors.index.json"
    if (snapshot.name != MODEL_REVISION or not config.is_file() or not index.is_file()
            or sha256(config) != MODEL_CONFIG_SHA256 or sha256(index) != MODEL_WEIGHT_INDEX_SHA256):
        raise RuntimeError("attested local model critical-file hash mismatch")
    return snapshot


def resolve_or_download_snapshot(allow_download: bool) -> tuple[Path, bool]:
    try:
        return resolve_cached_snapshot(), False
    except RuntimeError:
        if not allow_download:
            raise RuntimeError("model cache is absent or invalid; refusing network access without --allow-pinned-model-download")
    # This is the only network-capable operation in this file.  It is pinned
    # both at request time and again by the cache/hash attestation below.
    from huggingface_hub import snapshot_download
    downloaded = Path(snapshot_download(repo_id=MODEL_ID, revision=MODEL_REVISION,
                                        cache_dir=str(MODEL_CACHE))).resolve()
    snapshot = resolve_cached_snapshot()
    if downloaded != snapshot:
        raise RuntimeError("Hugging Face returned a snapshot outside the attested cache layout")
    return snapshot, True


def attest_file(path: Path, expected: str, label: str) -> None:
    if not re.fullmatch(r"[0-9a-f]{64}", expected) or not path.is_file() or sha256(path) != expected:
        raise RuntimeError(f"{label} SHA-256 attestation failed")


def build_runner_argv(args: argparse.Namespace, snapshot: Path) -> list[str]:
    return [sys.executable, str(RUNNER), "run", "--out", args.out, "--s3-uri", args.s3_uri,
            "--s3-receipt-hook", str(RECEIPT_HOOK), "--model-path", str(snapshot), "--tp", "1",
            "--gpu-util", "0.80", "--seed", "42", "--temperature", "0.6", "--top-p", "0.95",
            "--max-tokens", "16384", "--batch-size", "4", "--num-shards", "2", "--shard-index", "1"]


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True); parser.add_argument("--s3-uri", required=True)
    parser.add_argument("--runner-sha256", required=True); parser.add_argument("--receipt-hook-sha256", required=True)
    parser.add_argument("--s3-env-file", default="/tmp/.structured-thinking-s3.env")
    parser.add_argument("--allow-pinned-model-download", action="store_true")
    args = parser.parse_args(argv)
    if not args.s3_uri.startswith("s3://") or not args.s3_uri.rstrip("/").endswith("-blcr-a100-shard1of2"):
        parser.error("--s3-uri must be an independent BLCR shard1of2 campaign prefix")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from scripts.ray_run_qwen35_full_id_one import _maybe_reexec_in_uv_env
    _maybe_reexec_in_uv_env(target_script=Path(__file__).resolve(), target_args=sys.argv[1:] if argv is None else argv)
    if os.environ.get("VLLM_USE_V1") != "0" or os.environ.get("QWEN_ENFORCE_EAGER") != "1":
        raise RuntimeError("worker requires VLLM_USE_V1=0 and QWEN_ENFORCE_EAGER=1")
    toolchain = attest_system_toolchain()
    attest_file(RUNNER, args.runner_sha256, "runner")
    attest_file(RECEIPT_HOOK, args.receipt_hook_sha256, "receipt hook")
    load_private_s3_env(args.s3_env_file)
    snapshot, downloaded = resolve_or_download_snapshot(args.allow_pinned_model_download)
    # The runner's prepare gate intentionally requires an empty new campaign
    # directory (or its own identical frozen manifest on resume).  Therefore
    # materialize the frozen shard before adding this BLCR-only attestation.
    prepared = subprocess.run([sys.executable, str(RUNNER), "prepare", "--out", args.out,
                               "--num-shards", "2", "--shard-index", "1"], cwd=ROOT, check=False)
    if prepared.returncode:
        return prepared.returncode
    atomic_json(Path(args.out) / "blcr_bootstrap_attestation.json", {
        "model_id": MODEL_ID, "model_revision": MODEL_REVISION, "model_cache": str(MODEL_CACHE),
        "config_sha256": MODEL_CONFIG_SHA256, "weight_index_sha256": MODEL_WEIGHT_INDEX_SHA256,
        "download_explicitly_authorized": args.allow_pinned_model_download, "download_performed": downloaded,
        "resolved_snapshot": str(snapshot), "runner_sha256": args.runner_sha256,
        "receipt_hook_sha256": args.receipt_hook_sha256, "system_toolchain": toolchain,
        "created_utc": datetime.now(timezone.utc).isoformat(),
    })
    return subprocess.run(build_runner_argv(args, snapshot), cwd=ROOT, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
