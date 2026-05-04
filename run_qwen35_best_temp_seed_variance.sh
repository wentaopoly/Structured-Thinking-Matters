#!/usr/bin/env bash
# Qwen3.5-27B version of the Qwen3.6 best-temperature seed-variance experiment.
#
# It runs the n=6 balanced-200 temperature sweep at seed 42, selects the best
# temperature per method by f1_yes, then runs seeds 42/52/62 at that temperature.

set -euo pipefail
cd "$(dirname "$0")"

MODEL="${MODEL:-Qwen/Qwen3.5-27B}"
RUN_PREFIX="${RUN_PREFIX:-qwen35}"
MODEL_LABEL="${MODEL_LABEL:-Qwen3.5}"
DS_SUB="${DS_SUB:-datasets/corr2cause/corr2cause_n6_balanced200.csv}"
TEMPS="${TEMPS:-0 0.7 1.2}"
SEEDS="${SEEDS:-42 52 62}"
BATCH_SIZE="${BATCH_SIZE:-100}"
SAMPLING_FIXED="${SAMPLING_FIXED:---top-p 0.95}"

MAX_LEN="${MAX_LEN:-32768}"
MAX_KG="${MAX_KG:-16384}"
MAX_ANS="${MAX_ANS:-16384}"

SUMMARY_JSON="${SUMMARY_JSON:-experiments/${RUN_PREFIX}-best-temp-seeds-summary.json}"
SUMMARY_MD="${SUMMARY_MD:-experiments/${RUN_PREFIX}-best-temp-seeds-summary.md}"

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

