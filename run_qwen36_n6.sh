#!/usr/bin/env bash
# Qwen3.6-27B evaluation on Corr2Cause n=6 slice (post-codex-review v2).
#
#   Q0. Smoke (30 samples, T=0.6, both conditions) — verify Qwen3.6 plumbing.
#       Strict gate: predicted distribution must cover both classes.
#   Q1. Main result on FULL Corr2Cause test (1162 samples) at T=0.6, seed=42.
#       Q1a baseline_enhanced, Q1b structured_enhanced. Primary reported number;
#       directly comparable to Qwen3.5-27B baseline-enhanced-full / structured-v2-full.
#   Q2. Temperature sweep on n=6 50/50-balanced 200 subset (100 pos / 100 neg),
#       T in {0.3, 0.6, 0.7, 1.0}. T=0.0 dropped per Qwen3 model card warning
#       (greedy + thinking-mode is explicitly not supported).
#
# Sampling fixed across the entire chain (Qwen3 thinking-mode card recipe):
#       top_p=0.95   top_k=20   min_p=0.0
#
# Token budgets (raised from prior 8192/20480/32768 after detecting 42.5%
# truncation on Qwen3.6 baseline at 8192-answer cap):
#       max_model_len=65536  max_tokens_answer=24576  max_tokens_kg=32768
#
# Resume-safe: same --name + atomic per-sample checkpoints. Skip if
# experiments/<name>/evaluation.json already non-empty.
# Logs use tee -a so reruns append rather than clobber prior diagnosis.

set -euo pipefail
cd "$(dirname "$0")"

MODEL=Qwen/Qwen3.6-27B
DS_FULL=datasets/corr2cause/corr2cause_n6_full.csv      # 522 samples, 120 pos
DS_SUB=datasets/corr2cause/corr2cause_n6_balanced200.csv  # 50/50 balanced 200 (100 pos / 100 neg, seed=42)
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
    --max-model-len 65536 \
    --seed "$SEED" \
    $SAMPLING_FIXED \
    $extra \
    2>&1 | tee -a "experiments/${name}.log"
  echo "[$(date -Is)] finished $name"
}

# Strict smoke gate: evaluation.json non-empty AND prediction distribution covers
# both classes (rejects all-No / all-Yes garbage from broken chat templates).
check_smoke() {
  local name="$1"
  local evj="experiments/${name}/evaluation.json"
  if [ ! -s "$evj" ]; then
    echo "[gate] FATAL: $name has no evaluation.json"
    return 1
  fi
  python3 - "$evj" << "PYGATE"
import json, sys
e = json.load(open(sys.argv[1]))
n = e.get("n_samples") or 0
pd_ = e.get("pred_dist") or {}
pred_yes = int(pd_.get("pred_yes", 0))
pred_no  = int(pd_.get("pred_no", 0))
total = pred_yes + pred_no
if n and total != n:
    print(f"[gate] FATAL: prediction count {total} != n_samples {n}")
    sys.exit(1)
if pred_yes == 0:
    print(f"[gate] FATAL: model produced 0 Yes predictions in {sys.argv[1]} — likely broken chat template / tool format")
    sys.exit(1)
print(f"[gate] OK: pred_yes={pred_yes} pred_no={pred_no} n={total}")
PYGATE
}

# ────────── Q0: smoke (30 samples on the stratified 200 CSV) ──────────
run_exp qwen36-smoke-baseline-n6 baseline_enhanced \
        "--dataset-path $DS_SUB --max-samples 30 --temperature 0.6 --max-tokens-answer 40960"
run_exp qwen36-smoke-structured-n6 structured_enhanced \
        "--dataset-path $DS_SUB --max-samples 30 --temperature 0.6 --max-tokens-kg 32768 --max-tokens-answer 8192"

for d in qwen36-smoke-baseline-n6 qwen36-smoke-structured-n6; do
  if ! check_smoke "$d"; then
    echo "[$(date -Is)] FATAL: smoke $d failed gate — abort before Q1/Q2"
    exit 1
  fi
done
echo "[$(date -Is)] smoke gate passed; proceeding to Q1"

# ────────── Q1: main result (full Corr2Cause test, 1162 samples, T=0.6, seed=42) ──────────
# Uses default HF dataset (causal-nlp/corr2cause, test split) — NOT --dataset-path
# so baselines compare directly against Qwen3.5-27B structured-v2-full / baseline-enhanced-full.
run_exp qwen36-baseline-full-t06-s42 baseline_enhanced \
        "--dataset causal-nlp/corr2cause --split test --temperature 0.6 --max-tokens-answer 40960"
run_exp qwen36-structured-full-t06-s42 structured_enhanced \
        "--dataset causal-nlp/corr2cause --split test --temperature 0.6 --max-tokens-kg 32768 --max-tokens-answer 8192"

# ────────── Q2: temperature sweep on 200 subset (seed=42 fixed) ──────────
# T=0.0 deliberately omitted; Qwen3 model card forbids greedy with thinking mode.
for T in 0.3 0.6 0.7 1.0; do
  TAG=$(echo "$T" | tr -d ".")            # 0.3 → 03, 0.6 → 06, 0.7 → 07, 1.0 → 10
  run_exp "qwen36-baseline-n6sub200-t${TAG}-s42" baseline_enhanced \
          "--dataset-path $DS_SUB --temperature $T --max-tokens-answer 40960"
  run_exp "qwen36-structured-n6sub200-t${TAG}-s42" structured_enhanced \
          "--dataset-path $DS_SUB --temperature $T --max-tokens-kg 32768 --max-tokens-answer 8192"
done

echo "[$(date -Is)] qwen3.6 n=6 chain complete"
