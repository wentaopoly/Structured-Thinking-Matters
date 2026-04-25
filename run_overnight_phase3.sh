#!/usr/bin/env bash
# Overnight Phase 3 chain.
#   A. 27B on the three new pilots (n=7 random, ALARM-n7, ASIA) — confirms
#      the +9~24pp F1 found at 9B replicates on a stronger model.
#   B. Multi-seed (seeds 1, 2) on full Corr2Cause for both 9B and 27B —
#      addresses the single-seed limitation in the original experiments.
#      Uses --max-samples 500 for 27B to stay within an overnight budget;
#      9B runs use the full test set.
#   C. Expand 9B to 500-sample pilots on n=7 random + ALARM-n7 to tighten
#      the new pilot CIs with another 200 samples each.
#
# Resume-safe: same --name + atomic checkpoints. SIGTERM/SIGKILL leaves
# every per-sample file intact; rerun with the same --name to continue.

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
    --max-model-len 16384 \
    $extra \
    2>&1 | tee "experiments/${name}.log"
  echo "[$(date -Is)] finished $name"
}

# ──────── PHASE A: 27B on the three "second-dataset" pilots ────────

run_exp corr2cause-n7-27b-baseline       Qwen/Qwen3.5-27B baseline_enhanced \
        "--dataset-path datasets/corr2cause_extended/n7_pilot300.csv"
run_exp corr2cause-n7-27b-structured     Qwen/Qwen3.5-27B structured_enhanced \
        "--dataset-path datasets/corr2cause_extended/n7_pilot300.csv --max-tokens-kg 12288"

run_exp corr2cause-alarm-n7-27b-baseline       Qwen/Qwen3.5-27B baseline_enhanced \
        "--dataset-path datasets/corr2cause_extended/alarm_n7_pilot.csv"
run_exp corr2cause-alarm-n7-27b-structured     Qwen/Qwen3.5-27B structured_enhanced \
        "--dataset-path datasets/corr2cause_extended/alarm_n7_pilot.csv --max-tokens-kg 12288"

run_exp corr2cause-asia-27b-baseline       Qwen/Qwen3.5-27B baseline_enhanced \
        "--dataset-path datasets/corr2cause_extended/asia_pilot_full.csv"
run_exp corr2cause-asia-27b-structured     Qwen/Qwen3.5-27B structured_enhanced \
        "--dataset-path datasets/corr2cause_extended/asia_pilot_full.csv --max-tokens-kg 12288"

# ──────── PHASE B: multi-seed (1, 2) on full Corr2Cause test ────────
# Original headline runs (seed=-1 / vllm default) are already on disk:
#   - baseline-enhanced-full              (27B baseline, 1162 samples)
#   - structured-v2-full                  (27B structured, 1162)
#   - qwen9b-baseline-standard            (9B baseline)
#   - qwen9b-structured-standard          (9B structured)
# We add seeds 1 and 2 to all four, on a 500-sample subset for 27B
# (max_samples 500) and full set for 9B (faster).

for seed in 1 2; do
  run_exp "qwen9b-baseline-seed${seed}"   Qwen/Qwen3.5-9B  baseline_enhanced  "--seed ${seed}"
  run_exp "qwen9b-structured-seed${seed}" Qwen/Qwen3.5-9B  structured_enhanced "--max-tokens-kg 12288 --seed ${seed}"
done

for seed in 1 2; do
  run_exp "qwen27b-baseline-seed${seed}"   Qwen/Qwen3.5-27B baseline_enhanced  "--max-samples 500 --seed ${seed}"
  run_exp "qwen27b-structured-seed${seed}" Qwen/Qwen3.5-27B structured_enhanced "--max-samples 500 --max-tokens-kg 12288 --seed ${seed}"
done

# Also run 27B seed=0 on the same 500-subset so all three seeds are
# directly comparable on identical samples.
run_exp "qwen27b-baseline-seed0-500"   Qwen/Qwen3.5-27B baseline_enhanced  "--max-samples 500 --seed 0"
run_exp "qwen27b-structured-seed0-500" Qwen/Qwen3.5-27B structured_enhanced "--max-samples 500 --max-tokens-kg 12288 --seed 0"

# ──────── PHASE C: expand 9B pilots to 500 samples ────────

run_exp corr2cause-n7-9b-baseline-500     Qwen/Qwen3.5-9B baseline_enhanced \
        "--dataset-path datasets/corr2cause_extended/n7_pilot500.csv"
run_exp corr2cause-n7-9b-structured-500   Qwen/Qwen3.5-9B structured_enhanced \
        "--dataset-path datasets/corr2cause_extended/n7_pilot500.csv --max-tokens-kg 12288"

run_exp corr2cause-alarm-n7-9b-baseline-500     Qwen/Qwen3.5-9B baseline_enhanced \
        "--dataset-path datasets/corr2cause_extended/alarm_n7_pilot500.csv"
run_exp corr2cause-alarm-n7-9b-structured-500   Qwen/Qwen3.5-9B structured_enhanced \
        "--dataset-path datasets/corr2cause_extended/alarm_n7_pilot500.csv --max-tokens-kg 12288"

echo "[$(date -Is)] phase3 chain complete"
