#!/bin/bash
# Rebuttal GPU experiment package (NeurIPS #24223, window before 7/22 reviews).
# Run on a 2x-GPU vLLM machine. Recommended: tmux new-session -d -s rebuttal 'bash rebuttal_gpu_runs.sh'
#
# Stages (see REBUTTAL_PREP_AND_RESUBMISSION_PLAN.md in cpdag-rebuttal-internal):
#   e1  True Paraphrase-OOD split, baseline + structured        (~6h)  [fixes the
#       "Paraphrase-OOD is actually refactorization" naming issue: report BOTH splits]
#   e2  Symmetric self-consistency seeds 72/82, both methods    (~16h) [needed to
#       counter baseline-SC-k3=84.59 vs structured-single=86.36 being n.s.]
#   e4  Structured runs on semantic-variable-name (nv) pilots   (~3h)  [baselines
#       exist at F1 0.25-0.26; sample counts mirror them: 162/300/100]
#
# Usage:
#   bash rebuttal_gpu_runs.sh          # all stages, E1 -> E2 -> E4
#   bash rebuttal_gpu_runs.sh e1 e4    # selected stages only

set -euo pipefail
cd "$(dirname "$0")"

PY=".venv/bin/python"
MODEL="Qwen/Qwen3.5-27B"
PARA_CSV="datasets/perturbation_by_paraphrasing_test.csv"   # committed in this repo (n=2246, 342 pos)

STAGES=("$@")
[[ ${#STAGES[@]} -eq 0 ]] && STAGES=(e1 e2 e4)

run_one() {
    local name=$1; shift
    echo ""
    echo "── ${name}  ($(date)) ──"
    "$PY" run.py --model "$MODEL" "$@" --name "$name" 2>&1 | tee "experiments/${name}.log"
}

for stage in "${STAGES[@]}"; do
case "$stage" in
e1)
    echo "======== E1: true Paraphrase-OOD (n=2246) ========"
    run_one qwen-baseline-paraphrase-true   --method baseline_enhanced   --dataset-path "$PARA_CSV"
    run_one qwen-structured-paraphrase-true --method structured_enhanced --dataset-path "$PARA_CSV"
    ;;
e2)
    echo "======== E2: symmetric self-consistency, seeds 72/82, full ID split ========"
    run_one qwen35-baseline-full-s72   --method baseline_enhanced   --seed 72
    run_one qwen35-structured-full-s72 --method structured_enhanced --seed 72
    run_one qwen35-baseline-full-s82   --method baseline_enhanced   --seed 82
    run_one qwen35-structured-full-s82 --method structured_enhanced --seed 82
    ;;
e4)
    echo "======== E4: structured on semantic-variable-name pilots ========"
    run_one corr2cause-nv-alzheimers-27b-structured     --method structured_enhanced \
        --dataset-path datasets/corr2cause_extended/nv_alzheimers_pilot.csv     --max-samples 162
    run_one corr2cause-nv-covid19-large7-27b-structured --method structured_enhanced \
        --dataset-path datasets/corr2cause_extended/nv_covid19_large_pilot.csv  --max-samples 300
    run_one corr2cause-nv-covid19-small-27b-structured  --method structured_enhanced \
        --dataset-path datasets/corr2cause_extended/nv_covid19_small_pilot.csv  --max-samples 100
    ;;
*)
    echo "unknown stage: $stage (expected e1/e2/e4)" >&2; exit 1;;
esac
done

echo ""
echo "✓ Done ($(date)). Results in ./experiments/<name>/; sync evaluation.json + predictions back for stats."
