#!/usr/bin/env bash
# Overnight Phase 3 chain (revised order: A → C → B).
#   A. 27B on the three new pilots (n=7 random, ALARM-n7, ASIA) — single
#      seed reference; confirms the +9~24pp F1 found at 9B replicates on
#      a stronger model.
#   C. 27B multi-seed {42, 52, 62} on the same three new pilots — produces
#      mean ± std bars on the paper's main "+30 to +46 pp F1" claim. Runs
#      first because the second-dataset variance is the strongest novel
#      contribution; if the chain is interrupted partway, the most paper-
#      critical numbers are already saved.
#   B. Multi-seed {42, 52, 62} on Corr2Cause: 9B full test (1162) + 27B
#      500-sample subset for compute. Replaces the existing single-seed
#      headline numbers (paper will report mean ± std).
#
# Seed convention follows recent LLM fine-tuning papers (e.g. arXiv
# 2503.07329 uses 42/52/62/72/82). 42 is the conventional primary seed;
# 52 and 62 give two more independent samples for variance.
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
    --max-model-len 32768 \
    $extra \
    2>&1 | tee "experiments/${name}.log"
  echo "[$(date -Is)] finished $name"
}

# ──────── PHASE A: 27B on the three "second-dataset" pilots ────────

run_exp corr2cause-n7-27b-baseline       Qwen/Qwen3.5-27B baseline_enhanced \
        "--dataset-path datasets/corr2cause_extended/n7_pilot300.csv"
run_exp corr2cause-n7-27b-structured     Qwen/Qwen3.5-27B structured_enhanced \
        "--dataset-path datasets/corr2cause_extended/n7_pilot300.csv --max-tokens-kg 20480"

run_exp corr2cause-alarm-n7-27b-baseline       Qwen/Qwen3.5-27B baseline_enhanced \
        "--dataset-path datasets/corr2cause_extended/alarm_n7_pilot.csv"
run_exp corr2cause-alarm-n7-27b-structured     Qwen/Qwen3.5-27B structured_enhanced \
        "--dataset-path datasets/corr2cause_extended/alarm_n7_pilot.csv --max-tokens-kg 20480"

run_exp corr2cause-asia-27b-baseline       Qwen/Qwen3.5-27B baseline_enhanced \
        "--dataset-path datasets/corr2cause_extended/asia_pilot_full.csv"
run_exp corr2cause-asia-27b-structured     Qwen/Qwen3.5-27B structured_enhanced \
        "--dataset-path datasets/corr2cause_extended/asia_pilot_full.csv --max-tokens-kg 20480"

# ──────── PHASE A-bis: NovoGraphs (post-2022 expert DAGs) ────────
# Three real-world causal graphs from anonymous.4open.science/r/novographs-5005,
# the dataset accompanying arXiv 2510.16530 ("Realizing LLMs' Causal Potential
# Requires Science-Grounded, Novel Benchmarks", Srivastava et al. 2025).
# These are post-LLM-training-cutoff expert-curated DAGs from real scientific
# publications (Alzheimer's: Abdulaal 2024; COVID-19: Mascaro 2023). Variable
# names are remapped A-Z by generate.py to defeat any residual memorisation.
# Single-seed initial pass on 9B and 27B; multi-seed deferred to a later
# phase if the gap warrants it.

for spec in \
  "nv-alzheimers      datasets/corr2cause_extended/nv_alzheimers_pilot.csv" \
  "nv-covid19-small   datasets/corr2cause_extended/nv_covid19_small_pilot.csv" \
  "nv-covid19-large7  datasets/corr2cause_extended/nv_covid19_large_pilot.csv"
do
  set -- $spec
  tag=$1; csv=$2
  run_exp "corr2cause-${tag}-9b-baseline"      Qwen/Qwen3.5-9B  baseline_enhanced  "--dataset-path $csv"
  run_exp "corr2cause-${tag}-9b-structured"    Qwen/Qwen3.5-9B  structured_enhanced "--dataset-path $csv --max-tokens-kg 20480"
  run_exp "corr2cause-${tag}-27b-baseline"     Qwen/Qwen3.5-27B baseline_enhanced  "--dataset-path $csv"
  run_exp "corr2cause-${tag}-27b-structured"   Qwen/Qwen3.5-27B structured_enhanced "--dataset-path $csv --max-tokens-kg 20480"
