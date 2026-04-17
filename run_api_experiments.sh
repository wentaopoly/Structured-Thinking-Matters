#!/bin/bash
# Run baseline_enhanced and structured_enhanced on gpt-5.4-mini via the
# proxy at https://llm-proxy.ftai.chat. Writes results under ./experiments/.
#
# Usage:
#   ./run_api_experiments.sh              # full run (1162 samples each)
#   ./run_api_experiments.sh --pilot      # 50-sample pilot first
#
# Requires: .env with LLM_PROXY_BASE_URL and LLM_PROXY_API_KEY.

set -euo pipefail

MODEL="gpt-5.4-mini"
CONCURRENCY=20
BASE_FLAGS=(
    --backend api
    --model "$MODEL"
    --max-concurrency "$CONCURRENCY"
    --max-tokens-kg 8192
    --max-tokens-answer 4096
)

if [[ "${1:-}" == "--pilot" ]]; then
    SAMPLES=50
    SUFFIX="-pilot"
    echo "▶ Pilot mode: $SAMPLES samples each"
else
    SAMPLES=0  # all
    SUFFIX=""
    echo "▶ Full run: all 1162 samples each"
fi

STAMP=$(date +%Y%m%d-%H%M)

echo ""
echo "── [1/2] baseline_enhanced ──"
python run.py "${BASE_FLAGS[@]}" \
    --method baseline_enhanced \
    --max-samples "$SAMPLES" \
    --name "gpt54mini-baseline-enhanced${SUFFIX}-${STAMP}"

echo ""
echo "── [2/2] structured_enhanced ──"
python run.py "${BASE_FLAGS[@]}" \
    --method structured_enhanced \
    --max-samples "$SAMPLES" \
    --name "gpt54mini-structured-enhanced${SUFFIX}-${STAMP}"

echo ""
echo "✓ Done. Summaries in ./experiments/"
