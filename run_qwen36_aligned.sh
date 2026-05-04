#!/usr/bin/env bash
# Qwen3.6-27B aligned with Qwen3.5 main-table settings for direct upgrade comparison.
#
# Chain:
#   Q1 main   — Qwen3.6 baseline + structured on full Corr2Cause (1162) at
#               Qwen3.5 default budgets (16K answer, 16K KG, max-model-len 32K).
#               Sampling: T=0.6, top_p=0.95, top_k=0 (vLLM default), seed=42.
#   Q2 temp   — Temperature sweep on n=6 balanced-200 (100 pos / 100 neg)
#               at fixed seed=42, T in {0, 0.7, 1.2}. T=0 is intentionally
#               included here per the experiment plan, despite being greedy.
#   Q3 seed   — Optional seed variance on n=6 balanced-200 at fixed T=0.6,
#               seeds {52, 62} (disabled by default; set RUN_SEED_VARIANCE=1).
#
# Turn-2 prompt: includes new rule 6 ("DO NOT re-run PC algorithm or call
# CausalAnalysis again") to discourage Turn-2 re-derivation observed in
# Qwen3.6 smoke at higher Turn-2 budget.

set -euo pipefail
cd "$(dirname "$0")"

MODEL=Qwen/Qwen3.6-27B
DS_SUB=datasets/corr2cause/corr2cause_n6_balanced200.csv  # 100 pos / 100 neg
SAMPLING_FIXED="--top-p 0.95"  # Qwen3.5 main-table aligned: top_k=0 (vllm default), min_p=0.0 (default)
TEMPS="${TEMPS:-0 0.7 1.2}"
BATCH_SIZE="${BATCH_SIZE:-100}"
RUN_FULL="${RUN_FULL:-1}"
RUN_TEMP="${RUN_TEMP:-1}"
RUN_SEED_VARIANCE="${RUN_SEED_VARIANCE:-0}"

# Qwen3.5-aligned token budgets (run.py defaults). For Qwen thinking mode,
# <think> tokens and visible answer tokens share the same vLLM max_tokens cap;
# there is no separate local vLLM "thinking token" budget.
MAX_LEN=32768
MAX_KG=16384
MAX_ANS=16384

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
    $SAMPLING_FIXED \
    $extra \
    2>&1 | tee -a "experiments/${name}.log"
  echo "[$(date -Is)] finished $name"
}

# ────────── Q1: Main result on full Corr2Cause test (1162 samples, T=0.6, seed=42) ──────────
if [ "$RUN_FULL" = "1" ]; then
  run_exp qwen36-baseline-full-aligned baseline_enhanced \
          "--dataset causal-nlp/corr2cause --split test --temperature 0.6 --seed 42"
  run_exp qwen36-structured-full-aligned-stopfix structured_enhanced \
          "--dataset causal-nlp/corr2cause --split test --temperature 0.6 --seed 42"
fi

# ────────── Q2: Temperature sweep on n=6 balanced-200, seed=42 ──────────
if [ "$RUN_TEMP" = "1" ]; then
  read -r -a TEMP_LIST <<< "$TEMPS"
  for T in "${TEMP_LIST[@]}"; do
    TAG=$(echo "$T" | tr -d ".")            # 0.7 -> 07, 1.2 -> 12
    run_exp "qwen36-baseline-n6bal200-t${TAG}-s42" baseline_enhanced \
            "--dataset-path $DS_SUB --temperature $T --seed 42"
    run_exp "qwen36-structured-n6bal200-t${TAG}-s42" structured_enhanced \
            "--dataset-path $DS_SUB --temperature $T --seed 42"
  done
fi

# ────────── Q3: Seed variance on n=6 balanced-200, T=0.6, seeds {52, 62} ──────────
# (seed=42 results are produced as t06-s42 in Q2 and serve as the anchor.)
if [ "$RUN_SEED_VARIANCE" = "1" ]; then
  for SEED in 52 62; do
    run_exp "qwen36-baseline-n6bal200-t06-s${SEED}" baseline_enhanced \
            "--dataset-path $DS_SUB --temperature 0.6 --seed $SEED"
    run_exp "qwen36-structured-n6bal200-t06-s${SEED}" structured_enhanced \
            "--dataset-path $DS_SUB --temperature 0.6 --seed $SEED"
  done
fi

echo "[$(date -Is)] qwen3.6 aligned chain complete"
