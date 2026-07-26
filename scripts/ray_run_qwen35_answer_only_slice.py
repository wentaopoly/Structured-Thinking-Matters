"""Ray job entrypoint for Qwen3.5 answer-only shard slices.

This helper intentionally writes to a separate experiment directory.  It reads
KG/analysis checkpoints from an existing shard experiment and generates only
``final_answers/sample_<idx>.txt`` for a configured local-index range.  The
original shard job can keep running without both jobs racing on the same files.
"""

from __future__ import annotations

import base64
import csv
import gzip
import json
import os
import shutil
import subprocess
import sys
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.ray_run_qwen35_full_id_one import (  # noqa: E402
    _S3Syncer,
    _print_log_tail,
    _print_runtime_versions,
)
from src.s3_artifacts import download_prefix, load_s3_config_from_env, s3_key  # noqa: E402


def _compact_predictions_b64(results: dict) -> str:
    raw = json.dumps(results, separators=(",", ":")).encode()
    return base64.b64encode(gzip.compress(raw)).decode()


def _venv_bin(venv: Path, name: str) -> Path:
    return venv / ("Scripts" if os.name == "nt" else "bin") / name


def _run_checked(cmd: list[str], *, env: dict[str, str] | None = None) -> None:
    print(json.dumps({"setup_command": cmd}), flush=True)
    subprocess.run(cmd, cwd=ROOT, env=env, check=True)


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

    env_dir = Path(os.environ.get("QWEN_UV_ENV_DIR", "/tmp/qwen35-full-id-cu128-env"))
    uv = _find_or_install_uv()
    if not _venv_bin(env_dir, "python").exists():
        _run_checked([uv, "venv", "--seed", "--python", sys.executable, str(env_dir)])

    venv_python = _venv_bin(env_dir, "python")
    pip_env = os.environ.copy()
    pip_env.setdefault("UV_LINK_MODE", "copy")
    torch_backend = os.environ.get("QWEN_TORCH_BACKEND", "cu128")
    vllm_index = os.environ.get("QWEN_VLLM_INDEX", "")
    vllm_spec = os.environ.get("QWEN_VLLM_SPEC", "vllm==0.19.1")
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

    env = os.environ.copy()
    env["QWEN_UV_ENV_ACTIVE"] = "1"
    env["VIRTUAL_ENV"] = str(env_dir)
    env["PATH"] = str(_venv_bin(env_dir, "")) + os.pathsep + env.get("PATH", "")
    os.execve(str(venv_python), [str(venv_python), str(Path(__file__).resolve())], env)


def _csv_row_count(path: str) -> int:
    with Path(path).open(newline="") as f:
        return sum(1 for _ in csv.DictReader(f))


def _safe_read_json(path: Path) -> dict[str, Any] | None:
    try:
        text = path.read_text()
        if not text.strip():
            return None
        return json.loads(text)
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def _extract_answer(text: str) -> int:
    import re

    cleaned = re.sub(r"<think>.*?</think>", "", text or "", flags=re.DOTALL)
    cleaned = re.sub(r"^.*?</think>", "", cleaned, flags=re.DOTALL)
    cleaned = re.sub(r"<tool_call>.*?</tool_call>", "", cleaned, flags=re.DOTALL).strip()
    for haystack in (cleaned, text or ""):
        matches = list(re.finditer(r"Answer:\s*(Yes|No)\b", haystack, re.IGNORECASE))
        if matches:
            return 1 if matches[-1].group(1).lower() == "yes" else 0
    last_pos = {"yes": -1, "no": -1}
    for match in re.finditer(r"\b(yes|no)\b", cleaned, re.IGNORECASE):
        last_pos[match.group(1).lower()] = match.start()
    return 1 if last_pos["yes"] > last_pos["no"] else 0


