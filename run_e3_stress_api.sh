#!/bin/bash
# E3: GPT-5.4-mini larger-graph stress tests (rebuttal experiment package).
# Mirrors the reported v3 API config (tool_choice=auto, reasoning_effort=high)
# and the 27B stress-test sample counts from paper Table 7 (300/300/168).
#
# Usage:
#   ./run_e3_stress_api.sh            # full run (~2300 API calls)
#   ./run_e3_stress_api.sh --pilot    # 30-sample smoke test per setting first
#
# Credentials: reads .env (LLM_PROXY_BASE_URL / LLM_PROXY_API_KEY), each
# overridable via E3_BASE_URL / E3_API_KEY. If the proxy IP-allowlists this
# machine, set E3_PROXY (e.g. http://127.0.0.1:7890) to route through a local
# network tool. E3_CONCURRENCY overrides max concurrency (default 5).

set -euo pipefail
cd "$(dirname "$0")"

if [[ -f .env ]]; then set -a; source .env; set +a; fi
export LLM_PROXY_BASE_URL="${E3_BASE_URL:-${LLM_PROXY_BASE_URL:?set E3_BASE_URL or .env}}"
export LLM_PROXY_API_KEY="${E3_API_KEY:-${LLM_PROXY_API_KEY:?set E3_API_KEY or .env}}"
if [[ -n "${E3_PROXY:-}" ]]; then
    export https_proxy="$E3_PROXY" http_proxy="$E3_PROXY"
fi
CONCURRENCY="${E3_CONCURRENCY:-5}"
PY=".venv/bin/python"

# Fail fast with a real 1-token completion (the /models route can differ per gateway).
code=$(curl -s -o /dev/null -w "%{http_code}" --max-time 60 \
    "${LLM_PROXY_BASE_URL%/}/v1/chat/completions" \
    -H "Authorization: Bearer $LLM_PROXY_API_KEY" -H "Content-Type: application/json" \
    -d '{"model":"gpt-5.4-mini","messages":[{"role":"user","content":"ok"}],"max_completion_tokens":16}')
if [[ "$code" != "200" ]]; then
    echo "✗ Proxy health check returned HTTP $code (IP allowlist? set E3_PROXY to a local network tool)." >&2
    exit 1
fi
echo "✓ Proxy reachable (concurrency=$CONCURRENCY)"

MODEL="gpt-5.4-mini"
BASE_FLAGS=(
    --backend api
    --model "$MODEL"
    --max-concurrency "$CONCURRENCY"
    --tool-choice auto
    --reasoning-effort high
    --request-timeout 480
    --max-tokens-kg 32768
    --max-tokens-answer 16384
)

if [[ "${1:-}" == "--pilot" ]]; then
    OVERRIDE_SAMPLES=10
    SUFFIX="-pilot"
    echo "▶ Pilot mode: 10 samples per setting"
else
    OVERRIDE_SAMPLES=""
    SUFFIX=""
fi

# E3_STAMP lets a relaunch reuse experiment names: the per-sample checkpoint
# layout resumes completed samples instead of restarting.
STAMP="${E3_STAMP:-$(date +%Y%m%d-%H%M)}"

# setting_name : dataset_csv : n_samples. Instance sets verified identical to
# the paper's 27B stress rows (label sequences match the released results.json):
# n7_pilot300 (300), alarm_n7_pilot.csv (300, NOT the 500-row file), asia_pilot_full (168).
SETTINGS=(
    "n7:datasets/corr2cause_extended/n7_pilot300.csv:300"
    "alarm-n7:datasets/corr2cause_extended/alarm_n7_pilot.csv:300"
    "asia-n8:datasets/corr2cause_extended/asia_pilot_full.csv:168"
)

for spec in "${SETTINGS[@]}"; do
    IFS=':' read -r name csv nsamp <<< "$spec"
    samples="${OVERRIDE_SAMPLES:-$nsamp}"
    for method in baseline_enhanced structured_enhanced; do
        short=${method%_enhanced}
        exp="gpt54mini-${short}-${name}${SUFFIX}-${STAMP}"
        echo ""
        echo "── ${exp} (${samples} samples) ──"
        "$PY" run.py "${BASE_FLAGS[@]}" \
            --method "$method" \
            --dataset-path "$csv" \
            --max-samples "$samples" \
            --name "$exp" \
            2>&1 | tee "experiments/${exp}.log"
    done
done

echo ""
echo "✓ E3 complete. Summaries in ./experiments/gpt54mini-*-${STAMP}/"
