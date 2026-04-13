#!/bin/bash
# OOD Refactorization experiments — ordered by runtime (shortest first).
# Launch in tmux: tmux new-session -d -s ood 'bash run_ood_all.sh'

set -e
cd /home/nextron/wentao/Structured-Thinking-Matters

REF_CSV="/home/nextron/.cache/huggingface/hub/datasets--causal-nlp--corr2cause/snapshots/42ba12c769e11ff6427c9f52d7db58e3f9bf3e53/perturbation_by_refactorization_test.csv"
PY=".venv/bin/python"

echo "========================================"
echo "  OOD Refactorization Experiment Suite"
echo "  Started: $(date)"
echo "========================================"

# ── 1. Qwen baseline_enhanced on refactorization (~2h) ──
echo ""
echo "[1/5] Qwen3.5-27B baseline_enhanced on refactorization"
echo "  Start: $(date)"
$PY run.py \
  --model Qwen/Qwen3.5-27B \
  --method baseline_enhanced \
  --dataset-path "$REF_CSV" \
  --name qwen-baseline-refactor \
  2>&1 | tee experiments/qwen-baseline-refactor.log
echo "  Done: $(date)"

# ── 2. Qwen structured_enhanced on refactorization (~4h) ──
echo ""
echo "[2/5] Qwen3.5-27B structured_enhanced on refactorization"
echo "  Start: $(date)"
$PY run.py \
  --model Qwen/Qwen3.5-27B \
  --method structured_enhanced \
  --dataset-path "$REF_CSV" \
  --name qwen-structured-refactor \
  2>&1 | tee experiments/qwen-structured-refactor.log
echo "  Done: $(date)"

# ── 3. Gemma-4 baseline_enhanced on STANDARD test (~6h) ──
#    补缺：标准 test 上没有 Gemma baseline 数据，需要做对照
echo ""
echo "[3/5] Gemma-4-31B-it baseline_enhanced on STANDARD test"
echo "  Start: $(date)"
$PY run.py \
  --model google/gemma-4-31B-it \
  --method baseline_enhanced \
  --name gemma4-baseline-standard \
  2>&1 | tee experiments/gemma4-baseline-standard.log
echo "  Done: $(date)"

# ── 4. Gemma-4 baseline_enhanced on refactorization (~12h) ──
echo ""
echo "[4/5] Gemma-4-31B-it baseline_enhanced on refactorization"
echo "  Start: $(date)"
$PY run.py \
  --model google/gemma-4-31B-it \
  --method baseline_enhanced \
  --dataset-path "$REF_CSV" \
  --name gemma4-baseline-refactor \
  2>&1 | tee experiments/gemma4-baseline-refactor.log
echo "  Done: $(date)"

# ── 5. Gemma-4 structured_enhanced on refactorization (~24h) ──
echo ""
echo "[5/5] Gemma-4-31B-it structured_enhanced on refactorization"
echo "  Start: $(date)"
$PY run.py \
  --model google/gemma-4-31B-it \
  --method structured_enhanced \
  --no-constrained \
  --dataset-path "$REF_CSV" \
  --name gemma4-structured-refactor \
  2>&1 | tee experiments/gemma4-structured-refactor.log
echo "  Done: $(date)"

echo ""
echo "========================================"
echo "  All experiments complete!"
echo "  Finished: $(date)"
echo "========================================"

sleep 86400