def _restore_source_from_s3(*, source_name: str, source_prefix: str) -> dict[str, object]:
    config = load_s3_config_from_env(required=False)
    if config is None:
        return {"enabled": False}
    timeout_s = int(os.environ.get("QWEN_S3_TIMEOUT", "120"))
    prefix = s3_key(config, source_prefix, "experiments", source_name)
    strip_prefix = s3_key(config, source_prefix)
    try:
        summary = download_prefix(
            config,
            prefix=prefix,
            destination=ROOT,
            strip_prefix=strip_prefix,
            timeout_s=timeout_s,
        )
        payload: dict[str, object] = {
            "enabled": True,
            "source_prefix": source_prefix,
            "source_name": source_name,
            "prefix": prefix,
            **summary,
        }
    except Exception as exc:
        payload = {
            "enabled": True,
            "source_prefix": source_prefix,
            "source_name": source_name,
            "prefix": prefix,
            "error": repr(exc),
        }
    print("SOURCE_S3_RESTORE_SUMMARY_BEGIN", flush=True)
    print(json.dumps(payload, indent=2, sort_keys=True), flush=True)
    print("SOURCE_S3_RESTORE_SUMMARY_END", flush=True)
    return payload


def _count_valid_kg(source_dir: Path, indices: list[int]) -> tuple[int, list[int]]:
    missing: list[int] = []
    kg_dir = source_dir / "kg_generation"
    for idx in indices:
        payload = _safe_read_json(kg_dir / f"sample_{idx}.json")
        if not (payload and payload.get("valid") and payload.get("parsed")):
            missing.append(idx)
    return len(indices) - len(missing), missing


def _wait_for_source_kg(
    *,
    source_dir: Path,
    source_name: str,
    source_prefix: str,
    indices: list[int],
) -> None:
    if os.environ.get("QWEN_WAIT_FOR_SOURCE_KG", "1").lower() not in ("1", "true", "yes"):
        return
    timeout_s = int(os.environ.get("QWEN_SOURCE_KG_WAIT_TIMEOUT", "7200"))
    interval_s = int(os.environ.get("QWEN_SOURCE_KG_WAIT_INTERVAL", "180"))
    min_ready = int(os.environ.get("QWEN_SOURCE_KG_MIN_READY", str(len(indices))))
    min_ready = max(1, min(min_ready, len(indices)))
    deadline = time.monotonic() + timeout_s
    while True:
        _restore_source_from_s3(source_name=source_name, source_prefix=source_prefix)
        ready, missing = _count_valid_kg(source_dir, indices)
        payload = {
            "requested": len(indices),
            "ready": ready,
            "min_ready": min_ready,
            "missing_count": len(missing),
            "missing_sample": missing[:20],
        }
        print("SOURCE_KG_READY_SUMMARY_BEGIN", flush=True)
        print(json.dumps(payload, indent=2, sort_keys=True), flush=True)
        print("SOURCE_KG_READY_SUMMARY_END", flush=True)
        if ready >= min_ready:
            return
        if time.monotonic() >= deadline:
            raise TimeoutError(f"Timed out waiting for source KG: {ready}/{len(indices)} ready")
        time.sleep(interval_s)


