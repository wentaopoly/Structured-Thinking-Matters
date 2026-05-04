#!/usr/bin/env bash
# Continue after run_qwen36_aligned.sh:
#   1. wait for the current aligned chain to finish;
#   2. choose the best temperature from the n=6 balanced-200 sweep by f1_yes;
#   3. rerun the same dataset/config at seeds 42, 52, 62;
#   4. record a JSON/Markdown summary under experiments/.
#
# Selection is per method because baseline and structured can peak at different
# temperatures. Ties are broken by accuracy, then by lower temperature.

set -euo pipefail
cd "$(dirname "$0")"

MODEL="${MODEL:-Qwen/Qwen3.6-27B}"
DS_SUB="${DS_SUB:-datasets/corr2cause/corr2cause_n6_balanced200.csv}"
TEMPS="${TEMPS:-0 0.7 1.2}"
SEEDS="${SEEDS:-42 52 62}"
BATCH_SIZE="${BATCH_SIZE:-100}"
SAMPLING_FIXED="${SAMPLING_FIXED:---top-p 0.95}"
WAIT_FOR_ALIGNED="${WAIT_FOR_ALIGNED:-1}"
POLL_INTERVAL="${POLL_INTERVAL:-60}"

MAX_LEN="${MAX_LEN:-32768}"
MAX_KG="${MAX_KG:-16384}"
MAX_ANS="${MAX_ANS:-16384}"

SUMMARY_JSON="${SUMMARY_JSON:-experiments/qwen36-best-temp-seeds-summary.json}"
SUMMARY_MD="${SUMMARY_MD:-experiments/qwen36-best-temp-seeds-summary.md}"

log() {
  echo "[$(date -Is)] $*"
}

tag_for_temp() {
  echo "$1" | tr -d "."
}

method_arg() {
  case "$1" in
    baseline) echo "baseline_enhanced" ;;
    structured) echo "structured_enhanced" ;;
    *) echo "unknown method prefix: $1" >&2; return 1 ;;
  esac
}

wait_for_aligned_chain() {
  if [ "$WAIT_FOR_ALIGNED" != "1" ]; then
    return
  fi

  log "waiting for run_qwen36_aligned.sh to finish"
  while pgrep -u "$USER" -f "bash run_qwen36_aligned.sh" >/dev/null 2>&1; do
    sleep "$POLL_INTERVAL"
  done
  log "run_qwen36_aligned.sh is no longer running"
}

require_temperature_sweep() {
  local missing=()
  local prefix temp tag evj

  for prefix in baseline structured; do
    for temp in $TEMPS; do
      tag=$(tag_for_temp "$temp")
      evj="experiments/qwen36-${prefix}-n6bal200-t${tag}-s42/evaluation.json"
      if [ ! -s "$evj" ]; then
        missing+=("$evj")
      fi
    done
  done

  if [ "${#missing[@]}" -gt 0 ]; then
    log "ABORT: temperature sweep is incomplete; missing evaluation files:"
    for evj in "${missing[@]}"; do
      echo "  - $evj"
    done
    exit 1
  fi
}

