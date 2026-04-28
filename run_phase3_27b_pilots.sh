#!/usr/bin/env bash
# Phase 3 — 27B structured runs on the three "second-dataset" pilots only.
# Drops Phase A-bis (NovoGraphs) and Phase B/C multi-seed.
# Sequential (tp=2 occupies both GPUs). Resume-safe via per-sample checkpoints.

set -euo pipefail
cd "$(dirname "$0")"

run_exp() {
  local name="$1" model="$2" method="$3" extra="${4:-}"
  if [ -s "experiments/${name}/evaluation.json" ]; then
    echo "[$(date -Is)] SKIP $name (already complete)"
    return
  fi
  echo "[$(date -Is)] launching $name"
  # shellcheck disable=SC2086
  .venv/bin/python run.py \
    --backend vllm \
    --model "$model" \
    --method "$method" \
    --name "$name" \
    --max-tokens-answer 8192 \
    --tp 2 \
    --gpu-util 0.88 \
    --max-model-len 32768 \
    $extra \
    2>&1 | tee "experiments/${name}.log"
  echo "[$(date -Is)] finished $name"
}

run_exp corr2cause-n7-27b-structured     Qwen/Qwen3.5-27B structured_enhanced \
        "--dataset-path datasets/corr2cause_extended/n7_pilot300.csv --max-tokens-kg 20480"

run_exp corr2cause-alarm-n7-27b-structured     Qwen/Qwen3.5-27B structured_enhanced \
        "--dataset-path datasets/corr2cause_extended/alarm_n7_pilot.csv --max-tokens-kg 20480"

run_exp corr2cause-asia-27b-structured     Qwen/Qwen3.5-27B structured_enhanced \
        "--dataset-path datasets/corr2cause_extended/asia_pilot_full.csv --max-tokens-kg 20480"

echo "[$(date -Is)] all three 27B pilot structured runs done"
