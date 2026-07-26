"""Aggregate Corr2Cause shard outputs back to the original full-ID order."""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path


def _extract_answer(text: str) -> int:
    cleaned = re.sub(r"<think>.*?</think>", "", text or "", flags=re.DOTALL)
    cleaned = re.sub(r"^.*?</think>", "", cleaned, flags=re.DOTALL)
    cleaned = re.sub(r"<tool_call>.*?</tool_call>", "", cleaned, flags=re.DOTALL).strip()
    for haystack in (cleaned, text or ""):
        matches = list(re.finditer(r"Answer:\s*(Yes|No)\b", haystack, re.IGNORECASE))
        if matches:
            return 1 if matches[-1].group(1).lower() == "yes" else 0
    last_pos = {"yes": -1, "no": -1}
    for m in re.finditer(r"\b(yes|no)\b", cleaned, re.IGNORECASE):
        last_pos[m.group(1).lower()] = m.start()
    return 1 if last_pos["yes"] > last_pos["no"] else 0


def _metrics(labels: list[int], predictions: list[int]) -> dict:
    tn = sum(1 for y, p in zip(labels, predictions) if y == 0 and p == 0)
    fp = sum(1 for y, p in zip(labels, predictions) if y == 0 and p == 1)
    fn = sum(1 for y, p in zip(labels, predictions) if y == 1 and p == 0)
    tp = sum(1 for y, p in zip(labels, predictions) if y == 1 and p == 1)
    n = len(labels)
    return {
        "n_samples": n,
        "accuracy": ((tp + tn) / n) if n else 0.0,
        "f1_yes": (2 * tp / (2 * tp + fp + fn)) if (2 * tp + fp + fn) else 0.0,
        "precision_yes": (tp / (tp + fp)) if (tp + fp) else 0.0,
        "recall_yes": (tp / (tp + fn)) if (tp + fn) else 0.0,
        "confusion_matrix": [[tn, fp], [fn, tp]],
        "label_dist": {"true_no": tn + fp, "true_yes": fn + tp},
        "pred_dist": {"pred_no": tn + fn, "pred_yes": fp + tp},
    }


def _load_shard_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--shard-dir", required=True)
    parser.add_argument(
        "--experiment-root",
        default="experiments",
        help="Directory containing one experiment folder per shard.",
    )
    parser.add_argument("--name-prefix", required=True)
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()

    shard_dir = Path(args.shard_dir)
    experiment_root = Path(args.experiment_root)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    by_orig: dict[int, dict[str, int]] = {}
    shard_summaries = []
    for shard_csv in sorted(shard_dir.glob("shard_*.csv")):
        shard_id = shard_csv.stem.split("_")[-1]
        exp_dir = experiment_root / f"{args.name_prefix}-shard{shard_id}"
        rows = _load_shard_rows(shard_csv)
        completed = 0
        for local_idx, row in enumerate(rows):
            answer_path = exp_dir / "final_answers" / f"sample_{local_idx}.txt"
            if not answer_path.exists():
                continue
            orig_index = int(row["orig_index"])
            by_orig[orig_index] = {
                "label": int(row["label"]),
                "prediction": _extract_answer(answer_path.read_text(errors="replace")),
                "num_variables": int(row["num_variables"]),
            }
            completed += 1
        shard_summaries.append(
            {
                "shard": shard_id,
                "csv": str(shard_csv),
                "experiment_dir": str(exp_dir),
                "rows": len(rows),
                "completed": completed,
            }
        )

    indices = sorted(by_orig)
    labels = [by_orig[i]["label"] for i in indices]
    predictions = [by_orig[i]["prediction"] for i in indices]
    num_variables = [by_orig[i]["num_variables"] for i in indices]
    results = {
        "orig_indices": indices,
        "labels": labels,
        "predictions": predictions,
        "num_variables": num_variables,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2))
    evaluation = _metrics(labels, predictions)
    evaluation["completed_indices"] = len(indices)
    evaluation["missing_indices"] = [i for i in range(1162) if i not in by_orig]
    evaluation["shards"] = shard_summaries
    (out_dir / "evaluation.json").write_text(json.dumps(evaluation, indent=2, sort_keys=True))
    print(json.dumps(evaluation, indent=2, sort_keys=True))
    return 0 if len(indices) == 1162 else 2


if __name__ == "__main__":
    raise SystemExit(main())
