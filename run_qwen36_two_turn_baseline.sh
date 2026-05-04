#!/usr/bin/env bash
# Qwen3.6-27B direct-baseline controls for the structured-thinking claim.
#
# Runs:
#   1) qwen36-baseline-two-turn-full
#      No-tool two-turn baseline: Turn 1 free-form causal analysis, Turn 2
#      final Yes/No answer. Token budgets are aligned with structured:
#        Turn 1 max_tokens == MAX_KG
#        Turn 2 max_tokens == MAX_ANS
#
#   2) qwen36-baseline-struct-prompt-full
#      Single-turn direct baseline with the same PC-algorithm prompt used by
#      structured_v2. This controls instruction content.
#
# Defaults mirror run_qwen36_aligned.sh.

set -euo pipefail
cd "$(dirname "$0")"

MODEL="${MODEL:-Qwen/Qwen3.6-27B}"
BATCH_SIZE="${BATCH_SIZE:-100}"
RUN_STRUCT_PROMPT="${RUN_STRUCT_PROMPT:-1}"
RUN_TWO_TURN="${RUN_TWO_TURN:-1}"

MAX_LEN="${MAX_LEN:-32768}"
MAX_KG="${MAX_KG:-16384}"
MAX_ANS="${MAX_ANS:-16384}"
SAMPLING_FIXED="--top-p 0.95"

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
    --max-model-len "$MAX_LEN" \
    --max-tokens-kg "$MAX_KG" \
    --max-tokens-answer "$MAX_ANS" \
    --batch-size "$BATCH_SIZE" \
    --dataset causal-nlp/corr2cause \
    --split test \
    --temperature 0.6 \
    --seed 42 \
    $SAMPLING_FIXED \
    $extra \
    2>&1 | tee -a "experiments/${name}.log"
  echo "[$(date -Is)] finished $name"
}

if [ "$RUN_TWO_TURN" = "1" ]; then
  run_exp qwen36-baseline-two-turn-full baseline_two_turn
fi

if [ "$RUN_STRUCT_PROMPT" = "1" ]; then
  run_exp qwen36-baseline-struct-prompt-full baseline_enhanced \
    "--baseline-prompt-variant struct"
fi

echo "[$(date -Is)] qwen3.6 two-turn baseline controls complete"
