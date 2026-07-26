"""Ray job entrypoint for one Qwen3.5-27B full-ID seed run."""

from __future__ import annotations

import base64
import contextlib
import fcntl
import gzip
import hashlib
import importlib.metadata
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.s3_artifacts import (
    download_prefix,
    iter_artifact_files,
    load_s3_config_from_env,
    put_file,
    s3_key,
)

MODEL_ID = "Qwen/Qwen3.5-27B"
ATTESTED_MODEL_REVISION = "fc05daec18b0a78c049392ed2e771dde82bdf654"
ATTESTED_FULL_DATASET_SHA256 = (
    "c7bc74205a19627a9c185258d04317a42b5ed9088dce9f98cbdb76f6ce9520be"
)
SOURCE_ATTESTATION_PATHS = (
    "run.py",
    "pyproject.toml",
    "src/config.py",
    "src/pipeline.py",
    "src/prompts.py",
    "src/schema.py",
    "src/evaluate.py",
    "src/s3_artifacts.py",
    "scripts/ray_run_qwen35_full_id_one.py",
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _atomic_write_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    temp.replace(path)


def _load_s3_env_file() -> None:
    """Load only the approved S3 keys from a worker-local mode-0600 file."""
    raw_path = os.environ.get("QWEN_S3_ENV_FILE", "").strip()
    if not raw_path:
        return
    path = Path(raw_path)
    if not path.is_file():
        raise RuntimeError(f"QWEN_S3_ENV_FILE does not exist: {path}")
    allowed = {
        "PROJ_S3_ACCESS_KEY_ID",
        "PROJ_S3_SECRET_ACCESS_KEY",
        "PROJ_S3_ENDPOINT_URL",
        "PROJ_S3_SAVE_PATH",
        "PROJ_S3_REGION",
        "PROJ_S3_VERIFY_SSL",
    }
    for raw_line in path.read_text().splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        key, sep, value = line.partition("=")
        if sep and key.strip() in allowed:
            os.environ.setdefault(key.strip(), value.strip().strip("'\""))


def _source_attestation() -> dict[str, object]:
    files = []
    root_digest = hashlib.sha256()
    for rel in SOURCE_ATTESTATION_PATHS:
        path = ROOT / rel
        file_hash = _sha256(path)
        files.append({"path": rel, "sha256": file_hash, "size_bytes": path.stat().st_size})
        root_digest.update(rel.encode())
        root_digest.update(b"\0")
        root_digest.update(file_hash.encode())
        root_digest.update(b"\n")
    return {"root_sha256": root_digest.hexdigest(), "files": files}


def _resolve_attested_snapshot(download_dir: str, revision: str) -> tuple[Path, dict[str, object]]:
    if revision != ATTESTED_MODEL_REVISION:
        raise RuntimeError(
            f"refusing non-attested model revision {revision!r}; "
            f"expected {ATTESTED_MODEL_REVISION}"
        )
    from huggingface_hub import snapshot_download

    snapshot = Path(
        snapshot_download(
            repo_id=MODEL_ID,
            revision=revision,
            cache_dir=download_dir,
        )
    ).resolve()
    if snapshot.name != revision:
        raise RuntimeError(
            f"resolved snapshot directory {snapshot} does not end in requested revision {revision}"
        )
    critical = {}
    for name in ("config.json", "tokenizer_config.json", "model.safetensors.index.json"):
        path = snapshot / name
        if path.exists():
            critical[name] = {
                "sha256": _sha256(path),
                "size_bytes": path.stat().st_size,
            }
    if "config.json" not in critical:
        raise RuntimeError(f"resolved snapshot lacks config.json: {snapshot}")
    return snapshot, {
        "repo_id": MODEL_ID,
        "requested_revision": revision,
        "resolved_snapshot": str(snapshot),
        "critical_files": critical,
    }


def _run_checked(cmd: list[str], *, env: dict[str, str] | None = None) -> None:
    print(json.dumps({"setup_command": cmd}), flush=True)
    subprocess.run(cmd, cwd=ROOT, env=env, check=True)


def _venv_bin(venv: Path, name: str) -> Path:
    return venv / ("Scripts" if os.name == "nt" else "bin") / name


def _find_or_install_uv() -> str:
    uv = shutil.which("uv")
    if uv:
        return uv

    bootstrap = Path(os.environ.get("QWEN_UV_BOOTSTRAP_DIR", "/tmp/qwen35-uv-bootstrap"))
    uv_bin = _venv_bin(bootstrap, "uv")
    if not uv_bin.exists():
        _run_checked([sys.executable, "-m", "venv", str(bootstrap)])
        python = _venv_bin(bootstrap, "python")
        _run_checked([str(python), "-m", "pip", "install", "-U", "pip", "uv"])
    return str(uv_bin)


@contextlib.contextmanager
def _file_lock(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)


def _maybe_reexec_in_uv_env(
    *,
    target_script: Path | None = None,
    target_args: list[str] | None = None,
) -> None:
    if os.environ.get("QWEN_USE_UV_ENV") != "1":
        return
    if os.environ.get("QWEN_UV_ENV_ACTIVE") == "1":
        return

    env_dir = Path(os.environ.get("QWEN_UV_ENV_DIR", "/tmp/qwen35-full-id-cu128-env"))
    uv = _find_or_install_uv()

    with _file_lock(env_dir.with_name(env_dir.name + ".install.lock")):
        if not _venv_bin(env_dir, "python").exists():
            uv_python = os.environ.get("QWEN_UV_PYTHON", "3.11")
            _run_checked([uv, "venv", "--seed", "--python", uv_python, str(env_dir)])

        venv_python = _venv_bin(env_dir, "python")
        pip_env = os.environ.copy()
        pip_env.setdefault("UV_LINK_MODE", "copy")
        torch_backend = os.environ.get("QWEN_TORCH_BACKEND", "cu128")
        vllm_index = os.environ.get("QWEN_VLLM_INDEX", "")
        vllm_spec = os.environ.get("QWEN_VLLM_SPEC", "vllm==0.11.2")
        install_base = [
            uv,
            "pip",
            "install",
            "--python",
            str(venv_python),
            f"--torch-backend={torch_backend}",
        ]
        vllm_cmd = list(install_base)
        project_cmd = list(install_base)
        if vllm_index:
            vllm_cmd.extend(["--extra-index-url", vllm_index])
            project_cmd.extend(["--extra-index-url", vllm_index])
        _run_checked(vllm_cmd + ["-U", vllm_spec], env=pip_env)
        extra_pip = os.environ.get("QWEN_EXTRA_PIP", "").strip()
        if extra_pip:
            _run_checked(install_base + extra_pip.split(), env=pip_env)
        _run_checked(project_cmd + ["-e", str(ROOT)], env=pip_env)
        # Re-assert the vllm pin: installing the project can otherwise upgrade
        # vllm past the requested spec via transitive constraints (observed
        # vllm 0.19.1 -> 0.24.0, which needs a newer CUDA runtime and crashes
        # with "libcudart.so.13: cannot open shared object file").
        _run_checked(vllm_cmd + [vllm_spec], env=pip_env)
        transformers_spec = os.environ.get(
            "QWEN_TRANSFORMERS_SPEC", "transformers==5.8.0"
        )
        _run_checked(install_base + [transformers_spec], env=pip_env)

    env = os.environ.copy()
    env["QWEN_UV_ENV_ACTIVE"] = "1"
    env["VIRTUAL_ENV"] = str(env_dir)
    env["PATH"] = str(_venv_bin(env_dir, "")) + os.pathsep + env.get("PATH", "")
    script = (target_script or Path(__file__)).resolve()
    argv = list(sys.argv[1:] if target_args is None else target_args)
    os.execve(str(venv_python), [str(venv_python), str(script), *argv], env)


def _print_log_tail(path: Path, lines: int = 160) -> None:
    if not path.exists():
        print(f"No experiment log found at {path}", flush=True)
        return
    content = path.read_text(errors="replace").splitlines()
    print(f"EXPERIMENT_LOG_TAIL_LAST_{lines}_LINES_BEGIN", flush=True)
    print("\n".join(content[-lines:]), flush=True)
    print(f"EXPERIMENT_LOG_TAIL_LAST_{lines}_LINES_END", flush=True)


def _compact_predictions_b64(results_path: Path) -> str:
    payload = json.loads(results_path.read_text())
    compact = {
        "labels": payload["labels"],
        "predictions": payload["predictions"],
        "num_variables": payload.get("num_variables", []),
    }
    raw = json.dumps(compact, separators=(",", ":")).encode()
    return base64.b64encode(gzip.compress(raw)).decode()


class _S3Syncer:
    def __init__(self, *, name: str, out_dir: Path, log_path: Path) -> None:
        self.config = load_s3_config_from_env(required=False)
        self.name = name
        self.out_dir = out_dir
        self.log_path = log_path
        self.interval_s = int(os.environ.get("QWEN_S3_SYNC_INTERVAL", "300"))
        self.timeout_s = int(os.environ.get("QWEN_S3_TIMEOUT", "120"))
        self.strict = os.environ.get("QWEN_S3_STRICT", "0").lower() in ("1", "true", "yes")
        self.restore_enabled = os.environ.get("QWEN_S3_RESTORE", "1").lower() in (
            "1",
            "true",
            "yes",
        )
        self.run_prefix = (
            os.environ.get("QWEN_S3_RUN_PREFIX")
            or os.environ.get("S3_RUN_PREFIX")
            or name
        )
        self._fingerprints: dict[str, tuple[int, int]] = {}
        self.last_error: str | None = None

    @property
    def enabled(self) -> bool:
        return self.config is not None

    def _key_for(self, path: Path) -> str:
        try:
            rel = path.resolve().relative_to(ROOT.resolve())
        except ValueError:
            rel = Path(path.name)
        rel_text = str(rel).replace(os.sep, "/")
        return s3_key(self.config, self.run_prefix, rel_text)  # type: ignore[arg-type]

    def sync(self, *, reason: str) -> dict[str, object]:
        if not self.enabled:
            return {"enabled": False, "reason": reason}

        uploaded: list[dict[str, object]] = []
        skipped = 0
        errors: list[dict[str, str]] = []
        for path in iter_artifact_files([self.out_dir, self.log_path]):
            try:
                stat = path.stat()
                fingerprint = (stat.st_size, stat.st_mtime_ns)
                cache_key = str(path)
                if self._fingerprints.get(cache_key) == fingerprint:
                    skipped += 1
                    continue
                uri = put_file(
                    self.config,  # type: ignore[arg-type]
                    path,
                    self._key_for(path),
                    timeout_s=self.timeout_s,
                )
                self._fingerprints[cache_key] = fingerprint
                uploaded.append(
                    {
                        "path": str(path),
                        "s3_uri": uri,
                        "size_bytes": stat.st_size,
                    }
                )
            except Exception as exc:
                errors.append({"path": str(path), "error": repr(exc)})

        summary: dict[str, object] = {
            "enabled": True,
            "reason": reason,
            "run_prefix": self.run_prefix,
            "uploaded_files": len(uploaded),
            "uploaded_bytes": sum(int(item["size_bytes"]) for item in uploaded),
            "skipped_unchanged": skipped,
            "error_count": len(errors),
            "errors": errors[:5],
            "sample_uploaded": uploaded[:5],
        }
        if errors:
            self.last_error = errors[0]["error"]
        print("S3_SYNC_SUMMARY_BEGIN", flush=True)
        print(json.dumps(summary, indent=2, sort_keys=True), flush=True)
        print("S3_SYNC_SUMMARY_END", flush=True)
        return summary

    def restore(self) -> dict[str, object]:
        if not self.enabled or not self.restore_enabled:
            return {
                "enabled": self.enabled,
                "restore_enabled": self.restore_enabled,
            }
        prefix = s3_key(self.config, self.run_prefix, "experiments", self.name)  # type: ignore[arg-type]
        strip_prefix = s3_key(self.config, self.run_prefix)  # type: ignore[arg-type]
        try:
            summary = download_prefix(
                self.config,  # type: ignore[arg-type]
                prefix=prefix,
                destination=ROOT,
                strip_prefix=strip_prefix,
                timeout_s=self.timeout_s,
            )
            payload: dict[str, object] = {
                "enabled": True,
                "restore_enabled": True,
                "run_prefix": self.run_prefix,
                "prefix": prefix,
                **summary,
            }
        except Exception as exc:
            self.last_error = repr(exc)
            payload = {
                "enabled": True,
                "restore_enabled": True,
                "run_prefix": self.run_prefix,
                "prefix": prefix,
                "error": repr(exc),
            }
        print("S3_RESTORE_SUMMARY_BEGIN", flush=True)
        print(json.dumps(payload, indent=2, sort_keys=True), flush=True)
        print("S3_RESTORE_SUMMARY_END", flush=True)
        return payload


def _print_runtime_versions() -> None:
    info: dict[str, object] = {}
    for package in ("vllm", "transformers", "torch"):
        try:
            info[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            info[package] = "not-installed"
    try:
        import inspect
        from vllm.engine.arg_utils import EngineArgs

        info["engine_args_has_language_model_only"] = (
            "language_model_only" in inspect.signature(EngineArgs).parameters
        )
    except Exception as exc:
        info["engine_args_has_language_model_only"] = f"unknown: {exc!r}"
    print("RUNTIME_VERSION_INFO_BEGIN", flush=True)
    print(json.dumps(info, indent=2, sort_keys=True), flush=True)
    print("RUNTIME_VERSION_INFO_END", flush=True)


def _run_experiment_with_log_stream(
    cmd: list[str],
    *,
    env: dict[str, str],
    log_path: Path,
    s3_syncer: _S3Syncer | None = None,
) -> tuple[int, float]:
    start = time.monotonic()
    interval_s = int(os.environ.get("QWEN_STREAM_LOG_TAIL_INTERVAL", "180"))
    s3_interval_s = s3_syncer.interval_s if s3_syncer and s3_syncer.enabled else 0
    with log_path.open("a") as log:
        proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
        next_tail = start + interval_s
        next_s3_sync = start + s3_interval_s if s3_interval_s > 0 else 0
        while proc.poll() is None:
            time.sleep(5)
            now = time.monotonic()
            if interval_s > 0 and now >= next_tail:
                _print_log_tail(log_path, lines=80)
                next_tail = now + interval_s
            if s3_interval_s > 0 and now >= next_s3_sync:
                s3_syncer.sync(reason="periodic")
                next_s3_sync = now + s3_interval_s
        if s3_syncer and s3_syncer.enabled:
            s3_syncer.sync(reason="process_exit")
        return proc.returncode, time.monotonic() - start


def main() -> int:
    _load_s3_env_file()
    _maybe_reexec_in_uv_env()
    _print_runtime_versions()

    method = os.environ["QWEN_METHOD"]
    seed = os.environ["QWEN_SEED"]
    model_revision = os.environ.get("QWEN_MODEL_REVISION", "").strip()
    if not model_revision:
        raise RuntimeError("QWEN_MODEL_REVISION is mandatory for attested full-ID runs")
    name = os.environ.get("QWEN_EXPERIMENT_NAME", f"qwen35-full-id-{method}-seed{seed}")
    tp = os.environ.get("QWEN_TP", "1")
    gpu_util = os.environ.get("QWEN_GPU_UTIL", "0.88")
    max_model_len = os.environ.get("QWEN_MAX_MODEL_LEN", "32768")
    max_tokens_kg = os.environ.get("QWEN_MAX_TOKENS_KG", "16384")
    max_tokens_answer = os.environ.get("QWEN_MAX_TOKENS_ANSWER", "16384")
    batch_size = os.environ.get("QWEN_BATCH_SIZE", "16")
    max_samples = os.environ.get("QWEN_MAX_SAMPLES", "0")
    dataset_name = os.environ.get("QWEN_DATASET", "causal-nlp/corr2cause")
    dataset_path = os.environ.get("QWEN_DATASET_PATH", "")
    probe_mode = os.environ.get("QWEN_PROBE_MODE", "")
    oracle_cpdag_path = os.environ.get("QWEN_ORACLE_CPDAG_PATH", "")
    no_constrained = os.environ.get("QWEN_NO_CONSTRAINED", "")
    download_dir = os.environ.get("QWEN_DOWNLOAD_DIR", "/tmp/qwen35-hf-cache/vllm-download")

    out = ROOT / "experiments" / name
    log_path = ROOT / "experiments" / f"{name}.ray.log"
    if not dataset_path:
        raise RuntimeError("QWEN_DATASET_PATH is mandatory for attested sharded runs")
    full_dataset = ROOT / "datasets/corr2cause/test.csv"
    expected_full_hash = os.environ.get(
        "QWEN_EXPECTED_FULL_DATASET_SHA256", ATTESTED_FULL_DATASET_SHA256
    )
    actual_full_hash = _sha256(full_dataset)
    if actual_full_hash != expected_full_hash:
        raise RuntimeError(
            f"full dataset hash mismatch: {actual_full_hash} != {expected_full_hash}"
        )
    shard_path = ROOT / dataset_path
    actual_shard_hash = _sha256(shard_path)
    expected_shard_hash = os.environ.get("QWEN_EXPECTED_SHARD_SHA256", "").strip()
    if not expected_shard_hash:
        raise RuntimeError("QWEN_EXPECTED_SHARD_SHA256 is mandatory")
    if actual_shard_hash != expected_shard_hash:
        raise RuntimeError(
            f"shard hash mismatch: {actual_shard_hash} != {expected_shard_hash}"
        )
    snapshot, model_attestation = _resolve_attested_snapshot(download_dir, model_revision)
    runtime_attestation = {
        "campaign": os.environ.get("QWEN_CAMPAIGN", ""),
        "experiment_name": name,
        "method": method,
        "seed": int(seed),
        "dataset": {
            "full_path": str(full_dataset.relative_to(ROOT)),
            "full_sha256": actual_full_hash,
            "shard_path": dataset_path,
            "shard_sha256": actual_shard_hash,
        },
        "model": model_attestation,
        "source": _source_attestation(),
        "inference": {
            "temperature": 0.6,
            "top_p": 0.95,
            "top_k": 0,
            "min_p": 0.0,
            "constrained_decoding": True,
            "max_model_len": int(max_model_len),
            "max_tokens_kg": int(max_tokens_kg),
            "max_tokens_answer": int(max_tokens_answer),
            "batch_size": int(batch_size),
            "tensor_parallel_size": int(tp),
            "gpu_memory_utilization": float(gpu_util),
        },
    }
    _atomic_write_json(out / "attestation.json", runtime_attestation)
    s3_syncer = _S3Syncer(name=name, out_dir=out, log_path=log_path)
    if s3_syncer.enabled:
        s3_syncer.restore()
        if s3_syncer.strict and s3_syncer.last_error:
            print(f"S3 strict mode failed during restore: {s3_syncer.last_error}", flush=True)
            return 1

    env = os.environ.copy()
    env["CUDA_VISIBLE_DEVICES"] = os.environ.get("QWEN_CUDA_VISIBLE_DEVICES", "0")
    env["PYTHONPATH"] = (
        str(ROOT)
        if not env.get("PYTHONPATH")
        else str(ROOT) + os.pathsep + env["PYTHONPATH"]
    )
    env["VLLM_USE_V1"] = os.environ.get("QWEN_VLLM_USE_V1", "0")
    hf_home = os.environ.get("QWEN_HF_HOME", "/tmp/qwen35-hf-cache")
    env.setdefault("HF_HOME", hf_home)
    env.setdefault("TRANSFORMERS_CACHE", str(Path(hf_home) / "transformers"))

    cmd = [
        sys.executable,
        "run.py",
        "--backend",
        "vllm",
        "--model",
        str(snapshot),
        "--model-revision",
        model_revision,
        "--tokenizer-revision",
        model_revision,
        "--method",
        method,
        "--name",
        name,
        "--tp",
        tp,
        "--gpu-util",
        gpu_util,
        "--download-dir",
        download_dir,
        "--max-model-len",
        max_model_len,
        "--max-tokens-kg",
        max_tokens_kg,
        "--max-tokens-answer",
        max_tokens_answer,
        "--batch-size",
        batch_size,
        "--dataset",
        dataset_name,
        "--split",
        "test",
        "--temperature",
        "0.6",
        "--seed",
        seed,
        "--top-p",
        "0.95",
        "--top-k",
        "0",
        "--min-p",
        "0.0",
        "--trust-remote-code",
        "--language-model-only",
    ]
    if dataset_path:
        cmd.extend(["--dataset-path", dataset_path])
    if max_samples and max_samples != "0":
        cmd.extend(["--max-samples", max_samples])
    if probe_mode:
        cmd.extend(["--probe-mode", probe_mode])
    if oracle_cpdag_path:
        cmd.extend(["--oracle-cpdag-path", oracle_cpdag_path])
    if no_constrained and no_constrained not in ("0", "false", "False"):
        cmd.append("--no-constrained")

    log_path.parent.mkdir(parents=True, exist_ok=True)
    print(
        json.dumps(
            {
                "name": name,
                "method": method,
                "seed": seed,
                "cuda_visible_devices": env.get("CUDA_VISIBLE_DEVICES", ""),
                "command": cmd,
                "s3_sync_enabled": s3_syncer.enabled,
                "s3_run_prefix": s3_syncer.run_prefix if s3_syncer.enabled else "",
                "attestation": runtime_attestation,
            },
            indent=2,
        ),
        flush=True,
    )

    proc_returncode, wall_time_s = _run_experiment_with_log_stream(
        cmd,
        env=env,
        log_path=log_path,
        s3_syncer=s3_syncer,
    )

    if proc_returncode != 0:
        print(f"Experiment failed with exit code {proc_returncode}", flush=True)
        print(json.dumps({"wall_time_s": wall_time_s}, indent=2), flush=True)
        _print_log_tail(log_path)
        if s3_syncer.enabled:
            s3_syncer.sync(reason="failure_final")
        if s3_syncer.strict and s3_syncer.last_error:
            print(f"S3 strict mode failed: {s3_syncer.last_error}", flush=True)
        return proc_returncode

    eval_path = out / "evaluation.json"
    metadata_path = out / "metadata.json"
    results_path = out / "results.json"
    if not eval_path.exists() or not results_path.exists():
        print(f"Experiment finished but expected artifacts are missing in {out}", flush=True)
        print(json.dumps({"wall_time_s": wall_time_s}, indent=2), flush=True)
        _print_log_tail(log_path)
        if s3_syncer.enabled:
            s3_syncer.sync(reason="missing_artifacts_final")
        if s3_syncer.strict and s3_syncer.last_error:
            print(f"S3 strict mode failed: {s3_syncer.last_error}", flush=True)
        return 1

    evaluation = json.loads(eval_path.read_text())
    metadata = json.loads(metadata_path.read_text()) if metadata_path.exists() else {}
    n_samples = int(evaluation.get("n_samples") or 0)
    payload = {
        "evaluation": evaluation,
        "metadata": metadata,
        "speed": {
            "wall_time_s": wall_time_s,
            "wall_time_min": wall_time_s / 60,
            "n_samples": n_samples,
            "samples_per_second": (n_samples / wall_time_s) if wall_time_s > 0 else 0,
            "seconds_per_sample": (wall_time_s / n_samples) if n_samples > 0 else 0,
        },
    }
    print("FINAL_EVALUATION_JSON_BEGIN", flush=True)
    print(json.dumps(payload, indent=2, sort_keys=True), flush=True)
    print("FINAL_EVALUATION_JSON_END", flush=True)
    print("FINAL_COMPACT_PREDICTIONS_GZ_B64_BEGIN", flush=True)
    print(_compact_predictions_b64(results_path), flush=True)
    print("FINAL_COMPACT_PREDICTIONS_GZ_B64_END", flush=True)
    if s3_syncer.enabled:
        s3_syncer.sync(reason="success_final")
    if s3_syncer.strict and s3_syncer.last_error:
        print(f"S3 strict mode failed: {s3_syncer.last_error}", flush=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
