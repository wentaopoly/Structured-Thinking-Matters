"""Ray job entrypoint for qwen35-baseline-two-turn-free-full.

This script is meant to be launched with Ray Jobs using
``--entrypoint-num-gpus 2``.  It runs the existing vLLM experiment and prints
only the final evaluation payload on success; per-sample reasoning/checkpoint
files remain inside the Ray job working directory.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _run_checked(cmd: list[str], *, env: dict[str, str] | None = None) -> None:
    print(json.dumps({"setup_command": cmd}), flush=True)
    subprocess.run(cmd, cwd=ROOT, env=env, check=True)


def _venv_bin(venv: Path, name: str) -> Path:
    return venv / ("Scripts" if os.name == "nt" else "bin") / name


def _safe_symlink(src: Path, dst: Path) -> None:
    if dst.exists() or dst.is_symlink():
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    os.symlink(src, dst)


def _venv_purelib(venv_python: Path) -> Path:
    out = subprocess.check_output(
        [
            str(venv_python),
            "-c",
            "import sysconfig; print(sysconfig.get_path('purelib'))",
        ],
        text=True,
    )
    return Path(out.strip())


def _patch_cuda_home(venv_python: Path, env_dir: Path, env: dict[str, str]) -> None:
    purelib = _venv_purelib(venv_python)
    cuda_root = Path(os.environ.get("QWEN_CUDA_HOME_DIR", "/tmp/qwen35-cuda129-root"))
    runtime_include = purelib / "nvidia" / "cuda_runtime" / "include"
    runtime_lib = purelib / "nvidia" / "cuda_runtime" / "lib"
    cccl_include = purelib / "nvidia" / "cuda_cccl" / "include"
    system_nvcc = Path("/usr/local/cuda/bin/nvcc")
    if not runtime_include.exists() or not cccl_include.exists() or not system_nvcc.exists():
        raise SystemExit(
            "Cannot patch CUDA_HOME: missing CUDA runtime headers, CCCL headers, "
            "or /usr/local/cuda/bin/nvcc"
        )

    _safe_symlink(system_nvcc, cuda_root / "bin" / "nvcc")
    if runtime_lib.exists():
        _safe_symlink(runtime_lib, cuda_root / "lib64")
    include_dir = cuda_root / "include"
    include_dir.mkdir(parents=True, exist_ok=True)
    for src in runtime_include.iterdir():
        _safe_symlink(src, include_dir / src.name)
    _safe_symlink(cccl_include, include_dir / "cccl")

    env["CUDA_HOME"] = str(cuda_root)
    env["CUDA_PATH"] = str(cuda_root)
    env["PATH"] = str(cuda_root / "bin") + os.pathsep + env.get("PATH", "")
    env["CPLUS_INCLUDE_PATH"] = (
        str(cccl_include)
        if not env.get("CPLUS_INCLUDE_PATH")
        else str(cccl_include) + os.pathsep + env["CPLUS_INCLUDE_PATH"]
    )
    env["C_INCLUDE_PATH"] = (
        str(cccl_include)
        if not env.get("C_INCLUDE_PATH")
        else str(cccl_include) + os.pathsep + env["C_INCLUDE_PATH"]
    )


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


def _maybe_reexec_in_uv_env() -> None:
    if os.environ.get("QWEN_USE_UV_ENV") != "1":
        return
    if os.environ.get("QWEN_UV_ENV_ACTIVE") == "1":
        return

    env_dir = Path(os.environ.get("QWEN_UV_ENV_DIR", "/tmp/qwen35-vllm-nightly-env"))
    uv = _find_or_install_uv()

    if not _venv_bin(env_dir, "python").exists():
        _run_checked([uv, "venv", "--seed", "--python", sys.executable, str(env_dir)])

    venv_python = _venv_bin(env_dir, "python")
    pip_env = os.environ.copy()
    pip_env.setdefault("UV_LINK_MODE", "copy")
    torch_backend = os.environ.get("QWEN_TORCH_BACKEND", "auto")
    vllm_index = os.environ.get("QWEN_VLLM_INDEX", "https://wheels.vllm.ai/nightly")
    vllm_spec = os.environ.get("QWEN_VLLM_SPEC", "vllm")
    vllm_install_cmd = [
        uv,
        "pip",
        "install",
        "--python",
        str(venv_python),
        f"--torch-backend={torch_backend}",
    ]
    project_install_cmd = list(vllm_install_cmd)
    if vllm_index:
        vllm_install_cmd.extend(["--extra-index-url", vllm_index])
        project_install_cmd.extend(["--extra-index-url", vllm_index])

    # Qwen3.5 support is newer than petko's baked-in vLLM 0.9.1. Use the
    # nightly wheel index in this per-job environment instead of mutating the
    # cluster image.
    _run_checked(vllm_install_cmd + ["-U", vllm_spec], env=pip_env)
    _run_checked(project_install_cmd + ["-e", str(ROOT)], env=pip_env)
    if os.environ.get("QWEN_PATCH_CUDA_HOME") == "1":
        _run_checked(
            [
                uv,
                "pip",
                "install",
                "--python",
                str(venv_python),
                "nvidia-cuda-nvcc-cu12==12.9.86",
                "nvidia-cuda-cccl-cu12==12.9.27",
            ],
            env=pip_env,
        )

    env = os.environ.copy()
    env["QWEN_UV_ENV_ACTIVE"] = "1"
    env["VIRTUAL_ENV"] = str(env_dir)
    env["PATH"] = str(_venv_bin(env_dir, "")) + os.pathsep + env.get("PATH", "")
    if os.environ.get("QWEN_PATCH_CUDA_HOME") == "1":
        _patch_cuda_home(venv_python, env_dir, env)
    os.execve(str(venv_python), [str(venv_python), str(Path(__file__).resolve())], env)


def _print_log_tail(path: Path, lines: int = 160) -> None:
    if not path.exists():
        print(f"No experiment log found at {path}", flush=True)
        return
    content = path.read_text(errors="replace").splitlines()
    print(f"EXPERIMENT_LOG_TAIL_LAST_{lines}_LINES_BEGIN", flush=True)
    print("\n".join(content[-lines:]), flush=True)
    print(f"EXPERIMENT_LOG_TAIL_LAST_{lines}_LINES_END", flush=True)


def _ensure_imports() -> None:
    # See the corresponding patch in src.pipeline. This keeps the preflight
    # import check from failing before the subprocess can start.
    try:
        from transformers.models.auto.configuration_auto import AutoConfig

        register = AutoConfig.register

        def safe_register(model_type, config, exist_ok=False):
            if model_type == "aimv2":
                exist_ok = True
            return register(model_type, config, exist_ok=exist_ok)

        AutoConfig.register = safe_register
    except Exception:
        pass

    missing = []
    for module in ("vllm", "datasets", "pandas", "sklearn", "pydantic"):
        try:
            __import__(module)
        except ImportError:
            missing.append(module)
    if missing:
        raise SystemExit(
            "Missing required Python modules in the Ray image: "
            + ", ".join(missing)
            + ". Install the project dependencies in the image or runtime env."
        )


def main() -> int:
    _maybe_reexec_in_uv_env()
    _ensure_imports()

    name = os.environ.get("QWEN_EXPERIMENT_NAME", "qwen35-baseline-two-turn-free-full")
    out = ROOT / "experiments" / name
    log_path = ROOT / "experiments" / f"{name}.ray.log"
    max_samples = os.environ.get("QWEN_MAX_SAMPLES", "0")

    env = os.environ.copy()
    tp = os.environ.get("QWEN_TP", "2")
    gpu_util = os.environ.get("QWEN_GPU_UTIL", "0.88")
    max_model_len = os.environ.get("QWEN_MAX_MODEL_LEN", "32768")
    max_tokens_kg = os.environ.get("QWEN_MAX_TOKENS_KG", "16384")
    max_tokens_answer = os.environ.get("QWEN_MAX_TOKENS_ANSWER", "16384")
    batch_size = os.environ.get("QWEN_BATCH_SIZE", "100")
    # Ray's runtime_env on this cluster can leave CUDA_VISIBLE_DEVICES empty
    # even when the entrypoint is placed on a GPU worker. Keep the default
    # aligned with tensor parallelism, while allowing per-cluster overrides.
    default_visible_devices = "0,1" if int(tp) > 1 else "0"
    env["CUDA_VISIBLE_DEVICES"] = os.environ.get(
        "QWEN_CUDA_VISIBLE_DEVICES",
        default_visible_devices,
    )
    env["PYTHONPATH"] = (
        str(ROOT)
        if not env.get("PYTHONPATH")
        else str(ROOT) + os.pathsep + env["PYTHONPATH"]
    )
    env["VLLM_USE_V1"] = os.environ.get("QWEN_VLLM_USE_V1", "0")
    env.setdefault("HF_HOME", str(ROOT / ".hf-cache"))
    env.setdefault("TRANSFORMERS_CACHE", str(ROOT / ".hf-cache" / "transformers"))

    cmd = [
        sys.executable,
        "run.py",
        "--backend",
        "vllm",
        "--model",
        "Qwen/Qwen3.5-27B",
        "--method",
        "baseline_two_turn_free",
        "--name",
        name,
        "--tp",
        tp,
        "--gpu-util",
        gpu_util,
        "--max-model-len",
        max_model_len,
        "--max-tokens-kg",
        max_tokens_kg,
        "--max-tokens-answer",
        max_tokens_answer,
        "--batch-size",
        batch_size,
        "--dataset",
        "causal-nlp/corr2cause",
        "--split",
        "test",
        "--temperature",
        "0.6",
        "--seed",
        "42",
        "--top-p",
        "0.95",
        "--trust-remote-code",
    ]
    if os.environ.get("QWEN_LANGUAGE_MODEL_ONLY", "1") == "1":
        cmd.append("--language-model-only")
    if max_samples and max_samples != "0":
        cmd.extend(["--max-samples", max_samples])

    log_path.parent.mkdir(parents=True, exist_ok=True)
    print(
        json.dumps(
            {
                "name": name,
                "cuda_visible_devices": env.get("CUDA_VISIBLE_DEVICES", ""),
                "command": cmd,
            },
            indent=2,
        ),
        flush=True,
    )

    start = time.monotonic()
    with log_path.open("a") as log:
        proc = subprocess.run(cmd, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
    wall_time_s = time.monotonic() - start

    if proc.returncode != 0:
        print(f"Experiment failed with exit code {proc.returncode}", flush=True)
        print(
            json.dumps({"wall_time_s": wall_time_s}, indent=2, sort_keys=True),
            flush=True,
        )
        _print_log_tail(log_path)
        return proc.returncode

    eval_path = out / "evaluation.json"
    metadata_path = out / "metadata.json"
    if not eval_path.exists():
        print(f"Experiment finished but {eval_path} was not created", flush=True)
        print(
            json.dumps({"wall_time_s": wall_time_s}, indent=2, sort_keys=True),
            flush=True,
        )
        _print_log_tail(log_path)
        return 1

    evaluation = json.loads(eval_path.read_text())
    n_samples = int(evaluation.get("n_samples") or 0)
    speed = {
        "wall_time_s": wall_time_s,
        "wall_time_min": wall_time_s / 60,
        "n_samples": n_samples,
        "samples_per_second": (n_samples / wall_time_s) if wall_time_s > 0 else 0,
        "seconds_per_sample": (wall_time_s / n_samples) if n_samples > 0 else 0,
    }
    payload = {
        "evaluation": evaluation,
        "metadata": json.loads(metadata_path.read_text()) if metadata_path.exists() else {},
        "speed": speed,
    }
    print("FINAL_EVALUATION_JSON_BEGIN", flush=True)
    print(json.dumps(payload, indent=2, sort_keys=True), flush=True)
    print("FINAL_EVALUATION_JSON_END", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