def _build_answer_messages(
    *,
    pipeline: object,
    source_dir: Path,
    questions: list[str],
    indices: list[int],
) -> tuple[list[list[dict]], list[int], list[int]]:
    from src.pipeline import (
        SYSTEM_STRUCTURED_V2,
        SYSTEM_STRUCTURED_V2_NEUTRAL,
        SYSTEM_STRUCTURED_V2_PARAPHRASE,
        _drop_analysis_fields,
        _make_turn2_user,
        _scramble_analysis,
        _split_question,
        analysis_to_dot,
        make_tool_result_v2,
        make_tool_result_v2_neutral,
    )

    parsed = [_split_question(q) for q in questions]
    if pipeline.config.neutral_prompt:
        sys_prompt = SYSTEM_STRUCTURED_V2_NEUTRAL
    elif pipeline.config.paraphrase_prompt:
        sys_prompt = SYSTEM_STRUCTURED_V2_PARAPHRASE
    else:
        sys_prompt = SYSTEM_STRUCTURED_V2

    probe_mode = pipeline.config.probe_mode
    drop_fields = pipeline.config.drop_fields
    scramble_mode_map = {
        "scrambled_cpdag": "all",
        "scrambled_skeleton_only": "skeleton_only",
        "scrambled_vstruct_only": "vstruct_only",
        "scrambled_directed_only": "directed_only",
    }

    messages: list[list[dict]] = []
    ready_indices: list[int] = []
    missing_indices: list[int] = []
    kg_dir = source_dir / "kg_generation"
    for idx in indices:
        premise, hypothesis = parsed[idx]
        payload = _safe_read_json(kg_dir / f"sample_{idx}.json")
        kg = payload["parsed"] if (payload and payload.get("valid")) else None
        if kg:
            ready_indices.append(idx)
            kg_for_turn2 = kg
            if probe_mode in scramble_mode_map:
                kg_for_turn2 = _scramble_analysis(
                    kg_for_turn2,
                    seed=idx,
                    mode=scramble_mode_map[probe_mode],
                )
            if drop_fields:
                kg_for_turn2 = _drop_analysis_fields(kg_for_turn2, drop_fields)
            dot = analysis_to_dot(kg_for_turn2)
            tool_content = (
                make_tool_result_v2_neutral(kg_for_turn2, dot)
                if pipeline.config.neutral_prompt
                else make_tool_result_v2(kg_for_turn2, dot)
            )
            tc_id = f"call{idx:05d}"
            messages.append(
                [
                    {"role": "system", "content": sys_prompt},
                    {
                        "role": "user",
                        "content": _make_turn2_user(premise, hypothesis, probe_mode),
                    },
                    {
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [
                            {
                                "id": tc_id,
                                "type": "function",
                                "function": {
                                    "name": "CausalAnalysis",
                                    "arguments": json.dumps(kg_for_turn2),
                                },
                            }
                        ],
                    },
                    {
                        "role": "tool",
                        "name": "CausalAnalysis",
                        "tool_call_id": tc_id,
                        "content": tool_content,
                    },
                ]
            )
        else:
            missing_indices.append(idx)
    return messages, ready_indices, missing_indices


