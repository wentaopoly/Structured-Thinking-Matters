#!/usr/bin/env bash
# Chain all reviewer-requested experiments.
#
# Order (by priority):
#   P0-1  baseline-struct-prompt-qwen27b-full       (~25min, single-turn)
#   P0-2a probe-no-premise-full-qwen27b             (~25min, Turn-2 only via KG cache)
#   P0-2b probe-scrambled-full-qwen27b              (~25min, Turn-2 only)
#   P1-10a probe-scrambled-vstruct-qwen27b          (~25min, Turn-2 only)
#   P1-10b probe-scrambled-skeleton-qwen27b         (~25min, Turn-2 only)
#   P1-10c probe-scrambled-directed-qwen27b         (~25min, Turn-2 only)
#   P0-3  ablation-simple-prompt-neutral-qwen27b    (~75min, full Turn-1+Turn-2)
#   P1-9  ablation-simple-prompt-qwen9b             (~45min, full Qwen3.5-9B)
#
# All probe experiments reuse `structured-v2-full/kg_generation/` because the
# probe only modifies Turn-2 construction — the Turn-1 CPDAGs are identical.
#
# Logs: experiments/<name>.log
# Usage: bash run_reviewer_chain.sh  (blocking, total ~4.5h on 2×RTX 6000 Ada)

set -e  # exit on first failure
set -u  # unset var = error
set -o pipefail

cd "$(dirname "$0")"
source .venv/bin/activate

EXP_DIR="./experiments"
KG_SRC="$EXP_DIR/structured-v2-full/kg_generation"
MODEL_27B="Qwen/Qwen3.5-27B"
MODEL_9B="Qwen/Qwen3.5-9B"
# Qwen3.5-27B tp=2 on 2×RTX 6000 Ada
TP=2

# Helper: pre-seed an experiment directory with the Turn-1 KG cache so
# checkpoint-resume skips Turn-1 entirely and only runs Turn-2.
seed_kg() {
    local name="$1"
    local dst="$EXP_DIR/$name/kg_generation"
    mkdir -p "$dst"
    # `cp -n` would refuse to overwrite; we want idempotent re-runs, so -n.
    cp -rn "$KG_SRC"/* "$dst"/
    echo "[$(date '+%F %T')] Seeded $dst with $(ls "$dst" | wc -l) cached KGs"
}

log_start() {
    echo ""
    echo "=========================================================="
    echo "[$(date '+%F %T')] Starting: $1"
    echo "=========================================================="
}

# ---- P0-1: instruction-matched baseline ----
log_start "P0-1 baseline-struct-prompt-qwen27b-full"
python run.py \
    --backend vllm \
    --model "$MODEL_27B" \
    --method baseline_enhanced \
    --baseline-prompt-variant struct \
    --tp $TP \
    --name "baseline-struct-prompt-qwen27b-full" \
    2>&1 | tee "$EXP_DIR/baseline-struct-prompt-qwen27b-full.log"

# ---- P0-2a: full-set no_premise probe ----
seed_kg "probe-no-premise-full-qwen27b"
log_start "P0-2a probe-no-premise-full-qwen27b (Turn-2 only, KG reused)"
python run.py \
    --backend vllm \
    --model "$MODEL_27B" \
    --method structured_enhanced \
    --probe-mode no_premise \
    --tp $TP \
    --name "probe-no-premise-full-qwen27b" \
    2>&1 | tee "$EXP_DIR/probe-no-premise-full-qwen27b.log"

# ---- P0-2b: full-set scrambled_cpdag probe ----
seed_kg "probe-scrambled-full-qwen27b"
log_start "P0-2b probe-scrambled-full-qwen27b (Turn-2 only, KG reused)"
python run.py \
    --backend vllm \
    --model "$MODEL_27B" \
    --method structured_enhanced \
    --probe-mode scrambled_cpdag \
    --tp $TP \
    --name "probe-scrambled-full-qwen27b" \
    2>&1 | tee "$EXP_DIR/probe-scrambled-full-qwen27b.log"

# ---- P1-10a: partial-scramble v-structures only ----
seed_kg "probe-scrambled-vstruct-qwen27b"
log_start "P1-10a probe-scrambled-vstruct-qwen27b (Turn-2 only, KG reused)"
python run.py \
    --backend vllm \
    --model "$MODEL_27B" \
    --method structured_enhanced \
    --probe-mode scrambled_vstruct_only \
    --tp $TP \
    --name "probe-scrambled-vstruct-qwen27b" \
    2>&1 | tee "$EXP_DIR/probe-scrambled-vstruct-qwen27b.log"

# ---- P1-10b: partial-scramble skeleton only ----
seed_kg "probe-scrambled-skeleton-qwen27b"
log_start "P1-10b probe-scrambled-skeleton-qwen27b (Turn-2 only, KG reused)"
python run.py \
    --backend vllm \
    --model "$MODEL_27B" \
    --method structured_enhanced \
    --probe-mode scrambled_skeleton_only \
    --tp $TP \
    --name "probe-scrambled-skeleton-qwen27b" \
    2>&1 | tee "$EXP_DIR/probe-scrambled-skeleton-qwen27b.log"

# ---- P1-10c: partial-scramble directed only ----
seed_kg "probe-scrambled-directed-qwen27b"
log_start "P1-10c probe-scrambled-directed-qwen27b (Turn-2 only, KG reused)"
python run.py \
    --backend vllm \
    --model "$MODEL_27B" \
    --method structured_enhanced \
    --probe-mode scrambled_directed_only \
    --tp $TP \
    --name "probe-scrambled-directed-qwen27b" \
    2>&1 | tee "$EXP_DIR/probe-scrambled-directed-qwen27b.log"

# ---- P0-3: clean --PC-prompt ablation (neutral SYSTEM + neutral Turn-2) ----
# Cannot reuse KG cache: neutral_prompt also changes the Turn-1 system prompt.
log_start "P0-3 ablation-simple-prompt-neutral-qwen27b (full Turn-1+Turn-2)"
python run.py \
    --backend vllm \
    --model "$MODEL_27B" \
    --method structured_enhanced \
    --neutral-prompt \
    --tp $TP \
    --name "ablation-simple-prompt-neutral-qwen27b" \
    2>&1 | tee "$EXP_DIR/ablation-simple-prompt-neutral-qwen27b.log"

# ---- P1-9: 9B --PC-prompt ablation (simple prompt on small model) ----
# method=structured (lowercase) triggers the simple-prompt branch at
# pipeline.py:281; tp=2 keeps the same 2-GPU layout as 27B to avoid
# a vLLM re-init.
log_start "P1-9 ablation-simple-prompt-qwen9b (full Turn-1+Turn-2, 9B)"
python run.py \
    --backend vllm \
    --model "$MODEL_9B" \
    --method structured \
    --tp $TP \
    --name "ablation-simple-prompt-qwen9b" \
    2>&1 | tee "$EXP_DIR/ablation-simple-prompt-qwen9b.log"

echo ""
echo "=========================================================="
echo "[$(date '+%F %T')] All reviewer-chain experiments complete."
echo "=========================================================="
