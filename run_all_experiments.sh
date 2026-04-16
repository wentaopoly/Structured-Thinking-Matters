#!/bin/bash
# Complete experiment queue — OOD + Ablation + Paraphrasing
# All experiments have checkpoint; safe to interrupt and resume.
# Launch: tmux new-session -d -s exp 'bash run_all_experiments.sh'

set -e
cd /home/nextron/wentao/Structured-Thinking-Matters

REF_CSV="/home/nextron/.cache/huggingface/hub/datasets--causal-nlp--corr2cause/snapshots/42ba12c769e11ff6427c9f52d7db58e3f9bf3e53/perturbation_by_refactorization_test.csv"
PAR_CSV="/tmp/corr2cause_supplementary/data_v1_depreciated/data_paraph/test.csv"
PY=".venv/bin/python"

total=14
n=0

log_step() {
    n=$((n+1))
    echo ""
    echo "========================================"
    echo "  [$n/$total] $1"
    echo "  Start: $(date)"
    echo "========================================"
}

echo "========================================"
echo "  Full Experiment Suite ($total experiments)"
echo "  Started: $(date)"
echo "========================================"

# ============================================================
#  BLOCK 1: OOD Refactorization (Qwen fast, then Gemma slow)
# ============================================================

log_step "Qwen baseline_enhanced on refactorization (~11h)"
$PY run.py \
  --model Qwen/Qwen3.5-27B \
  --method baseline_enhanced \
  --dataset-path "$REF_CSV" \
  --name qwen-baseline-refactor \
  2>&1 | tee experiments/qwen-baseline-refactor.log

log_step "Qwen structured_enhanced on refactorization (~6h)"
$PY run.py \
  --model Qwen/Qwen3.5-27B \
  --method structured_enhanced \
  --dataset-path "$REF_CSV" \
  --name qwen-structured-refactor \
  2>&1 | tee experiments/qwen-structured-refactor.log

# ============================================================
#  BLOCK 2: Ablation studies (all Qwen, standard test, ~3h each)
# ============================================================

log_step "ABLATION A1: No thinking (Qwen structured_enhanced, --no-thinking)"
$PY run.py \
  --model Qwen/Qwen3.5-27B \
  --method structured_enhanced \
  --no-thinking \
  --name ablation-no-thinking \
  2>&1 | tee experiments/ablation-no-thinking.log

log_step "ABLATION A2: No constrained decoding (Qwen structured_enhanced, --no-constrained)"
$PY run.py \
  --model Qwen/Qwen3.5-27B \
  --method structured_enhanced \
  --no-constrained \
  --name ablation-no-constrained \
  2>&1 | tee experiments/ablation-no-constrained.log

log_step "ABLATION A5: Simple prompt (Qwen structured_enhanced, no PC steps in prompt)"
$PY run.py \
  --model Qwen/Qwen3.5-27B \
  --method structured \
  --name ablation-simple-prompt \
  2>&1 | tee experiments/ablation-simple-prompt.log

# ============================================================
#  BLOCK 3: OOD Paraphrasing (Qwen, both methods)
# ============================================================

log_step "Qwen baseline_enhanced on paraphrasing (~11h)"
$PY run.py \
  --model Qwen/Qwen3.5-27B \
  --method baseline_enhanced \
  --dataset-path "$PAR_CSV" \
  --name qwen-baseline-paraph \
  2>&1 | tee experiments/qwen-baseline-paraph.log

log_step "Qwen structured_enhanced on paraphrasing (~6h)"
$PY run.py \
  --model Qwen/Qwen3.5-27B \
  --method structured_enhanced \
  --dataset-path "$PAR_CSV" \
  --name qwen-structured-paraph \
  2>&1 | tee experiments/qwen-structured-paraph.log

# ============================================================
#  BLOCK 4: Scaling (small model — fast, finish before Gemma)
# ============================================================

log_step "Qwen3.5-9B structured_enhanced on standard test (~2h)"
$PY run.py \
  --model Qwen/Qwen3.5-9B \
  --method structured_enhanced \
  --tp 1 \
  --name qwen9b-structured-standard \
  2>&1 | tee experiments/qwen9b-structured-standard.log

log_step "Qwen3.5-9B baseline_enhanced on standard test (~1h)"
$PY run.py \
  --model Qwen/Qwen3.5-9B \
  --method baseline_enhanced \
  --tp 1 \
  --name qwen9b-baseline-standard \
  2>&1 | tee experiments/qwen9b-baseline-standard.log

# ============================================================
#  BLOCK 5: Gemma cross-model (standard + refactorization)
# ============================================================

log_step "Gemma baseline_enhanced on STANDARD test (~6h)"
$PY run.py \
  --model google/gemma-4-31B-it \
  --method baseline_enhanced \
  --name gemma4-baseline-standard \
  2>&1 | tee experiments/gemma4-baseline-standard.log

log_step "Gemma baseline_enhanced on refactorization (~12h)"
$PY run.py \
  --model google/gemma-4-31B-it \
  --method baseline_enhanced \
  --dataset-path "$REF_CSV" \
  --name gemma4-baseline-refactor \
  2>&1 | tee experiments/gemma4-baseline-refactor.log

log_step "Gemma structured_enhanced on refactorization (~24h)"
$PY run.py \
  --model google/gemma-4-31B-it \
  --method structured_enhanced \
  --no-constrained \
  --dataset-path "$REF_CSV" \
  --name gemma4-structured-refactor \
  2>&1 | tee experiments/gemma4-structured-refactor.log

# ============================================================
#  BLOCK 6: Gemma paraphrasing
# ============================================================

log_step "Gemma baseline_enhanced on paraphrasing (~12h)"
$PY run.py \
  --model google/gemma-4-31B-it \
  --method baseline_enhanced \
  --dataset-path "$PAR_CSV" \
  --name gemma4-baseline-paraph \
  2>&1 | tee experiments/gemma4-baseline-paraph.log

log_step "Gemma structured_enhanced on paraphrasing (~24h)"
$PY run.py \
  --model google/gemma-4-31B-it \
  --method structured_enhanced \
  --no-constrained \
  --dataset-path "$PAR_CSV" \
  --name gemma4-structured-paraph \
  2>&1 | tee experiments/gemma4-structured-paraph.log

echo ""
echo "========================================"
echo "  ALL $total EXPERIMENTS COMPLETE!"
echo "  Finished: $(date)"
echo "========================================"

sleep 86400