def main() -> int:
    _maybe_reexec_in_uv_env()
    _print_runtime_versions()

    from src.config import ExperimentConfig, ModelConfig
    from src.pipeline import Pipeline

    name = os.environ["QWEN_EXPERIMENT_NAME"]
    source_name = os.environ["QWEN_SOURCE_EXPERIMENT_NAME"]
    source_prefix = os.environ.get("QWEN_SOURCE_S3_RUN_PREFIX", source_name)
    dataset_path = os.environ["QWEN_DATASET_PATH"]
    seed = int(os.environ.get("QWEN_SEED", "52"))
    slice_start = int(os.environ.get("QWEN_SLICE_START", "0"))
    slice_end = int(os.environ.get("QWEN_SLICE_END", "0"))
    if slice_end <= slice_start:
        raise ValueError("QWEN_SLICE_END must be greater than QWEN_SLICE_START")

    out = ROOT / "experiments" / name
    source_dir = ROOT / "experiments" / source_name
    log_path = ROOT / "experiments" / f"{name}.ray.log"
    out.mkdir(parents=True, exist_ok=True)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    row_count = _csv_row_count(dataset_path)
    requested_indices = list(range(max(0, slice_start), min(slice_end, row_count)))
    _wait_for_source_kg(
        source_dir=source_dir,
        source_name=source_name,
        source_prefix=source_prefix,
        indices=requested_indices,
    )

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
    os.environ.update(env)

    model_cfg = ModelConfig(
        model_id="Qwen/Qwen3.5-27B",
        tensor_parallel_size=int(os.environ.get("QWEN_TP", "1")),
        gpu_memory_utilization=float(os.environ.get("QWEN_GPU_UTIL", "0.88")),
        max_model_len=int(os.environ.get("QWEN_MAX_MODEL_LEN", "32768")),
        download_dir=os.environ.get("QWEN_DOWNLOAD_DIR", "/tmp/qwen35-hf-cache/vllm-download"),
        temperature=float(os.environ.get("QWEN_TEMPERATURE", "0.6")),
        top_p=float(os.environ.get("QWEN_TOP_P", "0.95")),
        top_k=int(os.environ.get("QWEN_TOP_K", "0")),
        min_p=float(os.environ.get("QWEN_MIN_P", "0.0")),
        trust_remote_code=True,
        language_model_only=True,
    )
    config = ExperimentConfig(
        model=model_cfg,
        dataset_name=os.environ.get("QWEN_DATASET", "causal-nlp/corr2cause"),
        dataset_path=dataset_path,
        method="structured_enhanced",
        split="test",
        output_dir=str(ROOT / "experiments"),
        name=name,
        max_tokens_kg=int(os.environ.get("QWEN_MAX_TOKENS_KG", "16384")),
        max_tokens_answer=int(os.environ.get("QWEN_MAX_TOKENS_ANSWER", "16384")),
        batch_size=int(os.environ.get("QWEN_BATCH_SIZE", "16")),
        seed=seed,
    )

    s3_syncer = _S3Syncer(name=name, out_dir=out, log_path=log_path)
    print(
        json.dumps(
            {
                "name": name,
                "source_name": source_name,
                "source_prefix": source_prefix,
                "dataset_path": dataset_path,
                "slice_start": slice_start,
                "slice_end": slice_end,
                "s3_sync_enabled": s3_syncer.enabled,
            },
            indent=2,
            sort_keys=True,
        ),
        flush=True,
    )

    start_time = time.monotonic()
    with log_path.open("a") as log:
        old_stdout, old_stderr = sys.stdout, sys.stderr
        sys.stdout = sys.stderr = log
        try:
            pipeline = Pipeline(config)
            df = pipeline.load_data()
            questions = df["question"].tolist()
            labels = df["label"].tolist()
            num_variables = df["num_variables"].tolist()
            max_idx = len(questions)
            indices = list(range(max(0, slice_start), min(slice_end, max_idx)))
            requested_indices = list(range(max(0, slice_start), min(slice_end, max_idx)))
            messages, indices, missing_indices = _build_answer_messages(
                pipeline=pipeline,
                source_dir=source_dir,
                questions=questions,
                indices=requested_indices,
            )
            print(
                json.dumps(
                    {
                        "answer_only_indices": [indices[0], indices[-1]] if indices else [],
                        "answer_only_count": len(indices),
                        "missing_kg_count": len(missing_indices),
                        "missing_kg_sample": missing_indices[:20],
                        "requested_count": len(requested_indices),
                    },
                    indent=2,
                    sort_keys=True,
                ),
                flush=True,
            )
            if not indices:
                raise RuntimeError("No valid KG checkpoints found for requested slice")
            raw_map = pipeline._batched_chat_with_checkpoint(
                messages,
                indices=indices,
                params=pipeline._make_params(config.max_tokens_answer),
                output_dir=out / "final_answers",
            )
            predictions = [_extract_answer(raw_map[i]) for i in indices]
            results = {
                "source_name": source_name,
                "source_prefix": source_prefix,
                "dataset_path": dataset_path,
                "indices": indices,
                "labels": [int(labels[i]) for i in indices],
                "predictions": predictions,
                "num_variables": [int(num_variables[i]) for i in indices],
                "metadata": {
                    "backend": "vllm",
                    "model": asdict(config.model),
                    "method": "structured_enhanced_answer_only",
                    "seed": seed,
                    "batch_size": pipeline.BATCH_SIZE,
                    "max_tokens_answer": config.max_tokens_answer,
                },
            }
            (out / "results.json").write_text(json.dumps(results, indent=2))
        finally:
            sys.stdout = old_stdout
            sys.stderr = old_stderr

    if s3_syncer.enabled:
        s3_syncer.sync(reason="answer_only_success")
    wall_time_s = time.monotonic() - start_time
    payload = {
        "name": name,
        "source_name": source_name,
        "slice_start": slice_start,
        "slice_end": slice_end,
        "wall_time_s": wall_time_s,
    }
    print("ANSWER_ONLY_RESULT_JSON_BEGIN", flush=True)
    print(json.dumps(payload, indent=2, sort_keys=True), flush=True)
    print("ANSWER_ONLY_RESULT_JSON_END", flush=True)
    print("ANSWER_ONLY_COMPACT_PREDICTIONS_GZ_B64_BEGIN", flush=True)
    print(_compact_predictions_b64(json.loads((out / "results.json").read_text())), flush=True)
    print("ANSWER_ONLY_COMPACT_PREDICTIONS_GZ_B64_END", flush=True)
    _print_log_tail(log_path, lines=120)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
