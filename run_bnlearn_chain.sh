#!/usr/bin/env bash
# Phase: BNLearn-derived Corr2Cause-style benchmarks.
#
# Waits for the n=7 random scale-up structured run, then runs baseline +
# structured on:
#   - ALARM subgraph (n=7, real BN topology)
#   - ASIA (n=8, full small real DAG)
#
# Both use the same pipeline as Corr2Cause (method=baseline_enhanced /
# structured_enhanced) on local CSVs.
set -euo pipefail
cd "$(dirname "$0")"

WAIT_FOR="experiments/corr2cause-n7-9b-structured/evaluation.json"
echo "[$(date -Is)] bn-chain: waiting for $WAIT_FOR …"
until [ -s "$WAIT_FOR" ]; do
  sleep 30
done
echo "[$(date -Is)] n=7 structured done — beginning BNLearn pilots"

run_exp() {
  local name="$1" method="$2" csv="$3"
  local extra=""
  if [ "$method" = "structured_enhanced" ]; then
    extra="--max-tokens-kg 12288"
  fi
  echo "[$(date -Is)] launching $name"
  .venv/bin/python run.py \
    --backend vllm \
    --model Qwen/Qwen3.5-9B \
    --method "$method" \
    --dataset-path "$csv" \
    --name "$name" \
    $extra \
    --max-tokens-answer 8192 \
    --tp 2 \
    --gpu-util 0.88 \
    --max-model-len 16384 \
    2>&1 | tee "experiments/${name}.log"
  echo "[$(date -Is)] finished $name"
}

run_exp corr2cause-alarm-n7-9b-baseline   baseline_enhanced   datasets/corr2cause_extended/alarm_n7_pilot.csv
run_exp corr2cause-alarm-n7-9b-structured structured_enhanced datasets/corr2cause_extended/alarm_n7_pilot.csv
run_exp corr2cause-asia-9b-baseline       baseline_enhanced   datasets/corr2cause_extended/asia_pilot.csv
run_exp corr2cause-asia-9b-structured     structured_enhanced datasets/corr2cause_extended/asia_pilot.csv

echo "[$(date -Is)] bn-chain complete"
