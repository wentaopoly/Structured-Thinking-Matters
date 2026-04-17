#!/bin/bash
# Auto-chain: wait for current Gemma run to finish, then sequentially run
# turn-2 grounding probes and schema-field ablations on 200-sample subsets
# of the standard test set.
#
# Strategy: each probe/ablation experiment reuses the cached CPDAGs from
# structured-v2-full/kg_generation/ — we only need to (re-)run turn 2.
# This keeps each experiment to ~30-60 min (200 samples × thinking).
#
# Launch: nohup bash run_probe_chain.sh > run_probe_chain.log 2>&1 &

set -u
cd /home/nextron/wentao/Structured-Thinking-Matters
PY=".venv/bin/python"
SRC_KG="experiments/structured-v2-full/kg_generation"
WAIT_PID="${WAIT_PID:-1856205}"   # current Gemma PID (override via env)
N=200

log()   { echo "[$(date '+%F %T')] $*"; }
fence() { echo ""; echo "================================================================"; echo "  $*"; echo "================================================================"; }

# ── Wait for the running experiment to finish ─────────────────────────
fence "WAITING for PID $WAIT_PID (current Gemma run)"
while kill -0 "$WAIT_PID" 2>/dev/null; do
    sleep 60
done
log "PID $WAIT_PID is gone. Sleeping 60s for vllm GPU release..."
sleep 60

# ── Helper: copy first N CPDAGs into a new experiment's kg_generation/ ──
prepare_kg_cache() {
    local target_name="$1"
    local target_dir="experiments/$target_name/kg_generation"
    mkdir -p "$target_dir"
    log "Pre-populating CPDAG cache: $target_dir (first $N samples)"
    for i in $(seq 0 $((N-1))); do
        if [ -f "$SRC_KG/sample_${i}.json" ] && [ ! -f "$target_dir/sample_${i}.json" ]; then
            cp "$SRC_KG/sample_${i}.json" "$target_dir/sample_${i}.json"
        fi
    done
}

run_exp() {
    local name="$1"; shift
    fence "RUN: $name  ($*)"
    prepare_kg_cache "$name"
    $PY run.py \
        --model Qwen/Qwen3.5-27B \
        --method structured_enhanced \
        --max-samples $N \
        --name "$name" \
        "$@" \
        2>&1 | tee "experiments/${name}.log"
    log "Finished: $name"
}

# ── Turn-2 grounding probes (2 configs) ──────────────────────────────────
run_exp "probe-no-premise"  --probe-mode no_premise
run_exp "probe-scrambled"   --probe-mode scrambled_cpdag

# ── Schema-field ablation (3 single-field drops) ─────────────────────────
run_exp "ablation-drop-non_adjacent"   --drop-fields non_adjacent
run_exp "ablation-drop-v_structures"   --drop-fields v_structures
run_exp "ablation-drop-undirected"     --drop-fields undirected

# ── Summary table ────────────────────────────────────────────────────────
fence "ALL EXPERIMENTS COMPLETE"
log "Summary of F1 (Yes) on 200-sample subset:"
$PY - <<'EOF'
import json, glob
for path in sorted(glob.glob("experiments/probe-*/evaluation.json") + glob.glob("experiments/ablation-drop-*/evaluation.json")):
    d = json.load(open(path))
    name = path.split("/")[1]
    print(f"  {name:<35} F1={d['f1_yes']*100:>5.2f}  Acc={d['accuracy']*100:>5.2f}  n={d.get('n_samples', '?')}")
EOF
log "Done. Reference: structured-v2-full F1 on full 1162 = 86.36"
