#!/usr/bin/env bash
# H100 worker entrypoint.  It executes one complete item shard (all four arms).
set -euo pipefail
: "${MODEL_PATH:?MODEL_PATH is required}" "${OUT:?OUT is required}" "${SHARD_INDEX:?SHARD_INDEX is required}"
: "${CUDA_VISIBLE_DEVICES:?set exactly one released H100 logical device}"
: "${RUNTIME_FINGERPRINT:?bind the immediate attested compiler/CUDA/vLLM runtime fingerprint}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python}"
exec "$PYTHON_BIN" "$ROOT/scripts/ray_seed62_turn2_factorial_h100_20260727.py" \
  --source-results "$ROOT/experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62/results.json" \
  --source-plan "$ROOT/experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62/frozen_plan.json" \
  --source-validation "$ROOT/experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62_validation.json" \
  --expected-source-sha256 f3eb2a5427cf6c768a058d4f9a2aed352053db9ce8ea8fed75f248093d8a8ae4 \
  --expected-plan-sha256 e311077f59d08ed9232394261d479caad717de658fe661d054301cdf92d8db90 \
  --expected-source-validation-sha256 fdadab607fc2ce233ec288d5fd6ba33a7979174d564f72f58d5d90f8b57cac98 \
  --model-path "$MODEL_PATH" --model-revision fc05daec18b0a78c049392ed2e771dde82bdf654 --seed 62 --tp 1 --num-shards 2 --shard-index "$SHARD_INDEX" --runtime-fingerprint "$RUNTIME_FINGERPRINT" --out "$OUT"