run_exp() {
  local prefix="$1" temp="$2" tag="$3" seed="$4"
  local method name extra
  method=$(method_arg "$prefix")
  name="${RUN_PREFIX}-${prefix}-n6bal200-t${tag}-s${seed}"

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

write_summary() {
  TEMPS_ENV="$TEMPS" SEEDS_ENV="$SEEDS" RUN_PREFIX_ENV="$RUN_PREFIX" \
    MODEL_ENV="$MODEL" MODEL_LABEL_ENV="$MODEL_LABEL" DS_SUB_ENV="$DS_SUB" \
    SUMMARY_JSON_ENV="$SUMMARY_JSON" SUMMARY_MD_ENV="$SUMMARY_MD" \
    .venv/bin/python - <<'PY'
import json
import os
from pathlib import Path

temps = os.environ["TEMPS_ENV"].split()
seeds = os.environ["SEEDS_ENV"].split()
run_prefix = os.environ["RUN_PREFIX_ENV"]
model = os.environ["MODEL_ENV"]
model_label = os.environ["MODEL_LABEL_ENV"]
dataset_path = os.environ["DS_SUB_ENV"]
summary_json = Path(os.environ["SUMMARY_JSON_ENV"])
summary_md = Path(os.environ["SUMMARY_MD_ENV"])


def tag_for_temp(temp: str) -> str:
    return temp.replace(".", "")


def read_eval(path: Path):
    if not path.is_file() or path.stat().st_size == 0:
        return None
    with path.open() as f:
        return json.load(f)


summary = {
    "model": model,
    "run_prefix": run_prefix,
    "selection_metric": "f1_yes",
    "tie_breakers": ["accuracy", "lower_temperature"],
    "dataset_path": dataset_path,
    "methods": {},
}

for prefix in ("baseline", "structured"):
    sweep = []
    for temp in temps:
        tag = tag_for_temp(temp)
        name = f"{run_prefix}-{prefix}-n6bal200-t{tag}-s42"
        ev = read_eval(Path("experiments") / name / "evaluation.json")
        if ev is None:
            sweep.append({
                "name": name,
                "temperature": temp,
                "seed": 42,
                "complete": False,
            })
            continue
        sweep.append({
            "name": name,
            "temperature": temp,
            "seed": 42,
            "complete": True,
            "accuracy": ev.get("accuracy"),
            "f1_yes": ev.get("f1_yes"),
            "precision_yes": ev.get("precision_yes"),
            "recall_yes": ev.get("recall_yes"),
            "f1_weighted": ev.get("f1_weighted"),
            "n_samples": ev.get("n_samples"),
        })

    complete_sweep = [row for row in sweep if row.get("complete")]
    if complete_sweep:
        selected = max(
            complete_sweep,
            key=lambda row: (
                float(row.get("f1_yes") or 0.0),
                float(row.get("accuracy") or 0.0),
                -float(row["temperature"]),
            ),
        )
        selected_temp = selected["temperature"]
        selected_tag = tag_for_temp(selected_temp)
    else:
        selected = None
        selected_temp = None
        selected_tag = None

    seed_results = []
    if selected_temp is not None:
        for seed in seeds:
            name = f"{run_prefix}-{prefix}-n6bal200-t{selected_tag}-s{seed}"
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
        "selected_from": None if selected is None else selected["name"],
        "selected_metrics": selected,
        "seed_results": seed_results,
    }

summary_json.parent.mkdir(parents=True, exist_ok=True)
summary_json.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")

lines = [
    f"# {model_label} Best-Temperature Seed Variance",
    "",
    f"Model: `{model}`",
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
        "| run | temp | complete | F1_yes | accuracy | precision_yes | recall_yes | n |",
        "|---|---:|:---:|---:|---:|---:|---:|---:|",
    ])
    for row in data["temperature_sweep"]:
        if not row.get("complete"):
            lines.append(f"| {row['name']} | {row['temperature']} | no |  |  |  |  |  |")
            continue
        lines.append(
            "| {name} | {temperature} | yes | {f1:.4f} | {acc:.4f} | {prec:.4f} | {rec:.4f} | {n} |".format(
                name=row["name"],
                temperature=row["temperature"],
                f1=float(row.get("f1_yes") or 0.0),
                acc=float(row.get("accuracy") or 0.0),
                prec=float(row.get("precision_yes") or 0.0),
                rec=float(row.get("recall_yes") or 0.0),
                n=row.get("n_samples"),
            )
        )
    if data["selected_temperature"] is None:
        lines.extend(["", "Selected temperature: not available yet.", ""])
        continue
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
  TEMPS_ENV="$TEMPS" PREFIX_ENV="$prefix" RUN_PREFIX_ENV="$RUN_PREFIX" .venv/bin/python - <<'PY'
import json
import os
from pathlib import Path

temps = os.environ["TEMPS_ENV"].split()
prefix = os.environ["PREFIX_ENV"]
run_prefix = os.environ["RUN_PREFIX_ENV"]


def tag_for_temp(temp: str) -> str:
    return temp.replace(".", "")


rows = []
missing = []
for temp in temps:
    tag = tag_for_temp(temp)
    path = Path("experiments") / f"{run_prefix}-{prefix}-n6bal200-t{tag}-s42" / "evaluation.json"
    if not path.is_file() or path.stat().st_size == 0:
        missing.append(str(path))
        continue
    with path.open() as f:
        metrics = json.load(f)
    rows.append((
        float(metrics.get("f1_yes", 0.0)),
        float(metrics.get("accuracy", 0.0)),
        -float(temp),
        temp,
        tag,
    ))

if missing:
    raise SystemExit("missing sweep evaluations:\n" + "\n".join(missing))
best = max(rows)
print(f"{best[3]}\t{best[4]}\t{best[0]:.10f}\t{best[1]:.10f}")
PY
}

main() {
  log "${MODEL_LABEL} best-temp seed-variance started"
  write_summary

  local temp tag prefix selected f1 acc
  for temp in $TEMPS; do
    tag=$(tag_for_temp "$temp")
    run_exp baseline "$temp" "$tag" 42
    write_summary
    run_exp structured "$temp" "$tag" 42
    write_summary
  done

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