write_summary() {
  TEMPS_ENV="$TEMPS" SEEDS_ENV="$SEEDS" SUMMARY_JSON_ENV="$SUMMARY_JSON" SUMMARY_MD_ENV="$SUMMARY_MD" \
    .venv/bin/python - <<'PY'
import json
import os
from pathlib import Path

temps = os.environ["TEMPS_ENV"].split()
seeds = os.environ["SEEDS_ENV"].split()
summary_json = Path(os.environ["SUMMARY_JSON_ENV"])
summary_md = Path(os.environ["SUMMARY_MD_ENV"])


def tag_for_temp(temp: str) -> str:
    return temp.replace(".", "")


def read_eval(path: Path):
    if not path.is_file() or path.stat().st_size == 0:
        return None
    with path.open() as f:
        return json.load(f)


def score_tuple(metrics: dict, temp: str):
    # Higher f1_yes and accuracy are better. Lower temp is the deterministic
    # tie-breaker for exact metric ties.
    return (
        float(metrics.get("f1_yes", 0.0)),
        float(metrics.get("accuracy", 0.0)),
        -float(temp),
    )


summary = {
    "selection_metric": "f1_yes",
    "tie_breakers": ["accuracy", "lower_temperature"],
    "dataset_path": "datasets/corr2cause/corr2cause_n6_balanced200.csv",
    "methods": {},
}

for prefix in ("baseline", "structured"):
    sweep = []
    for temp in temps:
        tag = tag_for_temp(temp)
        name = f"qwen36-{prefix}-n6bal200-t{tag}-s42"
        ev = read_eval(Path("experiments") / name / "evaluation.json")
        if ev is None:
            continue
        sweep.append({
            "name": name,
            "temperature": temp,
            "seed": 42,
            "accuracy": ev.get("accuracy"),
            "f1_yes": ev.get("f1_yes"),
            "precision_yes": ev.get("precision_yes"),
            "recall_yes": ev.get("recall_yes"),
            "f1_weighted": ev.get("f1_weighted"),
            "n_samples": ev.get("n_samples"),
        })

    if not sweep:
        continue

    selected = max(
        sweep,
        key=lambda row: (
            float(row.get("f1_yes") or 0.0),
            float(row.get("accuracy") or 0.0),
            -float(row["temperature"]),
        ),
    )
    selected_temp = selected["temperature"]
    selected_tag = tag_for_temp(selected_temp)

    seed_results = []
    for seed in seeds:
        name = f"qwen36-{prefix}-n6bal200-t{selected_tag}-s{seed}"
        ev = read_eval(Path("experiments") / name / "evaluation.json")
        seed_results.append({
            "name": name,
            "temperature": selected_temp,
            "seed": int(seed),
            "complete": ev is not None,
            "accuracy": None if ev is None else ev.get("accuracy"),
            "f1_yes": None if ev is None else ev.get("f1_yes"),
            "precision_yes": None if ev is None else ev.get("precision_yes"),
            "recall_yes": None if ev is None else ev.get("recall_yes"),
            "f1_weighted": None if ev is None else ev.get("f1_weighted"),
            "n_samples": None if ev is None else ev.get("n_samples"),
        })

    summary["methods"][prefix] = {
        "temperature_sweep": sweep,
        "selected_temperature": selected_temp,
        "selected_from": selected["name"],
        "selected_metrics": selected,
        "seed_results": seed_results,
    }

summary_json.parent.mkdir(parents=True, exist_ok=True)
summary_json.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")

lines = [
    "# Qwen3.6 Best-Temperature Seed Variance",
    "",
    "Selection metric: `f1_yes`; ties: `accuracy`, then lower temperature.",
    "",
]

for prefix, data in summary["methods"].items():
    lines.extend([
        f"## {prefix}",
        "",
        "Temperature sweep at seed 42:",
        "",
        "| run | temp | F1_yes | accuracy | precision_yes | recall_yes | n |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ])
    for row in data["temperature_sweep"]:
        lines.append(
            "| {name} | {temperature} | {f1:.4f} | {acc:.4f} | {prec:.4f} | {rec:.4f} | {n} |".format(
                name=row["name"],
                temperature=row["temperature"],
                f1=float(row.get("f1_yes") or 0.0),
                acc=float(row.get("accuracy") or 0.0),
                prec=float(row.get("precision_yes") or 0.0),
                rec=float(row.get("recall_yes") or 0.0),
                n=row.get("n_samples"),
            )
        )
    lines.extend([
        "",
        f"Selected temperature: `{data['selected_temperature']}` from `{data['selected_from']}`.",
        "",
        "Seed results:",
        "",
        "| run | seed | temp | complete | F1_yes | accuracy | precision_yes | recall_yes | n |",
        "|---|---:|---:|:---:|---:|---:|---:|---:|---:|",
    ])
    for row in data["seed_results"]:
        if row["complete"]:
            lines.append(
                "| {name} | {seed} | {temperature} | yes | {f1:.4f} | {acc:.4f} | {prec:.4f} | {rec:.4f} | {n} |".format(
                    name=row["name"],
                    seed=row["seed"],
                    temperature=row["temperature"],
                    f1=float(row.get("f1_yes") or 0.0),
                    acc=float(row.get("accuracy") or 0.0),
                    prec=float(row.get("precision_yes") or 0.0),
                    rec=float(row.get("recall_yes") or 0.0),
                    n=row.get("n_samples"),
                )
            )
        else:
            lines.append(
                f"| {row['name']} | {row['seed']} | {row['temperature']} | no |  |  |  |  |  |"
            )
    lines.append("")

summary_md.write_text("\n".join(lines) + "\n")
PY
}

select_best_for_method() {
  local prefix="$1"
  TEMPS_ENV="$TEMPS" PREFIX_ENV="$prefix" .venv/bin/python - <<'PY'
import json
import os
from pathlib import Path

temps = os.environ["TEMPS_ENV"].split()
prefix = os.environ["PREFIX_ENV"]


def tag_for_temp(temp: str) -> str:
    return temp.replace(".", "")


rows = []
for temp in temps:
    tag = tag_for_temp(temp)
    path = Path("experiments") / f"qwen36-{prefix}-n6bal200-t{tag}-s42" / "evaluation.json"
    with path.open() as f:
        metrics = json.load(f)
    rows.append((
        float(metrics.get("f1_yes", 0.0)),
        float(metrics.get("accuracy", 0.0)),
        -float(temp),
        temp,
        tag,
    ))

best = max(rows)
print(f"{best[3]}\t{best[4]}\t{best[0]:.10f}\t{best[1]:.10f}")
PY
}

run_exp() {
  local prefix="$1" temp="$2" tag="$3" seed="$4"
  local method name extra
  method=$(method_arg "$prefix")
  name="qwen36-${prefix}-n6bal200-t${tag}-s${seed}"

  if [ -s "experiments/${name}/evaluation.json" ]; then
    log "SKIP $name (already complete)"
    return
  fi

  log "launching $name"
  extra="--dataset-path $DS_SUB --temperature $temp --seed $seed"
  # shellcheck disable=SC2086
  .venv/bin/python run.py \
    --backend vllm \
    --model "$MODEL" \
    --method "$method" \
    --name "$name" \
    --tp 2 \
    --gpu-util 0.88 \
    --max-model-len "$MAX_LEN" \
    --max-tokens-kg "$MAX_KG" \
    --max-tokens-answer "$MAX_ANS" \
    --batch-size "$BATCH_SIZE" \
    $SAMPLING_FIXED \
    $extra \
    2>&1 | tee -a "experiments/${name}.log"
  log "finished $name"
}

main() {
  log "best-temp seed-variance continuation started"
  wait_for_aligned_chain
  require_temperature_sweep

  write_summary

  local prefix selected temp tag f1 acc
  for prefix in baseline structured; do
    selected=$(select_best_for_method "$prefix")
    IFS=$'\t' read -r temp tag f1 acc <<< "$selected"
    log "$prefix best temperature: T=$temp (tag=$tag, f1_yes=$f1, accuracy=$acc)"

    for seed in $SEEDS; do
      run_exp "$prefix" "$temp" "$tag" "$seed"
      write_summary
    done
  done

  write_summary
  log "complete; wrote $SUMMARY_JSON and $SUMMARY_MD"
}

main "$@"
