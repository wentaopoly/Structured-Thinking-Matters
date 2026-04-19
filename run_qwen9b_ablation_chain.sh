#!/bin/bash
# Two parallel chains for Qwen3.5-9B ablations:
#   GPU 0: waits for qwen9b-baseline to finish, then runs 2 structured ablations
#   GPU 1: waits for qwen9b-structured to finish, then runs 1 baseline ablation
#
# Together they keep both GPUs busy after the main 9B chain releases each one.
#
# Launch: nohup bash run_qwen9b_ablation_chain.sh > run_qwen9b_ablation_chain.log 2>&1 &

set -u
cd /home/nextron/wentao/Structured-Thinking-Matters
PY=".venv/bin/python"
PID_BASE_RUNNING="${PID_BASE_RUNNING:-1933042}"     # qwen9b-baseline-standard
PID_STRUCT_RUNNING="${PID_STRUCT_RUNNING:-1933044}" # qwen9b-structured-standard

log()   { echo "[$(date '+%F %T')] [main] $*"; }
fence() { echo ""; echo "================================================================"; echo "  $*"; echo "================================================================"; }

# ── GPU 0 chain (sequential): wait baseline → 2 structured ablations ────
gpu0_chain() {
    echo "[$(date '+%F %T')] [gpu0] WAITING for baseline PID $PID_BASE_RUNNING"
    while kill -0 "$PID_BASE_RUNNING" 2>/dev/null; do sleep 60; done
    echo "[$(date '+%F %T')] [gpu0] Baseline released. Sleep 60s for vllm cleanup..."
    sleep 60

    for spec in \
        "qwen9b-structured-no-thinking|--method structured_enhanced --no-thinking" \
        "qwen9b-structured-no-constrained|--method structured_enhanced --no-constrained"
    do
        name="${spec%%|*}"
        flags="${spec##*|}"
        echo ""
        echo "================================================================"
        echo "  [gpu0] RUN: $name  ($flags)"
        echo "================================================================"
        CUDA_VISIBLE_DEVICES=0 $PY run.py \
            --backend vllm \
            --model Qwen/Qwen3.5-9B \
            --tp 1 \
            --gpu-util 0.85 \
            --name "$name" \
            $flags \
            > "experiments/${name}.log" 2>&1
        echo "[$(date '+%F %T')] [gpu0] Finished: $name"
    done
    echo "[$(date '+%F %T')] [gpu0] Both ablations done."
}

# ── GPU 1 chain: wait structured → 1 baseline ablation ──────────────────
gpu1_chain() {
    echo "[$(date '+%F %T')] [gpu1] WAITING for structured PID $PID_STRUCT_RUNNING"
    while kill -0 "$PID_STRUCT_RUNNING" 2>/dev/null; do sleep 60; done
    echo "[$(date '+%F %T')] [gpu1] Structured released. Sleep 60s for vllm cleanup..."
    sleep 60

    name="qwen9b-baseline-no-thinking"
    echo ""
    echo "================================================================"
    echo "  [gpu1] RUN: $name"
    echo "================================================================"
    CUDA_VISIBLE_DEVICES=1 $PY run.py \
        --backend vllm \
        --model Qwen/Qwen3.5-9B \
        --method baseline_enhanced \
        --no-thinking \
        --tp 1 \
        --gpu-util 0.85 \
        --name "$name" \
        > "experiments/${name}.log" 2>&1
    echo "[$(date '+%F %T')] [gpu1] Finished: $name"
}

fence "STARTING parallel ablation chains"
log "Will use GPU 0 (after baseline) for: structured-no-thinking, structured-no-constrained"
log "Will use GPU 1 (after structured) for: baseline-no-thinking"

gpu0_chain &
PID_GPU0=$!
gpu1_chain &
PID_GPU1=$!

log "GPU 0 chain PID: $PID_GPU0"
log "GPU 1 chain PID: $PID_GPU1"

wait $PID_GPU0 $PID_GPU1
log "Both GPU chains complete."

# ── Final summary table ──────────────────────────────────────────────────
fence "QWEN 9B FACTORIAL RESULTS (model × method × thinking × constrained)"
$PY - <<'EOF'
import json
from pathlib import Path

experiments = [
    ("qwen9b-baseline-standard",            "baseline + thinking"),
    ("qwen9b-baseline-no-thinking",         "baseline - thinking"),
    ("qwen9b-structured-standard",          "structured + thinking + constrained"),
    ("qwen9b-structured-no-thinking",       "structured - thinking + constrained"),
    ("qwen9b-structured-no-constrained",    "structured + thinking - constrained"),
]
print(f"  {'Experiment':<38} {'Configuration':<42} {'F1':>6}  {'Acc':>6}")
print("-" * 100)
for name, label in experiments:
    p = Path(f"experiments/{name}/evaluation.json")
    if p.exists():
        d = json.load(open(p))
        print(f"  {name:<38} {label:<42} {d['f1_yes']*100:>6.2f}  {d['accuracy']*100:>6.2f}")
    else:
        print(f"  {name:<38} {label:<42}   --       --")

print("\n  Reference (Qwen 27B, full 1162):")
print("    baseline_enhanced            F1 = 73.00")
print("    structured_enhanced (full)   F1 = 86.36   (Δ = +13.36)")
print("\n  Reference (Gemma 31B, full 1162):")
print("    baseline_enhanced            F1 = 85.38")
print("    structured_enhanced          F1 = 87.39   (Δ = +2.01)")
EOF
log "All Qwen 9B chains complete."
