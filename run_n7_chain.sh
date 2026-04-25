#!/usr/bin/env bash
# Wait for the n=7 baseline to finish, then run the structured arm on the
# same pilot for a clean head-to-head comparison.
set -euo pipefail
cd "$(dirname "$0")"

WAIT_FOR="experiments/corr2cause-n7-9b-baseline/evaluation.json"
echo "[$(date -Is)] waiting for $WAIT_FOR …"
until [ -s "$WAIT_FOR" ]; do
  sleep 30
done
echo "[$(date -Is)] baseline done — launching structured"

.venv/bin/python run.py \
  --backend vllm \
  --model Qwen/Qwen3.5-9B \
  --method structured_enhanced \
  --dataset-path datasets/corr2cause_extended/n7_pilot300.csv \
  --name corr2cause-n7-9b-structured \
  --max-tokens-kg 12288 \
  --max-tokens-answer 8192 \
  --tp 2 \
  --gpu-util 0.88 \
  --max-model-len 16384 \
  2>&1 | tee experiments/corr2cause-n7-9b-structured.log

echo "[$(date -Is)] structured done"
