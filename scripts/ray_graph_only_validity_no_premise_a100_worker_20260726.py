#!/usr/bin/env python3
"""Shell-free UAT worker bootstrap for one attested graph-only A100 shard.

The Ray submission supervisor deliberately passes this script as an argv
entrypoint.  It is the only place that reads the worker-local S3 environment
file; credentials therefore never enter Ray runtime-env metadata or the
submission command.  The snapshot lookup is local-cache-only: a worker may
not turn an attestation step into a Hugging Face download.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "scripts/run_graph_only_validity_no_premise_a100_20260726.py"
MODEL_ID = "Qwen/Qwen3.5-27B"
MODEL_REVISION = "fc05daec18b0a78c049392ed2e771dde82bdf654"
MODEL_CONFIG_SHA256 = "f8d190c5b89c1521220f935d2567a587d6e291ed69066a45a106560b05a2174c"
MODEL_WEIGHT_INDEX_SHA256 = "b3737e9d00bda0e37f0b873629d98bf9b407bef35735b9193c23d9844bcc96a6"
TOOLCHAIN_ROOT = "/tmp/cornetto-conda-gcc-1140"
CC = Path(f"{TOOLCHAIN_ROOT}/bin/x86_64-conda-linux-gnu-cc")
CXX = Path(f"{TOOLCHAIN_ROOT}/bin/x86_64-conda-linux-gnu-g++")
RECEIPT_HOOK = ROOT / "scripts/s3_receipt_hook_graph_only_no_premise_a100_20260726.py"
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


def load_private_s3_env(path_text: str) -> None:
    """Load approved keys only from a regular, exact-mode-0600 local file."""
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
        if not separator:
            raise RuntimeError("worker S3 environment contains a malformed line")
        key = key.strip()
        if key not in S3_ALLOWED_KEYS:
            raise RuntimeError(f"worker S3 environment contains an unapproved key: {key}")
        os.environ.setdefault(key, value.strip().strip("'\""))


def resolve_cached_snapshot(cache_text: str, revision: str) -> Path:
    """Return the exact pre-populated Hub snapshot, without network fallback."""
    if revision != MODEL_REVISION:
        raise RuntimeError("model revision is not the frozen attested revision")
    cache = Path(cache_text).resolve()
    candidates = (
        cache / "models--Qwen--Qwen3.5-27B" / "snapshots" / revision,
        cache / "snapshots" / revision,
        cache / revision,
    )
    snapshots = [candidate.resolve() for candidate in candidates if candidate.is_dir()]
    if len(snapshots) != 1:
        raise RuntimeError("attested local model snapshot is missing or ambiguous in the declared cache")
    snapshot = snapshots[0]
    try:
        snapshot.relative_to(cache)
    except ValueError as exc:
        raise RuntimeError("resolved snapshot escapes the declared local cache") from exc
    if snapshot.name != revision:
        raise RuntimeError("resolved snapshot directory does not end in the requested revision")
    config, index = snapshot / "config.json", snapshot / "model.safetensors.index.json"
    if not config.is_file() or not index.is_file():
        raise RuntimeError("attested local model snapshot lacks critical files")
    if sha256(config) != MODEL_CONFIG_SHA256 or sha256(index) != MODEL_WEIGHT_INDEX_SHA256:
        raise RuntimeError("attested local model critical-file hash mismatch")
    return snapshot


def build_runner_argv(args: argparse.Namespace, snapshot: Path) -> list[str]:
    return [
        sys.executable, str(RUNNER), "run", "--out", args.out, "--s3-uri", args.s3_uri,
        "--s3-receipt-hook", str(RECEIPT_HOOK), "--model-path", str(snapshot),
        "--tp", "1", "--gpu-util", "0.80", "--seed", "42", "--temperature", "0.6",
        "--top-p", "0.95", "--max-tokens", "16384", "--batch-size", "4",
        "--num-shards", str(args.num_shards), "--shard-index", str(args.shard_index),
    ]


def build_prepare_argv(args: argparse.Namespace) -> list[str]:
    """Materialize the exact shard manifest before the runner reads it."""
    return [
        sys.executable, str(RUNNER), "prepare", "--out", args.out,
        "--num-shards", str(args.num_shards), "--shard-index", str(args.shard_index),
    ]


def attest_receipt_hook(expected_sha256: str) -> Path:
    """The runner receives only the audited hook packaged at the zip root."""
    if not re.fullmatch(r"[0-9a-f]{64}", expected_sha256):
        raise RuntimeError("receipt hook SHA-256 is malformed")
    try:
        status = RECEIPT_HOOK.stat()
    except OSError as exc:
        raise RuntimeError(f"audited receipt hook is unavailable: {exc}") from exc
    if not stat.S_ISREG(status.st_mode):
        raise RuntimeError("audited receipt hook must be a regular file")
    if sha256(RECEIPT_HOOK) != expected_sha256:
        raise RuntimeError("audited receipt hook SHA-256 mismatch")
    return RECEIPT_HOOK


def attest_toolchain() -> None:
    for name, expected in (("CC", CC), ("CXX", CXX)):
        observed = os.environ.get(name)
        if observed != str(expected) or not expected.is_file() or not os.access(expected, os.X_OK):
            raise RuntimeError(
                f"{name} must be the approved executable A100 Triton toolchain path"
            )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--s3-uri", required=True)
    parser.add_argument("--receipt-hook-sha256", required=True)
    parser.add_argument("--model-cache", default="/tmp/qwen35-attested-hf-cache")
    parser.add_argument("--model-revision", default=MODEL_REVISION)
    parser.add_argument("--s3-env-file", default="/tmp/.structured-thinking-s3.env")
    parser.add_argument("--num-shards", type=int, required=True)
    parser.add_argument("--shard-index", type=int, required=True)
    args = parser.parse_args(argv)
    if args.num_shards not in (1, 2) or not 0 <= args.shard_index < args.num_shards:
        parser.error("only one deterministic shard from --num-shards {1,2} is allowed")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    # Use the established Python-3.11/vLLM-0.19.1 bootstrap before importing
    # the runner's vLLM-dependent project modules.
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from scripts.ray_run_qwen35_full_id_one import _maybe_reexec_in_uv_env
    _maybe_reexec_in_uv_env(target_script=Path(__file__).resolve(), target_args=sys.argv[1:] if argv is None else argv)
    if os.environ.get("VLLM_USE_V1") != "0" or os.environ.get("QWEN_ENFORCE_EAGER") != "1":
        raise RuntimeError("worker requires VLLM_USE_V1=0 and QWEN_ENFORCE_EAGER=1")
    attest_toolchain()
    load_private_s3_env(args.s3_env_file)
    snapshot = resolve_cached_snapshot(args.model_cache, args.model_revision)
    attest_receipt_hook(args.receipt_hook_sha256)
    prepared = subprocess.run(build_prepare_argv(args), cwd=ROOT, check=False)
    if prepared.returncode:
        return prepared.returncode
    return subprocess.run(build_runner_argv(args, snapshot), cwd=ROOT, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
