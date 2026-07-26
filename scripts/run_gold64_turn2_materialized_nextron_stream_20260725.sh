#!/usr/bin/env bash
set -euo pipefail

SOURCE_ROOT="${SOURCE_ROOT_OVERRIDE:-/home/nextron/wentao/rebuttal_runs/gold64_nextron_tp2_20260725/source}"
PYTHON_BIN=/home/nextron/wentao/Structured-Thinking-Matters/.venv/bin/python
VOLATILE_ROOT="$(mktemp -d /dev/shm/rebuttal-gold64-turn2-repair.XXXXXX)"
MODEL_REVISION=fc05daec18b0a78c049392ed2e771dde82bdf654
CONFIG_SNAPSHOT="/home/nextron/.cache/huggingface/hub/models--Qwen--Qwen3.5-27B/snapshots/$MODEL_REVISION"
WEIGHT_SNAPSHOT="/home/nextron/wentao/hf_models/models--Qwen--Qwen3.5-27B/snapshots/$MODEL_REVISION"
MODEL_SNAPSHOT="$VOLATILE_ROOT/Qwen--Qwen3.5-27B--$MODEL_REVISION"
VOLATILE_HF_CACHE="$VOLATILE_ROOT/hf-cache"
SOURCE_RESULTS="$SOURCE_ROOT/experiments/rebuttal_20260725/gold_decomposition/nextron_tp2_full64/output/full64/results.json"
SOURCE_PLAN="$SOURCE_ROOT/experiments/rebuttal_20260725/gold_decomposition/nextron_tp2_full64/output/full64/frozen_plan.json"
EXPECTED_SOURCE_SHA256=bf19955a9b64f4900b28ae6cb24aa6ac44146ee60b3a64f3e794fcde6437be09

mkdir -p \
  "$VOLATILE_ROOT/output" \
  "$VOLATILE_ROOT/tmp" \
  "$VOLATILE_HF_CACHE" \
  "$MODEL_SNAPSHOT"
for source_file in "$CONFIG_SNAPSHOT"/* "$WEIGHT_SNAPSHOT"/*; do
  ln -s "$(readlink -f "$source_file")" "$MODEL_SNAPSHOT/$(basename "$source_file")"
done
cd "$SOURCE_ROOT"

echo "volatile_root=$VOLATILE_ROOT" >&2
echo "started_utc=$(date -u -Iseconds)" >&2

env \
  CUDA_VISIBLE_DEVICES=0,1 \
  REBUTTAL_UV_ENV=/home/nextron/wentao/Structured-Thinking-Matters/.venv \
  HF_HOME="$VOLATILE_ROOT/hf-home" \
  HF_HUB_CACHE="$VOLATILE_HF_CACHE" \
  HUGGINGFACE_HUB_CACHE="$VOLATILE_HF_CACHE" \
  QWEN_DOWNLOAD_DIR=/home/nextron/wentao/hf_models \
  HF_HUB_OFFLINE=1 \
  TRANSFORMERS_OFFLINE=1 \
  VLLM_USE_V1=0 \
  PYTHONDONTWRITEBYTECODE=1 \
  TMPDIR="$VOLATILE_ROOT/tmp" \
  XDG_CACHE_HOME="$VOLATILE_ROOT/cache" \
  VLLM_CACHE_ROOT="$VOLATILE_ROOT/vllm-cache" \
  TORCHINDUCTOR_CACHE_DIR="$VOLATILE_ROOT/torchinductor" \
  TRITON_CACHE_DIR="$VOLATILE_ROOT/triton" \
  "$PYTHON_BIN" scripts/ray_gold_cpdag_turn2_materialized_20260725.py \
    --out "$VOLATILE_ROOT/output/turn2_materialized64" \
    --source-results "$SOURCE_RESULTS" \
    --source-plan "$SOURCE_PLAN" \
    --expected-source-sha256 "$EXPECTED_SOURCE_SHA256" \
    --model-revision "$MODEL_REVISION" \
    --model-path "$MODEL_SNAPSHOT" \
    --seed 42 \
    --batch-size 4 \
    --tp 2 \
    > "$VOLATILE_ROOT/runner.log" 2>&1 &
runner_pid=$!

echo "runner_pid=$runner_pid" >&2
while kill -0 "$runner_pid" 2>/dev/null; do
  sleep 30
  output_files=$(find "$VOLATILE_ROOT/output" -type f 2>/dev/null | wc -l | tr -d ' ')
  log_bytes=$(wc -c < "$VOLATILE_ROOT/runner.log" | tr -d ' ')
  echo "heartbeat_utc=$(date -u -Iseconds) output_files=$output_files log_bytes=$log_bytes" >&2
done

set +e
wait "$runner_pid"
runner_exit=$?
set -e
printf '%s\n' "$runner_exit" > "$VOLATILE_ROOT/runner_exit_code.txt"
echo "runner_exit=$runner_exit finished_utc=$(date -u -Iseconds)" >&2

tar -C "$VOLATILE_ROOT" -cf - output runner.log runner_exit_code.txt
exit "$runner_exit"
