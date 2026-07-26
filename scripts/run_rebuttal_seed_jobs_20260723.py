#!/usr/bin/env python3
"""Run one immutable, resumable Qwen3.5 rebuttal seed arm on Ray.

Designed as a Ray entrypoint.  It freezes the input CSV before inference and
stores manifests beside the output.  Re-running the same invocation resumes
the pipeline's atomic per-sample checkpoints; a changed dedup key fails fast.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _venv_bin(venv: Path, name: str) -> Path:
    return venv / "bin" / name


def activate_known_runtime() -> None:
    """Use the independently pinned, known-good vLLM 0.19.1 runtime."""
    if os.environ.get("REBUTTAL_UV_ACTIVE") == "1":
        return
    uv = shutil.which("uv")
    if not uv:
        bootstrap = Path("/tmp/rebuttal-uv-bootstrap")
        uv_bin = _venv_bin(bootstrap, "uv")
        if not uv_bin.exists():
            subprocess.run([sys.executable, "-m", "venv", str(bootstrap)], check=True)
            subprocess.run([str(_venv_bin(bootstrap, "python")), "-m", "pip", "install", "-U", "pip", "uv"], check=True)
        uv = str(uv_bin)
    venv = Path(os.environ.get("REBUTTAL_UV_ENV", "/tmp/rebuttal-qwen35-vllm0191-py311"))
    base_python = os.environ.get("REBUTTAL_BASE_PYTHON", sys.executable)
    py = _venv_bin(venv, "python")
    if not py.exists():
        subprocess.run([uv, "venv", "--seed", "--python", base_python, str(venv)], check=True)
    base = [uv, "pip", "install", "--python", str(py), "--torch-backend=cu128"]
    subprocess.run(base + ["-U", "vllm==0.19.1", "transformers==5.8.0"], check=True)
    subprocess.run(base + ["-e", str(ROOT)], check=True)
    # Project metadata permits a broad vLLM range; re-assert the attested pin.
    subprocess.run(base + ["vllm==0.19.1", "transformers==5.8.0"], check=True)
    env = os.environ.copy()
    env["REBUTTAL_UV_ACTIVE"] = "1"
    env["VIRTUAL_ENV"] = str(venv)
    env["PATH"] = str(venv / "bin") + os.pathsep + env.get("PATH", "")
    os.execve(str(py), [str(py), str(Path(__file__).resolve()), *sys.argv[1:]], env)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def text(cmd: list[str]) -> str:
    try:
        return subprocess.check_output(cmd, cwd=ROOT, text=True, stderr=subprocess.STDOUT).strip()
    except Exception as exc:
        return f"UNAVAILABLE: {exc!r}"


def packages() -> dict[str, str]:
    out = {"python": sys.version, "platform": platform.platform()}
    for pkg in ("ray", "vllm", "transformers", "torch", "datasets", "pandas"):
        try: out[pkg] = importlib.metadata.version(pkg)
        except importlib.metadata.PackageNotFoundError: out[pkg] = "UNAVAILABLE"
    out["nvidia_smi"] = text(["nvidia-smi", "--query-gpu=name,uuid,memory.total,driver_version", "--format=csv,noheader"])
    freeze = text([sys.executable, "-m", "pip", "freeze"])
    out["interpreter"] = sys.executable
    out["pip_freeze_sha256"] = hashlib.sha256(freeze.encode()).hexdigest()
    return out


def atomic_json(path: Path, value: dict) -> None:
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    temp.replace(path)


def sync_to_s3(artifact: Path, run_tag: str) -> dict[str, object]:
    """Best-effort immutable durable copy; credentials never enter manifests."""
    try:
        from src.s3_artifacts import iter_artifact_files, load_s3_config_from_env, put_file, s3_key
        cfg = load_s3_config_from_env(required=False)
        if cfg is None:
            return {"enabled": False}
        uploaded = []
        for path in iter_artifact_files([artifact]):
            rel = path.relative_to(ROOT).as_posix()
            uploaded.append(put_file(cfg, path, s3_key(cfg, run_tag, rel), timeout_s=120))
        return {"enabled": True, "uploaded_files": len(uploaded), "prefix": run_tag}
    except Exception as exc:
        return {"enabled": True, "error": repr(exc)}


def observed_model_revisions() -> list[str]:
    """Return immutable HF snapshot-directory IDs after vLLM resolution."""
    roots = [Path(os.environ.get("HF_HOME", "")), Path(os.environ.get("QWEN_DOWNLOAD_DIR", ""))]
    found: set[str] = set()
    for root in roots:
        if not root or not root.exists():
            continue
        for path in root.glob("**/models--Qwen--Qwen3.5-27B/snapshots/*"):
            if path.is_dir():
                found.add(path.name)
    return sorted(found)


def main() -> int:
    activate_known_runtime()
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=("baseline_enhanced", "structured_enhanced"), required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--max-samples", type=int, default=0)
    ap.add_argument("--run-tag", required=True)
    args = ap.parse_args()
    if args.max_samples < 0 or (args.max_samples and not 5 <= args.max_samples <= 20):
        raise SystemExit("--max-samples must be 0 (full) or 5..20 (smoke)")
    if "/" in args.run_tag or "\\" in args.run_tag or not args.run_tag:
        raise SystemExit("--run-tag must be one simple unique directory name")
    model_revision = os.environ.get("QWEN_MODEL_REVISION", "").strip()
    if not model_revision:
        raise SystemExit("QWEN_MODEL_REVISION is mandatory; refuse an unpinned model")

    code_sha = os.environ.get("REBUTTAL_CODE_SHA") or text(["git", "rev-parse", "HEAD"])
    diff = text(["git", "diff", "--binary"])
    code_diff_hash = os.environ.get("REBUTTAL_CODE_DIFF_SHA256") or hashlib.sha256(diff.encode()).hexdigest()
    source_dataset = ROOT / "datasets/corr2cause/test.csv"
    base = ROOT / "experiments/rebuttal_20260723/seed_robustness" / args.run_tag
    frozen = base / "input" / "corr2cause_test.csv"
    artifact = base / f"{args.arm}_s{args.seed}"
    artifact.mkdir(parents=True, exist_ok=True)
    frozen.parent.mkdir(parents=True, exist_ok=True)
    if frozen.exists() and sha256(frozen) != sha256(source_dataset):
        raise RuntimeError("frozen dataset exists but differs from current source; refuse mixed input")
    if not frozen.exists():
        shutil.copyfile(source_dataset, frozen)
    name = f"{args.arm}_s{args.seed}"
    output = artifact / "output"
    config = {
        "arm": args.arm, "seed": args.seed, "model": "Qwen/Qwen3.5-27B",
        "model_revision": model_revision,
        "dataset": {"source": str(source_dataset), "frozen": str(frozen), "sha256": sha256(frozen), "split": "test", "expected_n": 1162},
        "inference": {"temperature": 0.6, "top_p": 0.95, "top_k": 0, "min_p": 0.0,
                      "max_model_len": 32768, "max_tokens_kg": 16384, "max_tokens_answer": 16384,
                      "batch_size": 16, "gpu_util": 0.88, "tp": 1, "constrained_decoding": True,
                      "vllm_use_v1": os.environ.get("VLLM_USE_V1", "0"),
                      "gdn_prefill_backend": os.environ.get("QWEN_GDN_PREFILL_BACKEND", "")},
        "code": {"sha": code_sha, "dirty_diff_sha256": code_diff_hash},
        "runtime": packages(), "run_tag": args.run_tag, "max_samples": args.max_samples,
    }
    dedup_key = hashlib.sha256(json.dumps(config, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    manifest = artifact / "manifest.json"
    if manifest.exists():
        old = json.loads(manifest.read_text())
        if old.get("dedup_key") != dedup_key:
            raise RuntimeError("dedup-key collision with non-identical manifest")
    started = datetime.now(timezone.utc).isoformat()
    cmd = [sys.executable, "run.py", "--backend", "vllm", "--model", "Qwen/Qwen3.5-27B", "--method", args.arm,
           "--name", name, "--output-dir", str(artifact), "--dataset-path", str(frozen), "--split", "test",
           "--tp", "1", "--gpu-util", "0.88", "--download-dir", os.environ.get("QWEN_DOWNLOAD_DIR", "/tmp/qwen35-hf-cache/vllm-download"),
           "--max-model-len", "32768", "--max-tokens-kg", "16384", "--max-tokens-answer", "16384", "--batch-size", "16",
           "--temperature", "0.6", "--top-p", "0.95", "--seed", str(args.seed), "--trust-remote-code", "--language-model-only"]
    if args.max_samples: cmd += ["--max-samples", str(args.max_samples)]
    payload = {**config, "dedup_key": dedup_key, "command": cmd, "started_utc": started, "status": "RUNNING"}
    atomic_json(manifest, payload)
    s3_tag = f"rebuttal_20260723/seed_robustness/{args.run_tag}"
    payload["initial_s3_sync"] = sync_to_s3(artifact, s3_tag)
    atomic_json(manifest, payload)
    env = os.environ.copy(); env["VLLM_USE_V1"] = "0"; env["PYTHONUNBUFFERED"] = "1"
    # The runner records the resolved immutable snapshot after this first cache
    # population and rejects an observed revision that differs from the request.
    env.pop("HF_HUB_OFFLINE", None)
    log = artifact / "job.log"
    t0 = time.monotonic()
    with log.open("a") as handle:
        handle.write(json.dumps({"start_utc": started, "command": cmd}) + "\n"); handle.flush()
        rc = subprocess.run(cmd, cwd=ROOT, env=env, stdout=handle, stderr=subprocess.STDOUT).returncode
    elapsed = time.monotonic() - t0
    result = artifact / name / "results.json"
    evaluation = artifact / name / "evaluation.json"
    payload.update({"ended_utc": datetime.now(timezone.utc).isoformat(), "returncode": rc, "wall_time_s": elapsed,
                    "throughput_samples_per_s": ((args.max_samples or 1162) / elapsed if elapsed else None),
                    "output": {"results": str(result), "results_sha256": sha256(result) if result.exists() else None,
                               "evaluation": str(evaluation), "evaluation_sha256": sha256(evaluation) if evaluation.exists() else None},
                    "observed_model_snapshot_revisions": observed_model_revisions()})
    model_ok = model_revision in payload["observed_model_snapshot_revisions"]
    payload["status"] = "SUCCEEDED" if rc == 0 and result.exists() and evaluation.exists() and model_ok else "FAILED"
    if not model_ok:
        payload["model_revision_error"] = "requested revision not observed in local snapshot cache"
    atomic_json(manifest, payload)
    payload["final_s3_sync"] = sync_to_s3(artifact, s3_tag)
    atomic_json(manifest, payload)
    print(json.dumps({"manifest": str(manifest), "status": payload["status"], "wall_time_s": elapsed}, sort_keys=True))
    return 0 if payload["status"] == "SUCCEEDED" else (rc or 1)


if __name__ == "__main__":
    raise SystemExit(main())
