#!/usr/bin/env bash
# Remote half of the independent Nextron seed62 matched graph x no-premise run.
set -euo pipefail
SOURCE_ROOT="${SOURCE_ROOT_OVERRIDE:?SOURCE_ROOT_OVERRIDE is required}"
PYTHON_BIN=/home/nextron/wentao/Structured-Thinking-Matters/.venv/bin/python
MODEL_REVISION=fc05daec18b0a78c049392ed2e771dde82bdf654
EXPECTED_SOURCE_SHA256=f3eb2a5427cf6c768a058d4f9a2aed352053db9ce8ea8fed75f248093d8a8ae4
EXPECTED_PLAN_SHA256=e311077f59d08ed9232394261d479caad717de658fe661d054301cdf92d8db90
EXPECTED_CONFIG_SHA256=f8d190c5b89c1521220f935d2567a587d6e291ed69066a45a106560b05a2174c
EXPECTED_INDEX_SHA256=b3737e9d00bda0e37f0b873629d98bf9b407bef35735b9193c23d9844bcc96a6
EXPECTED_RENDER_SHA256=e765d4e587427a59ac443da8ad3cd9fac426e0e90bcd777fd070e7a83217cd94
CONFIG_SNAPSHOT="/home/nextron/.cache/huggingface/hub/models--Qwen--Qwen3.5-27B/snapshots/$MODEL_REVISION"
WEIGHT_SNAPSHOT="/home/nextron/wentao/hf_models/models--Qwen--Qwen3.5-27B/snapshots/$MODEL_REVISION"
VOLATILE_ROOT="$(mktemp -d /dev/shm/rebuttal-gold-cpdag-turn2-no-premise-seed62-tp2.XXXXXX)"
MODEL_SNAPSHOT="$VOLATILE_ROOT/Qwen--Qwen3.5-27B--$MODEL_REVISION"
VOLATILE_HF_CACHE="$VOLATILE_ROOT/hf-cache"
OUT="$VOLATILE_ROOT/output/gold_cpdag_turn2_no_premise_seed62"
PREPARED="$VOLATILE_ROOT/prepared"
cleanup_and_archive() { local code="$1"; printf '%s\n' "$code" > "$VOLATILE_ROOT/runner_exit_code.txt"; echo "runner_exit=$code finished_utc=$(date -u -Iseconds)" >&2; tar -C "$VOLATILE_ROOT" -cf - output prepared runner.log runner_exit_code.txt; return "$code"; }
mkdir -p "$VOLATILE_ROOT/output" "$VOLATILE_ROOT/tmp" "$VOLATILE_HF_CACHE" "$MODEL_SNAPSHOT"
for source_file in "$CONFIG_SNAPSHOT"/* "$WEIGHT_SNAPSHOT"/*; do base="$(basename "$source_file")"; [ -e "$MODEL_SNAPSHOT/$base" ] || ln -s "$(readlink -f "$source_file")" "$MODEL_SNAPSHOT/$base"; done
check_hash() { local expected="$1" path="$2" actual; actual="$(sha256sum "$path" | awk '{print $1}')"; [ "$actual" = "$expected" ] || { echo "hash_mismatch path=$path expected=$expected actual=$actual" >&2; exit 64; }; }
cd "$SOURCE_ROOT"
check_hash "$EXPECTED_SOURCE_SHA256" experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62/results.json
check_hash "$EXPECTED_PLAN_SHA256" experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62/frozen_plan.json
check_hash 9012fc243db5d04314551601d31598f9aca15b64d6baf741627c7434b56f2dee scripts/ray_gold_cpdag_turn2_no_premise_20260726.py
check_hash 2bb61eeae21d1094834c9472b19568b6c3847d0e01d624bdc4ba549e38eb6597 analysis/validate_gold_cpdag_turn2_no_premise_20260726.py
check_hash 85f7df436c3e833be3a597c908d3fc670af794c21cbab8fc3c804e98d675d097 scripts/ray_gold_cpdag_decomposition_20260724.py
check_hash "$EXPECTED_CONFIG_SHA256" "$MODEL_SNAPSHOT/config.json"
check_hash "$EXPECTED_INDEX_SHA256" "$MODEL_SNAPSHOT/model.safetensors.index.json"
echo "volatile_root=$VOLATILE_ROOT" >&2; echo "started_utc=$(date -u -Iseconds)" >&2
common=(--source-results experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62/results.json --source-plan experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62/frozen_plan.json --expected-source-sha256 "$EXPECTED_SOURCE_SHA256" --expected-plan-sha256 "$EXPECTED_PLAN_SHA256" --model-path "$MODEL_SNAPSHOT" --model-revision "$MODEL_REVISION" --seed 62 --batch-size 4 --tp 2)
run_env=(CUDA_VISIBLE_DEVICES=0,1 REBUTTAL_UV_ENV=/home/nextron/wentao/Structured-Thinking-Matters/.venv HF_HOME="$VOLATILE_ROOT/hf-home" HF_HUB_CACHE="$VOLATILE_HF_CACHE" HUGGINGFACE_HUB_CACHE="$VOLATILE_HF_CACHE" QWEN_DOWNLOAD_DIR=/home/nextron/wentao/hf_models HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 VLLM_USE_V1=0 PYTHONDONTWRITEBYTECODE=1 TMPDIR="$VOLATILE_ROOT/tmp" XDG_CACHE_HOME="$VOLATILE_ROOT/cache" VLLM_CACHE_ROOT="$VOLATILE_ROOT/vllm-cache" TORCHINDUCTOR_CACHE_DIR="$VOLATILE_ROOT/torchinductor" TRITON_CACHE_DIR="$VOLATILE_ROOT/triton")
env "${run_env[@]}" "$PYTHON_BIN" scripts/ray_gold_cpdag_turn2_no_premise_20260726.py "${common[@]}" --out "$PREPARED" --prepare-only >&2
set +e
prepared_validation="$(env PYTHONDONTWRITEBYTECODE=1 "$PYTHON_BIN" analysis/validate_gold_cpdag_turn2_no_premise_20260726.py --out "$PREPARED" 2>&1)"; prepared_status=$?
set -e
echo "prepared_validator_status=$prepared_status prepared_validator=$prepared_validation" >&2
[ "$prepared_status" -eq 1 ] || { echo "prepared validator must return expected no_results status 1" >&2; exit 65; }
PREPARED="$PREPARED" EXPECTED_RENDER_SHA256="$EXPECTED_RENDER_SHA256" "$PYTHON_BIN" - <<'PY' >&2
import json, os
from pathlib import Path
m=json.loads((Path(os.environ['PREPARED'])/'frozen_manifest.json').read_text())
assert m['render_message_sha256']==os.environ['EXPECTED_RENDER_SHA256']
assert m['arm_prompt_counts']=={'predicted_graph':122,'gold_graph':128,'total_first_round':250}
assert m['ordered_ids_sha256']=='993059e8bea620209446cd5ecf17ce114eb9db4df2334b438e1d8b80ee91fce5'
assert m['model']['config_sha256']=='f8d190c5b89c1521220f935d2567a587d6e291ed69066a45a106560b05a2174c'
assert m['model']['weight_index_sha256']=='b3737e9d00bda0e37f0b873629d98bf9b407bef35735b9193c23d9844bcc96a6'
print('prepared_manifest_frozen_and_matched=true')
PY
env "${run_env[@]}" "$PYTHON_BIN" scripts/ray_gold_cpdag_turn2_no_premise_20260726.py "${common[@]}" --out "$OUT" > "$VOLATILE_ROOT/runner.log" 2>&1 &
runner_pid=$!; echo "runner_pid=$runner_pid" >&2
while kill -0 "$runner_pid" 2>/dev/null; do sleep 30; output_files="$(find "$OUT" -type f 2>/dev/null | wc -l | tr -d ' ')"; log_bytes="$(wc -c < "$VOLATILE_ROOT/runner.log" | tr -d ' ')"; echo "heartbeat_utc=$(date -u -Iseconds) output_files=$output_files log_bytes=$log_bytes" >&2; done
set +e; wait "$runner_pid"; runner_exit=$?; set -e
cleanup_and_archive "$runner_exit"
