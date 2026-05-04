#!/usr/bin/env bash
# Qwen3.5-27B generic two-turn free-text baseline.
#
# Purpose:
#   Control for extra reasoning time and a two-turn interface without
#   explicitly prompting PC algorithm / skeleton / v-structures / CPDAG.
#
# Token/thinking budget alignment:
#   vLLM does not expose a separate Qwen "thinking token" budget; generated
#   <think> content and visible text share max_tokens. We therefore align the
#   same stage-level caps used by the Qwen3.5 main experiments:
#     Turn 1 free-text reasoning max_tokens == MAX_KG
#     Turn 2 final answer max_tokens == MAX_ANS

set -euo pipefail
cd "$(dirname "$0")"

MODEL="${MODEL:-Qwen/Qwen3.5-27B}"
BATCH_SIZE="${BATCH_SIZE:-100}"

MAX_LEN="${MAX_LEN:-32768}"
MAX_KG="${MAX_KG:-16384}"
MAX_ANS="${MAX_ANS:-16384}"
SAMPLING_FIXED="--top-p 0.95"

NAME="${NAME:-qwen35-baseline-two-turn-free-full}"

if [ -s "experiments/${NAME}/evaluation.json" ]; then
  echo "[$(date -Is)] SKIP $NAME (already complete)"
  exit 0
fi

echo "[$(date -Is)] launching $NAME"
.venv/bin/python run.py \
  --backend vllm \
  --model "$MODEL" \
  --method baseline_two_turn_free \
  --name "$NAME" \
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
  2>&1 | tee -a "experiments/${NAME}.log"

echo "[$(date -Is)] finished $NAME"
