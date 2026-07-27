#!/usr/bin/env bash
# Local persistent controller. Start through nohup; stdout/stderr is the controller log.
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
REMOTE_ROOT="/dev/shm/rebuttal-gold-cpdag-turn2-no-premise-seed62-tp2-${STAMP}-$$"
REMOTE_SOURCE="$REMOTE_ROOT/source"
LOCAL_SOURCE_TAR=/private/tmp/nextron_gold_cpdag_turn2_no_premise_seed62_tp2_20260727.source.tar
LOCAL_RESULT_TAR=/private/tmp/nextron_gold_cpdag_turn2_no_premise_seed62_tp2_20260727.tar
cd "$REPO_ROOT"
[ ! -e "$LOCAL_SOURCE_TAR" ] || { echo "refusing_to_overwrite_existing_source_tar=$LOCAL_SOURCE_TAR" >&2; exit 72; }
[ ! -e "$LOCAL_RESULT_TAR" ] || { echo "refusing_to_overwrite_existing_result_tar=$LOCAL_RESULT_TAR" >&2; exit 73; }
tar -C "$REPO_ROOT" -cf "$LOCAL_SOURCE_TAR" analysis/validate_gold_cpdag_turn2_no_premise_20260726.py analysis/oracle_cpdag_id.json datasets/corr2cause/test.csv scripts/ray_gold_cpdag_turn2_no_premise_20260726.py scripts/ray_gold_cpdag_decomposition_20260724.py scripts/run_gold_cpdag_turn2_no_premise_nextron_seed62_20260727.sh src experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62/results.json experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62/frozen_plan.json experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62/summary.json experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62/tier_decision.json experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62_validation.json experiments/rebuttal_20260726/gold_cpdag_decomposition/GOLD_SEED62_NEXTRON_TURN2_NO_PREMISE_PRELIVE_AMENDMENT_20260727.md experiments/rebuttal_20260726/gold_cpdag_decomposition/gold-cpdag-turn2-no-premise-nextron-seed62-tp2-n128-20260727.launch.json
echo "controller_started_utc=$(date -u -Iseconds) remote_root=$REMOTE_ROOT source_tar=$LOCAL_SOURCE_TAR" >&2
gpu_apps="$(ssh -o BatchMode=yes -o ConnectTimeout=15 nextron 'nvidia-smi --query-compute-apps=pid --format=csv,noheader,nounits 2>/dev/null | sed "/^$/d"')"
gpu_state="$(ssh -o BatchMode=yes -o ConnectTimeout=15 nextron 'nvidia-smi --query-gpu=index,name,memory.used,utilization.gpu --format=csv,noheader,nounits')"
our_runners="$(ssh -o BatchMode=yes -o ConnectTimeout=15 nextron 'pgrep -af "[r]ay_gold_cpdag_turn2_no_premise|[r]un_gold_cpdag_turn2_no_premise" || true')"
echo "gpu_start_gate=$gpu_state gpu_compute_pids=${gpu_apps:-none} existing_project_runners=${our_runners:-none}" >&2
[ -z "$gpu_apps" ] || { echo "refusing_to_start: existing GPU compute process(es)" >&2; exit 70; }
[ -z "$our_runners" ] || { echo "refusing_to_start: existing no-premise project runner(s)" >&2; exit 71; }
ssh -o BatchMode=yes -o ConnectTimeout=15 nextron "mkdir -p '$REMOTE_SOURCE'"
ssh -o BatchMode=yes -o ConnectTimeout=15 nextron "tar -xf - -C '$REMOTE_SOURCE'" < "$LOCAL_SOURCE_TAR"
echo "remote_stage_complete=$REMOTE_SOURCE" >&2
ssh -o BatchMode=yes -o ServerAliveInterval=30 -o ServerAliveCountMax=6 nextron "SOURCE_ROOT_OVERRIDE='$REMOTE_SOURCE' bash '$REMOTE_SOURCE/scripts/run_gold_cpdag_turn2_no_premise_nextron_seed62_20260727.sh'" > "$LOCAL_RESULT_TAR"
echo "controller_terminal_utc=$(date -u -Iseconds) archive=$LOCAL_RESULT_TAR sha256=$(sha256sum "$LOCAL_RESULT_TAR" | awk '{print $1}')" >&2
