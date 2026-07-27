#!/usr/bin/env python3
"""Strict S3-durable H100/TP1 worker for the one speculative seed-52 race.

It is an independent H100 declaration, not an A100-labelled rerun.  Only
upload/bootstrap helpers are shared with the established A100 worker; all
hardware identity, artifact names, S3 prefix checks, and declaration content
are local to this file.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.gold_cpdag_seed52_speculative_race_protocol_20260726 import (  # noqa: E402
    CC, CXX, DATASET_SHA256, DECODER, FROZEN_128_IDS_SHA256, H100,
    MODEL_CONFIG_SHA256, MODEL_REVISION, MODEL_WEIGHT_INDEX_SHA256,
    ORACLE_SHA256, RACE_ID, SEED, sha256,
)
from scripts.ray_gold_cpdag_decomposition_20260724 import digest, stratified_ids  # noqa: E402
from scripts.ray_gold_cpdag_decomposition_a100_seed52_20260726 import (  # noqa: E402
    _load_s3_env_file, _maybe_reexec_in_uv_env, _resolve_attested_snapshot,
    atomic_json, upload_all,
)
from src.s3_artifacts import load_s3_config_from_env  # noqa: E402


def _compiler_attestation() -> dict[str, str]:
    attestation: dict[str, str] = {}
    for name, expected in (("CC", CC), ("CXX", CXX)):
        if os.environ.get(name) != expected or not Path(expected).is_file():
            raise RuntimeError(f"{name} must be the frozen UAT compiler {expected}")
        version = subprocess.run(
            [expected, "--version"],
            check=True,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        ).stdout.splitlines()[0]
        if "11.4.0" not in version:
            raise RuntimeError(f"{name} is not the required GCC/G++ 11.4.0: {version}")
        attestation[name.lower()] = expected
        attestation[f"{name.lower()}_version"] = version
    return attestation


def _frozen_ids() -> list[int]:
    with (ROOT / "datasets/corr2cause/test.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    ids = stratified_ids(rows, 128)
    if digest(ids) != FROZEN_128_IDS_SHA256:
        raise RuntimeError("predeclared 128 ID order hash mismatch")
    return ids


def _declaration(ids: list[int], source: Path, run_prefix: str) -> dict[str, Any]:
    return {
        "status": "FROZEN_BEFORE_MODEL_OUTCOMES", "race_id": RACE_ID,
        "campaign": run_prefix, "purpose": "one H100 speculative duplicate of running A100 seed-52 gold-CPDAG; not an A100 replication",
        "hardware": {"accelerator": "H100", "tensor_parallel_size": 1},
        "model": {"id": "Qwen/Qwen3.5-27B", "revision": MODEL_REVISION,
                  "config_sha256": MODEL_CONFIG_SHA256, "weight_index_sha256": MODEL_WEIGHT_INDEX_SHA256},
        "dataset": {"path": "datasets/corr2cause/test.csv", "sha256": DATASET_SHA256},
        "oracle": {"path": "analysis/oracle_cpdag_id.json", "sha256": ORACLE_SHA256},
        "sample_policy": {"smoke_n": 16, "fixed_tier": 128, "tier_cap": 128,
                          "tier_ids": ids, "tier_ids_sha256": FROZEN_128_IDS_SHA256,
                          "rule": "execute fixed smoke then all 128 frozen IDs; no outcome selection"},
        "decoder": dict(DECODER),
        "toolchain": {"cc": CC, "cxx": CXX, "version_requirement": "11.4.0"},
        "source": {"common_runner": "scripts/ray_gold_cpdag_decomposition_20260724.py", "common_runner_sha256": sha256(source)},
        "race_contract": {"a100_campaign": "gold-cpdag-decomposition-a100-seed52-20260726-v3",
                          "a100_submission_id": "raysubmit_GoldA100S52V3", "automatic_loser_stop": False},
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--run-prefix", required=True)
    parser.add_argument("--model-cache", default="/tmp/qwen35-attested-hf-cache")
    parser.add_argument("--s3-timeout", type=int, default=120)
    parser.add_argument("--sync-interval", type=int, default=300)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.run_prefix != H100["s3_prefix"]:
        raise SystemExit("H100 speculative worker refuses any output/S3 prefix other than its unique campaign prefix")
    if args.s3_timeout < 1 or args.sync_interval < 1:
        raise SystemExit("S3 timeout and sync interval must be positive")
    out = Path(args.out)
    if not out.is_absolute():
        out = ROOT / out
    out = out.resolve()
    try:
        out.relative_to(ROOT.resolve())
    except ValueError as exc:
        raise SystemExit("--out must remain in the frozen source bundle") from exc
    data, oracle = ROOT / "datasets/corr2cause/test.csv", ROOT / "analysis/oracle_cpdag_id.json"
    source = ROOT / "scripts/ray_gold_cpdag_decomposition_20260724.py"
    if sha256(data) != DATASET_SHA256 or sha256(oracle) != ORACLE_SHA256:
        raise SystemExit("frozen dataset or oracle SHA-256 mismatch")
    ids = _frozen_ids()
    declaration = _declaration(ids, source, args.run_prefix)
    if args.dry_run:
        print(json.dumps({"dry_run": True, "out": str(out), "declaration": declaration}, indent=2, sort_keys=True))
        return 0
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"refusing nonempty output directory: {out}")
    _load_s3_env_file()
    _maybe_reexec_in_uv_env(target_script=Path(__file__).resolve(), target_args=sys.argv[1:])
    declaration["toolchain"] = _compiler_attestation()
    config = load_s3_config_from_env(required=True)
    if config is None:
        raise RuntimeError("strict S3 configuration unexpectedly absent")
    snapshot, attestation = _resolve_attested_snapshot(args.model_cache, MODEL_REVISION)
    critical = attestation.get("critical_files", {})
    if not isinstance(critical, dict) or critical.get("config.json", {}).get("sha256") != MODEL_CONFIG_SHA256 or critical.get("model.safetensors.index.json", {}).get("sha256") != MODEL_WEIGHT_INDEX_SHA256:
        raise RuntimeError("resolved model critical-file hashes do not match frozen revision")
    declaration["model"]["resolved_snapshot"] = str(snapshot)  # type: ignore[index]
    declaration["model"]["attestation"] = attestation  # type: ignore[index]
    atomic_json(out / H100["declaration_name"], declaration)
    receipt = upload_all(out=out, config=config, run_prefix=args.run_prefix, timeout_s=args.s3_timeout)
    atomic_json(out / "s3_preflight_receipt.json", receipt)
    upload_all(out=out, config=config, run_prefix=args.run_prefix, timeout_s=args.s3_timeout)
    env = os.environ.copy()
    env.update({"REBUTTAL_UV_ENV": os.environ.get("VIRTUAL_ENV", str(Path(sys.executable).parent.parent)),
                "QWEN_DOWNLOAD_DIR": args.model_cache, "QWEN_GDN_PREFILL_BACKEND": "triton", "QWEN_ENFORCE_EAGER": "1",
                "VLLM_USE_V1": "0", "PYTHONUNBUFFERED": "1"})
    command = [sys.executable, str(source), "--out", str(out), "--dataset", str(data), "--oracle", str(oracle),
               "--smoke-n", "16", "--tier-cap", "128", "--fixed-tier", "128", "--model-revision", MODEL_REVISION,
               "--model-path", str(snapshot), "--seed", str(SEED), "--batch-size", "4", "--tp", "1", "--gpu-util", "0.8"]
    atomic_json(out / "runner_command.json", {"command": command, "hardware": "H100", "tensor_parallel_size": 1,
                                                "frozen_128_ids_sha256": FROZEN_128_IDS_SHA256})
    with (out / "runner.log").open("a") as log:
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
            process.terminate()
            try:
                process.wait(timeout=30)
            except subprocess.TimeoutExpired:
                process.kill(); process.wait()
            raise
    atomic_json(out / "runner_exit.json", {"exit_code": returncode, "campaign": args.run_prefix, "submission_id": H100["submission_id"],
                                             "hardware": "H100", "tensor_parallel_size": 1, "finished_utc": datetime.now(timezone.utc).isoformat()})
    receipt = upload_all(out=out, config=config, run_prefix=args.run_prefix, timeout_s=args.s3_timeout)
    atomic_json(out / "s3_final_receipt.json", receipt)
    upload_all(out=out, config=config, run_prefix=args.run_prefix, timeout_s=args.s3_timeout)
    return returncode


if __name__ == "__main__":
    raise SystemExit(main())
