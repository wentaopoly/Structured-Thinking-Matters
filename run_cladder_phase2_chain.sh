#!/usr/bin/env bash
# Phase 2 overnight chain.
#
# Waits for Phase 1 (9B balanced pilot, cladder-pilot-9b-structured) to finish,
# then:
#   (a) Runs 9B baseline + structured on CLadder anticommonsense rung-1
#       (300-sample pilot) — the variant where world-knowledge cannot
#       substitute for structural reasoning.
#   (b) Launches 9B full rung-1 (3,160 samples) baseline + structured on
#       balanced — the main-table numbers.
#
# Everything resumes cleanly on kill thanks to atomic writes + per-sample
# checkpoint files.

set -euo pipefail
cd "$(dirname "$0")"

WAIT_FOR="experiments/cladder-pilot-9b-structured/evaluation.json"
BAL_IDS="datasets/cladder/pilot_rung1_ids.json"
ANTI_IDS="datasets/cladder/pilot_rung1_anticomm_ids.json"

echo "[$(date -Is)] phase2: waiting for $WAIT_FOR …"
until [ -s "$WAIT_FOR" ]; do
  sleep 30
done
echo "[$(date -Is)] phase1 done — beginning phase2"

run_exp() {
  local name="$1" model="$2" method="$3" dataset="$4" ids_file="$5"
  local extra_kg=""
  if [ "$method" = "structured_cladder" ]; then
    extra_kg="--max-tokens-kg 12288"
  fi
  echo "[$(date -Is)] launching $name"
  .venv/bin/python run.py \
    --backend vllm \
    --model "$model" \
    --method "$method" \
    --dataset "$dataset" \
    --dataset-path "$ids_file" \
    --name "$name" \
    $extra_kg \
    --max-tokens-answer 8192 \
    --tp 2 \
    --gpu-util 0.88 \
    --max-model-len 16384 \
    2>&1 | tee "experiments/${name}.log"
  echo "[$(date -Is)] finished $name"
}

# ── (a) Anticommonsense pilots on 9B ──────────────────
run_exp cladder-pilot-9b-anticomm-baseline   Qwen/Qwen3.5-9B  baseline_cladder    cladder-rung1-anticommonsense "$ANTI_IDS"
run_exp cladder-pilot-9b-anticomm-structured Qwen/Qwen3.5-9B  structured_cladder  cladder-rung1-anticommonsense "$ANTI_IDS"

# ── (b) 9B full rung-1 balanced (main table) ──────────
# Pass an empty dataset-path so the full 3160-sample set loads.
# Both runs reuse any matching --name directory, so rerunning after a kill
# transparently resumes from the last atomic checkpoint.
run_exp cladder-9b-full-balanced-baseline    Qwen/Qwen3.5-9B  baseline_cladder    cladder-rung1 ""
run_exp cladder-9b-full-balanced-structured  Qwen/Qwen3.5-9B  structured_cladder  cladder-rung1 ""

echo "[$(date -Is)] phase2 chain complete"
