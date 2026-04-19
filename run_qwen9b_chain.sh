#!/bin/bash
# Wait for the current probe/ablation chain to finish, then launch
# Qwen3.5-9B baseline_enhanced AND structured_enhanced in parallel,
# one on each GPU (tp=1).
#
# Launch: nohup bash run_qwen9b_chain.sh > run_qwen9b_chain.log 2>&1 &

set -u
cd /home/nextron/wentao/Structured-Thinking-Matters
PY=".venv/bin/python"
WAIT_PID="${WAIT_PID:-1872920}"  # current probe-chain PID

log()   { echo "[$(date '+%F %T')] $*"; }
fence() { echo ""; echo "================================================================"; echo "  $*"; echo "================================================================"; }

# ── Wait for probe/ablation chain to release the GPUs ───────────────────
fence "WAITING for probe-chain PID $WAIT_PID"
while kill -0 "$WAIT_PID" 2>/dev/null; do
    sleep 60
done
log "PID $WAIT_PID is gone. Sleeping 90s for vllm GPU release..."
sleep 90

# ── Launch both 9B runs in parallel, one per GPU ────────────────────────
fence "LAUNCHING Qwen3.5-9B baseline_enhanced (GPU 0) + structured_enhanced (GPU 1)"

CUDA_VISIBLE_DEVICES=0 $PY run.py \
    --backend vllm \
    --model Qwen/Qwen3.5-9B \
    --method baseline_enhanced \
    --tp 1 \
    --gpu-util 0.85 \
    --name qwen9b-baseline-standard \
    > experiments/qwen9b-baseline-standard.log 2>&1 &
PID_BASE=$!
log "Baseline launched (GPU 0): PID $PID_BASE → experiments/qwen9b-baseline-standard.log"

CUDA_VISIBLE_DEVICES=1 $PY run.py \
    --backend vllm \
    --model Qwen/Qwen3.5-9B \
    --method structured_enhanced \
    --tp 1 \
    --gpu-util 0.85 \
    --name qwen9b-structured-standard \
    > experiments/qwen9b-structured-standard.log 2>&1 &
PID_STRUCT=$!
log "Structured launched (GPU 1): PID $PID_STRUCT → experiments/qwen9b-structured-standard.log"

# ── Wait for both ────────────────────────────────────────────────────────
log "Waiting for both 9B runs to complete..."
wait $PID_BASE $PID_STRUCT
log "Both 9B runs finished."

# ── Summary ──────────────────────────────────────────────────────────────
fence "QWEN 9B RESULTS"
$PY - <<'EOF'
import json
for name in ("qwen9b-baseline-standard", "qwen9b-structured-standard"):
    p = f"experiments/{name}/evaluation.json"
    try:
        d = json.load(open(p))
        print(f"  {name:<32}  F1={d['f1_yes']*100:>5.2f}  Acc={d['accuracy']*100:>5.2f}  n={d.get('n_samples', '?')}")
    except FileNotFoundError:
        print(f"  {name:<32}  (no evaluation.json)")
print()
print("Reference (full 1162-sample test):")
print("  Qwen 27B baseline_enhanced       F1 = 73.00")
print("  Qwen 27B structured-v2-full      F1 = 86.36   (Δ = +13.36)")
print("  Gemma 31B baseline_enhanced      F1 = 85.38")
print("  Gemma 31B structured (no constr) F1 = 87.39   (Δ = +2.01)")
print("  GPT-5.4-mini baseline_enhanced   F1 = 85.39")
EOF
log "Done."
