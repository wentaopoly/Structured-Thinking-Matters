#!/usr/bin/env bash
# Chain Qwen3.5-9B CLadder pilot runs after the 27B structured pilot finishes.
# Waits for experiments/cladder-pilot-structured/evaluation.json then launches
# 9B baseline and 9B structured sequentially on the same 300-sample pilot IDs.

set -euo pipefail
cd "$(dirname "$0")"

WAIT_FOR="experiments/cladder-pilot-structured/evaluation.json"
IDS_FILE="datasets/cladder/pilot_rung1_ids.json"

echo "[$(date -Is)] waiting for $WAIT_FOR …"
until [ -s "$WAIT_FOR" ]; do
  sleep 30
done
echo "[$(date -Is)] 27B structured pilot done — launching 9B baseline"

.venv/bin/python run.py \
  --backend vllm \
  --model Qwen/Qwen3.5-9B \
  --method baseline_cladder \
  --dataset cladder-rung1 \
  --dataset-path "$IDS_FILE" \
  --name cladder-pilot-9b-baseline \
  --max-tokens-answer 8192 \
  --tp 2 \
  --gpu-util 0.88 \
  --max-model-len 16384 \
  2>&1 | tee experiments/cladder-pilot-9b-baseline.log

echo "[$(date -Is)] 9B baseline done — launching 9B structured"

.venv/bin/python run.py \
  --backend vllm \
  --model Qwen/Qwen3.5-9B \
  --method structured_cladder \
  --dataset cladder-rung1 \
  --dataset-path "$IDS_FILE" \
  --name cladder-pilot-9b-structured \
  --max-tokens-kg 12288 \
  --max-tokens-answer 8192 \
  --tp 2 \
  --gpu-util 0.88 \
  --max-model-len 16384 \
  2>&1 | tee experiments/cladder-pilot-9b-structured.log

echo "[$(date -Is)] 9B structured done — chain complete"
