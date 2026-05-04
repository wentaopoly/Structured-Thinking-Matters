#!/usr/bin/env bash
# GPU watcher: poll nvidia-smi until both GPUs <5 GiB used, then auto-launch
# Qwen3.6-aligned chain in tmux. Robust against ssh disconnects (use setsid).

cd "$(dirname "$0")"

SESSION=qwen36-aligned
THRESHOLD_MIB=5000
POLL_INTERVAL=60

echo "[watcher $(date -Is)] start; polling for GPU free (each card <${THRESHOLD_MIB} MiB)"

while true; do
  out=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits 2>/dev/null)
  m0=$(echo "$out" | sed -n 1p | tr -d ' ')
  m1=$(echo "$out" | sed -n 2p | tr -d ' ')
  if [ -z "$m0" ] || [ -z "$m1" ]; then
    echo "[watcher $(date -Is)] WARNING: nvidia-smi failed; retry"
    sleep "$POLL_INTERVAL"
    continue
  fi
  if [ "$m0" -lt "$THRESHOLD_MIB" ] 2>/dev/null && [ "$m1" -lt "$THRESHOLD_MIB" ] 2>/dev/null; then
    echo "[watcher $(date -Is)] GPU free: gpu0=$m0 MiB, gpu1=$m1 MiB — launching"
    break
  fi
  echo "[watcher $(date -Is)] busy: gpu0=$m0 MiB, gpu1=$m1 MiB; sleep ${POLL_INTERVAL}s"
  sleep "$POLL_INTERVAL"
done

# Idempotency
if tmux has-session -t "$SESSION" 2>/dev/null; then
  echo "[watcher $(date -Is)] $SESSION already running"
  exit 0
fi

sleep 30  # cooldown

echo "[watcher $(date -Is)] launching $SESSION tmux"
tmux new-session -d -s "$SESSION" -c "$PWD" \
  "bash run_qwen36_aligned.sh 2>&1 | tee -a experiments/qwen36-aligned-chain.log"
echo "[watcher $(date -Is)] handoff done; tmux ls:"
tmux ls
