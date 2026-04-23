#!/usr/bin/env bash
# Chain 2: supplementary reviewer-requested experiments.
#
# Launch AFTER chain 1 (run_reviewer_chain.sh) completes.
#
# Included (all Qwen3.5-27B, tp=2, ~5-6h each):
#   P1-13  paraphrase-prompt sensitivity  (single prompt-variant change)
#   P1-14a baseline-struct-prompt on var-rename OOD
#   P1-14b structured-v2 on var-rename OOD  (full Turn-1+Turn-2)
#
# Total: ~17 hours. Edit below to skip individual runs.
#
# Usage:
#   nohup bash run_reviewer_chain_2.sh > run_reviewer_chain_2.log 2>&1 &

set -e
set -u
set -o pipefail

cd "$(dirname "$0")"
source .venv/bin/activate

EXP_DIR="./experiments"
MODEL_27B="Qwen/Qwen3.5-27B"
TP=2
VAR_RENAME_CSV="$(pwd)/datasets/corr2cause_test_var_rename.csv"

[ ! -f "$VAR_RENAME_CSV" ] && python analysis/make_var_rename_ood.py

log_start() {
    echo ""
    echo "=========================================================="
    echo "[$(date '+%F %T')] Starting: $1"
    echo "=========================================================="
}

# ---- P1-13: prompt-sensitivity paraphrase ----
# Full Turn-1+Turn-2 — cannot reuse Turn-1 KGs (Turn-1 system prompt changes).
log_start "P1-13 structured-v2-paraphrase-qwen27b (full, paraphrased PC prompt)"
python run.py \
    --backend vllm \
    --model "$MODEL_27B" \
    --method structured_enhanced \
    --paraphrase-prompt \
    --tp $TP \
    --name "structured-v2-paraphrase-qwen27b" \
    2>&1 | tee "$EXP_DIR/structured-v2-paraphrase-qwen27b.log"

# ---- P1-14a: baseline-struct-prompt on variable-rename OOD ----
# Tests whether the PC-prompted single-turn baseline (which almost matches
# structured-v2 ID) is OOD-robust. If it degrades similarly to structured-v2
# under var rename, structured scaffolding offers no OOD advantage.
log_start "P1-14a baseline-struct-prompt-qwen27b-varname (OOD var rename A-F → X1-X6)"
python run.py \
    --backend vllm \
    --model "$MODEL_27B" \
    --method baseline_enhanced \
    --baseline-prompt-variant struct \
    --dataset-path "$VAR_RENAME_CSV" \
    --tp $TP \
    --name "baseline-struct-prompt-qwen27b-varname" \
    2>&1 | tee "$EXP_DIR/baseline-struct-prompt-qwen27b-varname.log"

# ---- P1-14b: structured-v2 on variable-rename OOD ----
log_start "P1-14b structured-v2-qwen27b-varname (full Turn-1+Turn-2, OOD var rename)"
python run.py \
    --backend vllm \
    --model "$MODEL_27B" \
    --method structured_enhanced \
    --dataset-path "$VAR_RENAME_CSV" \
    --tp $TP \
    --name "structured-v2-qwen27b-varname" \
    2>&1 | tee "$EXP_DIR/structured-v2-qwen27b-varname.log"

echo ""
echo "=========================================================="
echo "[$(date '+%F %T')] Chain-2 supplementary experiments complete."
echo "=========================================================="
