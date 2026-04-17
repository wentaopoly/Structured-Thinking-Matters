"""Evaluate a partial experiment run.

Use case: an experiment was killed before producing results.json, but
some sample_i.txt files exist in final_answers/. This script:
  1. Loads the dataset (CSV or HF) the experiment was run on
  2. For each sample_i.txt present, extracts the model's prediction
  3. Pairs with label_i from row i of the dataset (same order as Pipeline.load_data)
  4. Writes results.json + evaluation.json on the partial subset

Usage:
    python analysis/evaluate_partial.py \\
        --experiment-dir experiments/qwen-baseline-paraph \\
        --dataset-path /path/to/test.csv
"""

import argparse
import json
import re
from pathlib import Path

import pandas as pd

from src.evaluate import compute_metrics, compute_metrics_by_complexity, extract_answer


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--experiment-dir", required=True)
    p.add_argument("--dataset-path", required=True, help="CSV path used at training time")
    args = p.parse_args()

    exp = Path(args.experiment_dir)
    ans_dir = exp / "final_answers"
    if not ans_dir.exists():
        raise SystemExit(f"No final_answers/ in {exp}")

    # ── load dataset, applying same transforms as Pipeline.load_data ──
    df = pd.read_csv(args.dataset_path)
    df = df.rename(columns={"input": "question"})
    if df["label"].max() > 1:
        n_before = df["label"].value_counts().to_dict()
        df["label"] = (df["label"] == 1).astype(int)
        print(f"Binarized labels: {n_before} → "
              f"{{0: {(df['label']==0).sum()}, 1: {(df['label']==1).sum()}}}")
    if "num_variables" not in df.columns:
        def _parse_nvars(text):
            m = re.search(r"(\d+) variables?", text)
            return int(m.group(1)) if m else 0
        df["num_variables"] = df["question"].apply(_parse_nvars)

    # ── pair sample files with labels ──
    sample_files = sorted(
        ans_dir.glob("sample_*.txt"),
        key=lambda f: int(f.stem.split("_")[1]),
    )
    indices, labels, predictions, num_vars = [], [], [], []
    for f in sample_files:
        idx = int(f.stem.split("_")[1])
        if idx >= len(df):
            continue
        text = f.read_text()
        pred = extract_answer(text)
        indices.append(idx)
        labels.append(int(df.iloc[idx]["label"]))
        predictions.append(pred)
        num_vars.append(int(df.iloc[idx]["num_variables"]))

    print(f"Evaluated {len(indices)}/{len(df)} samples "
          f"(indices {indices[0]}–{indices[-1]})")

    # ── compute & save ──
    results = {
        "predictions": predictions,
        "labels": labels,
        "num_variables": num_vars,
        "indices": indices,
        "partial": True,
        "n_total_dataset": len(df),
    }
    (exp / "results.json").write_text(json.dumps(results, indent=2))

    metrics = compute_metrics(labels, predictions)
    metrics["partial"] = True
    metrics["n_evaluated"] = len(labels)
    metrics["n_total_dataset"] = len(df)
    if num_vars:
        metrics["by_complexity"] = {
            str(k): v
            for k, v in compute_metrics_by_complexity(labels, predictions, num_vars).items()
        }
    (exp / "evaluation.json").write_text(json.dumps(metrics, indent=2))

    # ── print summary ──
    print(f"\n{'='*55}")
    print(f"  {exp.name}  (PARTIAL {len(labels)}/{len(df)})")
    print(f"{'='*55}")
    print(f"  Accuracy:   {metrics['accuracy']:.4f}")
    print(f"  F1 (Yes):   {metrics['f1_yes']:.4f}")
    print(f"  Precision:  {metrics['precision_yes']:.4f}")
    print(f"  Recall:     {metrics['recall_yes']:.4f}")
    cm = metrics["confusion_matrix"]
    print(f"\n  Confusion matrix:")
    print(f"            Pred No  Pred Yes")
    print(f"  True No    {cm[0][0]:>6}    {cm[0][1]:>6}")
    print(f"  True Yes   {cm[1][0]:>6}    {cm[1][1]:>6}")
    print(f"\n  Label dist: yes={metrics['label_dist']['true_yes']}, "
          f"no={metrics['label_dist']['true_no']}")
    print(f"{'='*55}")


if __name__ == "__main__":
    main()
