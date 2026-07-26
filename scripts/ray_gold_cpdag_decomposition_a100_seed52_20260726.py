#!/usr/bin/env python3
"""Strictly durable UAT A100 launcher for the predeclared gold-CPDAG seed-52 run.

This is deliberately a small supervisor around the common decomposition
runner.  It writes and uploads the immutable declaration before the model is
loaded, periodically uploads all result artifacts, and refuses a nonempty
output directory so a campaign cannot silently resume into another run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.ray_run_qwen35_full_id_one import (  # shared UAT bootstrap only
    _load_s3_env_file,
    _maybe_reexec_in_uv_env,
    _resolve_attested_snapshot,
)
from src.s3_artifacts import iter_artifact_files, load_s3_config_from_env, put_file, s3_key

MODEL_ID = "Qwen/Qwen3.5-27B"
MODEL_REVISION = "fc05daec18b0a78c049392ed2e771dde82bdf654"
DATASET_SHA256 = "c7bc74205a19627a9c185258d04317a42b5ed9088dce9f98cbdb76f6ce9520be"
ORACLE_SHA256 = "970fe2d254a71c727280989cd01b8697db43239c9e2e56a188fd25203f80319e"
MODEL_CONFIG_SHA256 = "f8d190c5b89c1521220f935d2567a587d6e291ed69066a45a106560b05a2174c"
MODEL_WEIGHT_INDEX_SHA256 = "b3737e9d00bda0e37f0b873629d98bf9b407bef35735b9193c23d9844bcc96a6"
SEED = 52
SMOKE_N = 16
FIXED_TIER = 128
GPU_UTIL = 0.80


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def atomic_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    temp.replace(path)


def upload_all(*, out: Path, config: object, run_prefix: str, timeout_s: int) -> dict[str, object]:
    """PUT every durable artifact; any error is fatal to this strict campaign."""
    uploaded: list[dict[str, object]] = []
    errors: list[dict[str, str]] = []
    for path in iter_artifact_files([out]):
        try:
            rel = path.resolve().relative_to(ROOT.resolve()).as_posix()
            uri = put_file(config, path, s3_key(config, run_prefix, rel), timeout_s=timeout_s)  # type: ignore[arg-type]
            uploaded.append({"path": rel, "s3_uri": uri, "sha256": sha256(path), "size_bytes": path.stat().st_size})
        except Exception as exc:  # retain all failures in the local audit trail
            errors.append({"path": str(path), "error": repr(exc)})
    payload: dict[str, object] = {
        "uploaded_utc": datetime.now(timezone.utc).isoformat(),
        "run_prefix": run_prefix,
        "uploaded_files": len(uploaded),
        "uploaded": uploaded,
        "errors": errors,
    }
    if errors:
        raise RuntimeError(f"strict S3 upload failed: {errors[0]}")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, help="Empty output directory, relative to the source bundle.")
    parser.add_argument("--run-prefix", required=True, help="Unique S3 prefix for this one campaign.")
    parser.add_argument("--model-cache", default="/tmp/qwen35-attested-hf-cache")
    parser.add_argument("--s3-timeout", type=int, default=120)
    parser.add_argument("--sync-interval", type=int, default=300)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if not args.run_prefix or "/" in args.run_prefix or args.run_prefix in {".", ".."}:
        raise SystemExit("--run-prefix must be a unique, single S3 path component")
    out = Path(args.out)
    if not out.is_absolute():
        out = ROOT / out
    out = out.resolve()
    try:
        out.relative_to(ROOT.resolve())
    except ValueError as exc:
        raise SystemExit("--out must remain within the frozen source bundle") from exc
    data = ROOT / "datasets/corr2cause/test.csv"
    oracle = ROOT / "analysis/oracle_cpdag_id.json"
    source = ROOT / "scripts/ray_gold_cpdag_decomposition_20260724.py"
    if sha256(data) != DATASET_SHA256:
        raise SystemExit("frozen dataset SHA-256 mismatch")
    if sha256(oracle) != ORACLE_SHA256:
        raise SystemExit("frozen oracle SHA-256 mismatch")
    declaration: dict[str, object] = {
        "status": "FROZEN_BEFORE_MODEL_OUTCOMES",
        "campaign": args.run_prefix,
        "purpose": "independent UAT A100 seed-52 replication of gold-CPDAG error decomposition",
        "model": {"id": MODEL_ID, "revision": MODEL_REVISION, "config_sha256": MODEL_CONFIG_SHA256, "weight_index_sha256": MODEL_WEIGHT_INDEX_SHA256},
        "dataset": {"path": "datasets/corr2cause/test.csv", "sha256": DATASET_SHA256},
        "oracle": {"path": "analysis/oracle_cpdag_id.json", "sha256": ORACLE_SHA256},
        "sample_policy": {
            "smoke_n": SMOKE_N,
            "fixed_tier": FIXED_TIER,
            "tier_cap": FIXED_TIER,
            "rule": "execute the fixed 16-record smoke then all 128 predeclared records; no runtime or answer-metric selection",
        },
        "decoder": {
            "seed": SEED, "temperature": 0.6, "top_p": 0.95, "top_k": 0, "min_p": 0,
            "max_tokens_kg": 16384, "max_tokens_answer": 16384, "max_model_len": 32768,
            "batch_size": 4, "tensor_parallel_size": 1, "gpu_memory_utilization": GPU_UTIL,
            "enforce_eager": True, "vllm_use_v1": False, "gdn_prefill_backend": "triton",
        },
        "source": {"common_runner": "scripts/ray_gold_cpdag_decomposition_20260724.py", "common_runner_sha256": sha256(source)},
        "semantic_difference_from_nextron_seed42": "seed=52 and TP=1/A100 with gpu_memory_utilization=0.80 plus enforce_eager; all prompt, decoder sampling, token limits, data/oracle and sample IDs remain matched.",
    }
    if args.dry_run:
        print(json.dumps({"dry_run": True, "out": str(out), "declaration": declaration}, indent=2, sort_keys=True))
        return 0
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"refusing nonempty output directory: {out}")

    _load_s3_env_file()
    # This uses the already-established UAT vLLM 0.19.1/Python-3.11 bootstrap.
    _maybe_reexec_in_uv_env(
        target_script=Path(__file__).resolve(),
        target_args=sys.argv[1:],
    )
    config = load_s3_config_from_env(required=True)
    if config is None:  # appease type checkers; required=True raises instead.
        raise RuntimeError("strict S3 configuration unexpectedly absent")
    snapshot, model_attestation = _resolve_attested_snapshot(args.model_cache, MODEL_REVISION)
    critical = model_attestation.get("critical_files", {})
    if (
        not isinstance(critical, dict)
        or not isinstance(critical.get("config.json"), dict)
        or not isinstance(critical.get("model.safetensors.index.json"), dict)
        or critical["config.json"].get("sha256") != MODEL_CONFIG_SHA256
        or critical["model.safetensors.index.json"].get("sha256") != MODEL_WEIGHT_INDEX_SHA256
    ):
        raise RuntimeError("resolved model critical-file hashes do not match the frozen Nextron seed-42 snapshot")
    declaration["model"]["resolved_snapshot"] = str(snapshot)  # type: ignore[index]
    declaration["model"]["attestation"] = model_attestation  # type: ignore[index]
    atomic_json(out / "frozen_a100_seed52_declaration.json", declaration)
    first_upload = upload_all(out=out, config=config, run_prefix=args.run_prefix, timeout_s=args.s3_timeout)
    atomic_json(out / "s3_preflight_receipt.json", first_upload)
    # Upload the receipt itself before inference starts; this is the durability gate.
    upload_all(out=out, config=config, run_prefix=args.run_prefix, timeout_s=args.s3_timeout)

    env = os.environ.copy()
    env.update({
        # Do not resolve the venv's python symlink: resolving can jump to the
        # base interpreter and make the common runner miss installed packages.
        "REBUTTAL_UV_ENV": os.environ.get(
            "VIRTUAL_ENV",
            str(Path(sys.executable).parent.parent),
        ),
        "QWEN_DOWNLOAD_DIR": args.model_cache,
        "QWEN_GDN_PREFILL_BACKEND": "triton",
        "QWEN_ENFORCE_EAGER": "1",
        "VLLM_USE_V1": "0",
        "PYTHONUNBUFFERED": "1",
    })
    command = [
        sys.executable, str(source), "--out", str(out), "--dataset", str(data), "--oracle", str(oracle),
        "--smoke-n", str(SMOKE_N), "--tier-cap", str(FIXED_TIER), "--fixed-tier", str(FIXED_TIER),
        "--model-revision", MODEL_REVISION, "--model-path", str(snapshot), "--seed", str(SEED),
        "--batch-size", "4", "--tp", "1", "--gpu-util", str(GPU_UTIL),
    ]
    atomic_json(out / "runner_command.json", {"command": command, "environment_subset": {key: env[key] for key in ("QWEN_GDN_PREFILL_BACKEND", "QWEN_ENFORCE_EAGER", "VLLM_USE_V1")}})
    log_path = out / "runner.log"
    with log_path.open("a") as log:
        process = subprocess.Popen(command, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            next_sync = time.monotonic() + args.sync_interval
            while process.poll() is None:
                time.sleep(min(10, max(1, args.sync_interval)))
                if time.monotonic() >= next_sync:
                    upload_all(out=out, config=config, run_prefix=args.run_prefix, timeout_s=args.s3_timeout)
                    next_sync = time.monotonic() + args.sync_interval
            returncode = process.returncode
        except BaseException:
            # Strict durability is an execution gate: do not leave inference
            # running after its only artifact supervisor has failed.
            process.terminate()
            try:
                process.wait(timeout=30)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            raise
    atomic_json(out / "runner_exit.json", {"returncode": returncode, "finished_utc": datetime.now(timezone.utc).isoformat()})
    receipt = upload_all(out=out, config=config, run_prefix=args.run_prefix, timeout_s=args.s3_timeout)
    atomic_json(out / "s3_final_receipt.json", receipt)
    upload_all(out=out, config=config, run_prefix=args.run_prefix, timeout_s=args.s3_timeout)
    return returncode


if __name__ == "__main__":
    raise SystemExit(main())
