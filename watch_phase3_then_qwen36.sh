#!/usr/bin/env bash
# Watcher (post-codex-review v2): poll until phase3-27b tmux session exits,
# verify all 3 pilot evaluation.json files are FRESH (mtime > watcher start),
# wait for vLLM/python processes to release GPUs, then auto-launch the
# qwen3.6 n=6 chain in a fresh tmux session.
#
# Run as:
#   nohup bash watch_phase3_then_qwen36.sh > watcher.log 2>&1 &
#
# Aborts (does NOT launch qwen3.6) if any pilot did not produce a fresh
# evaluation.json — leaves manual investigation as the next step.

set -euo pipefail
cd "$(dirname "$0")"

PHASE3_SESSION=phase3-27b
QWEN36_SESSION=qwen36-chain
PILOTS=(
  corr2cause-n7-27b-structured
  corr2cause-alarm-n7-27b-structured
  corr2cause-asia-27b-structured
)
WATCHER_START_EPOCH=$(date +%s)
echo "[watcher $(date -Is)] start (epoch=$WATCHER_START_EPOCH); waiting for tmux session $PHASE3_SESSION to end"

while tmux has-session -t "$PHASE3_SESSION" 2>/dev/null; do
  sleep 60
done
echo "[watcher $(date -Is)] $PHASE3_SESSION session ended"

# Wait for any remaining python run.py / vllm worker processes to exit so
# the GPUs are actually free before launching the next chain.
for i in $(seq 1 30); do
  if ! pgrep -f "python run.py" >/dev/null 2>&1 \
     && ! pgrep -f "VLLM::Worker" >/dev/null 2>&1; then
    echo "[watcher $(date -Is)] python/vllm processes cleared"
    break
  fi
  if [ "$i" -eq 30 ]; then
    echo "[watcher $(date -Is)] WARNING: python/vllm still running after 5 min wait — proceeding anyway"
  fi
  sleep 10
done

# Freshness check: each pilot evaluation.json must exist AND have mtime > WATCHER_START_EPOCH.
# This protects against stale leftover artifacts from prior runs.
missing=()
for run in "${PILOTS[@]}"; do
  evj="experiments/$run/evaluation.json"
  if [ ! -s "$evj" ]; then
    missing+=("$run (no evaluation.json)")
    continue
  fi
  mtime=$(stat -c %Y "$evj")
  if [ "$mtime" -lt "$WATCHER_START_EPOCH" ]; then
    missing+=("$run (stale evaluation.json: mtime=$mtime < watcher_start=$WATCHER_START_EPOCH)")
  fi
done
if [ "${#missing[@]}" -gt 0 ]; then
  echo "[watcher $(date -Is)] ABORT: pilots not fresh-completed:"
  for m in "${missing[@]}"; do echo "  - $m"; done
  echo "[watcher $(date -Is)] qwen3.6 chain NOT launched; investigate before manual launch"
  exit 1
fi
echo "[watcher $(date -Is)] all 3 pilots have FRESH evaluation.json"

# Avoid double-launch if a previous watcher already started it
if tmux has-session -t "$QWEN36_SESSION" 2>/dev/null; then
  echo "[watcher $(date -Is)] $QWEN36_SESSION already running; nothing to do"
  exit 0
fi

# Cooldown for any final GPU memory release
sleep 30

echo "[watcher $(date -Is)] launching qwen3.6 chain in tmux session $QWEN36_SESSION"
tmux new-session -d -s "$QWEN36_SESSION" -c "$PWD" \
  "bash run_qwen36_n6.sh 2>&1 | tee -a experiments/qwen36-chain.log"

echo "[watcher $(date -Is)] handoff complete; tmux ls:"
tmux ls