done

# ──────── PHASE C (revised): 27B multi-seed on the new pilots ────────
# Original Phase C (9B 500-sample expansion) was dropped — tightening the
# 9B CI by adding 200 samples is lower-value than putting variance bars
# on the 27B numbers, which are the paper's main "+30 to +46 pp F1"
# claims on real-world BN topology. The single-seed Phase A runs above
# remain as a preliminary reference; this Phase produces the headline
# mean ± std numbers.

for seed in 42 52 62; do
  run_exp "corr2cause-n7-27b-baseline-seed${seed}"   Qwen/Qwen3.5-27B baseline_enhanced \
          "--dataset-path datasets/corr2cause_extended/n7_pilot300.csv --seed ${seed}"
  run_exp "corr2cause-n7-27b-structured-seed${seed}" Qwen/Qwen3.5-27B structured_enhanced \
          "--dataset-path datasets/corr2cause_extended/n7_pilot300.csv --max-tokens-kg 20480 --seed ${seed}"
done

for seed in 42 52 62; do
  run_exp "corr2cause-alarm-n7-27b-baseline-seed${seed}"   Qwen/Qwen3.5-27B baseline_enhanced \
          "--dataset-path datasets/corr2cause_extended/alarm_n7_pilot.csv --seed ${seed}"
  run_exp "corr2cause-alarm-n7-27b-structured-seed${seed}" Qwen/Qwen3.5-27B structured_enhanced \
          "--dataset-path datasets/corr2cause_extended/alarm_n7_pilot.csv --max-tokens-kg 20480 --seed ${seed}"
done

for seed in 42 52 62; do
  run_exp "corr2cause-asia-27b-baseline-seed${seed}"   Qwen/Qwen3.5-27B baseline_enhanced \
          "--dataset-path datasets/corr2cause_extended/asia_pilot_full.csv --seed ${seed}"
  run_exp "corr2cause-asia-27b-structured-seed${seed}" Qwen/Qwen3.5-27B structured_enhanced \
          "--dataset-path datasets/corr2cause_extended/asia_pilot_full.csv --max-tokens-kg 20480 --seed ${seed}"
done

# ──────── PHASE B: multi-seed (1, 2) on full Corr2Cause test ────────
# Original headline runs (seed=-1 / vllm default) are already on disk:
#   - baseline-enhanced-full              (27B baseline, 1162 samples)
#   - structured-v2-full                  (27B structured, 1162)
#   - qwen9b-baseline-standard            (9B baseline)
#   - qwen9b-structured-standard          (9B structured)
# We add seeds 1 and 2 to all four, on a 500-sample subset for 27B
# (max_samples 500) and full set for 9B (faster).

# Seed values follow the recent NLP/LLM convention (e.g. arXiv 2503.07329
# "Assessing the Macro and Micro Effects of Random Seeds on Fine-Tuning
# Large Language Models" uses 42/52/62/72/82). 42 is the conventional
# primary seed; 52 and 62 give two more independent samples for variance.
for seed in 42 52 62; do
  run_exp "qwen9b-baseline-seed${seed}"   Qwen/Qwen3.5-9B  baseline_enhanced  "--seed ${seed}"
  run_exp "qwen9b-structured-seed${seed}" Qwen/Qwen3.5-9B  structured_enhanced "--max-tokens-kg 20480 --seed ${seed}"
done

for seed in 42 52 62; do
  run_exp "qwen27b-baseline-seed${seed}"   Qwen/Qwen3.5-27B baseline_enhanced  "--max-samples 500 --seed ${seed}"
  run_exp "qwen27b-structured-seed${seed}" Qwen/Qwen3.5-27B structured_enhanced "--max-samples 500 --max-tokens-kg 20480 --seed ${seed}"
done

echo "[$(date -Is)] phase3 chain complete"
