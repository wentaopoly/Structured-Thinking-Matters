#!/usr/bin/env bash
set -euo pipefail

# Read-only completion observer for the already-running seed-62 process.
#
# The original SSH transport closed after the Python runner had been
# reparented to PID 1.  This script never starts, stops, signals, or attaches
# to the runner.  It waits for that exact process to finish, requires the
# declared terminal artifacts, records that the direct parent-owned exit
# status is unavailable, and streams a separate salvage archive.

RUNNER_PID=3852944
VOLATILE_ROOT=/dev/shm/rebuttal-gold128-seed62-nextron-tp2.a5v68c
RUN_DIR="$VOLATILE_ROOT/output/gold_cpdag_decomposition_seed62"
EXPECTED_CMD_FRAGMENT=ray_gold_cpdag_decomposition_20260724.py
OBSERVER_MANIFEST="$VOLATILE_ROOT/transport_salvage_manifest.json"

started_utc="$(date -u -Iseconds)"
initial_ppid="$(ps -o ppid= -p "$RUNNER_PID" | tr -d ' ')"
if [[ "$initial_ppid" != "1" ]]; then
  echo "unexpected_runner_parent:$initial_ppid" >&2
  exit 70
fi

while [[ -r "/proc/$RUNNER_PID/cmdline" ]]; do
  command_line="$(tr '\0' ' ' < "/proc/$RUNNER_PID/cmdline")"
  if [[ "$command_line" != *"$EXPECTED_CMD_FRAGMENT"* ]]; then
    echo "runner_pid_reused_or_command_changed" >&2
    exit 71
  fi
  output_files="$(find "$VOLATILE_ROOT/output" -type f 2>/dev/null | wc -l | tr -d ' ')"
  log_bytes="$(wc -c < "$VOLATILE_ROOT/runner.log" | tr -d ' ')"
  echo "observer_heartbeat_utc=$(date -u -Iseconds) output_files=$output_files log_bytes=$log_bytes" >&2
  sleep 30
done

finished_observed_utc="$(date -u -Iseconds)"
for artifact in frozen_plan.json results.json summary.json tier_decision.json; do
  if [[ ! -s "$RUN_DIR/$artifact" ]]; then
    echo "missing_terminal_artifact:$artifact" >&2
    exit 72
  fi
done

if grep -Eiq '(^|[^a-z])(traceback|fatal|segmentation fault|out of memory|killed)([^a-z]|$)' "$VOLATILE_ROOT/runner.log"; then
  echo "fatal_marker_in_runner_log" >&2
  exit 73
fi

cat > "$OBSERVER_MANIFEST" <<EOF
{
  "schema_version": 1,
  "kind": "orphaned_runner_transport_salvage",
  "runner_pid": $RUNNER_PID,
  "runner_initial_parent_pid": 1,
  "observer_started_utc": "$started_utc",
  "runner_disappearance_observed_utc": "$finished_observed_utc",
  "direct_runner_exit_status_available": false,
  "direct_runner_exit_status_reason": "original_ssh_controller_transport_closed_after_runner_reparented_to_pid1",
  "runner_was_not_signaled_or_restarted": true,
  "terminal_artifacts_required_before_stream": [
    "frozen_plan.json",
    "results.json",
    "summary.json",
    "tier_decision.json"
  ]
}
EOF

echo "terminal_artifacts_present; direct_exit_status_unavailable; streaming_salvage_tar" >&2
tar -C "$VOLATILE_ROOT" -cf - \
  output \
  runner.log \
  transport_salvage_manifest.json
