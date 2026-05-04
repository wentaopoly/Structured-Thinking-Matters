#!/usr/bin/env bash
# Smoke ONLY — verify Qwen3.6 no-truncation at higher budgets.
#   max_model_len=98304 (1.5x previous 65536 to fit 49K KG + 24K answer)
#   max_tokens_kg=49152 (1.5x previous 32768; addresses 4/30 Turn-1 truncation)
#   max_tokens_answer=24576 (3x previous 8192 for structured / matches baseline)
#
# Both methods get 24576 single-turn-output budget, fully eliminating Turn-2
# truncation; structured KG also bumped to handle high-complexity cases.

set -euo pipefail
cd "$(dirname "$0")"

MODEL=Qwen/Qwen3.6-27B
DS_SUB=datasets/corr2cause/corr2cause_n6_balanced200.csv
SEED=42
SAMPLING_FIXED="--top-p 0.95 --top-k 20 --min-p 0.0"

run_exp() {
  local name="$1" method="$2" extra="${3:-}"
  if [ -s "experiments/${name}/evaluation.json" ]; then
    echo "[$(date -Is)] SKIP $name (already complete)"
    return
  fi
  echo "[$(date -Is)] launching $name"
  # shellcheck disable=SC2086
  .venv/bin/python run.py \
    --backend vllm \
    --model "$MODEL" \
    --method "$method" \
    --name "$name" \
    --tp 2 \
    --gpu-util 0.88 \
    --max-model-len 98304 \
    --seed "$SEED" \
    $SAMPLING_FIXED \
    $extra \
    2>&1 | tee -a "experiments/${name}.log"
  echo "[$(date -Is)] finished $name"
}

# Use NEW names so previous smoke results stay archived for comparison.
run_exp qwen36-smoke-baseline-n6-mt24k baseline_enhanced \
        "--dataset-path $DS_SUB --max-samples 30 --temperature 0.6 --max-tokens-answer 24576"
run_exp qwen36-smoke-structured-n6-mt49k-24k structured_enhanced \
        "--dataset-path $DS_SUB --max-samples 30 --temperature 0.6 --max-tokens-kg 49152 --max-tokens-answer 24576"

echo "[$(date -Is)] smoke-only run complete; truncation diagnostics next"
