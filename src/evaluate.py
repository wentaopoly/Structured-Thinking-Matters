"""Answer extraction and evaluation metrics."""

import json
import re
from pathlib import Path

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)


# ─────────────────────────────────────────────────────
# Answer Extraction
# ─────────────────────────────────────────────────────
#
# Key improvement: strip <think> blocks first, then look for
# the explicit "Answer: Yes/No" marker we asked for in the prompt.
# This replaces the original 100+ line regex scorer.

def extract_answer(text: str) -> int:
    """Extract Yes (1) / No (0) from model output.

    Priority:
    1. Strip <think> blocks and trailing tool_call envelopes, then match an
       explicit "Answer: Yes/No" marker.
    2. Fallback: scan the WHOLE text (incl. thinking) for the last
       "Answer: Yes/No" — handles Qwen3.5-9B on CLadder, which often lands
       its answer inside the <think> block and then emits a spurious
       trailing tool_call envelope.
    3. Check last line of the cleaned region.
    4. Fall back to last occurrence of Yes/No in cleaned region.
    """
    if not text or not isinstance(text, str):
        return 0

    # Strip matched <think>...</think> blocks
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    # Handle orphan </think> (thinking content leaked without opening tag)
    cleaned = re.sub(r"^.*?</think>", "", cleaned, flags=re.DOTALL)
    # Strip any trailing tool_call envelopes — 9B CLadder sometimes emits an
    # extra CausalScenario call after the thinking block, which otherwise
    # becomes the "last line" and swallows the real answer.
    cleaned = re.sub(r"<tool_call>.*?</tool_call>", "", cleaned, flags=re.DOTALL)
    cleaned = cleaned.strip()

    # Priority 1: explicit "Answer: Yes/No" in the cleaned (non-think) region
    if cleaned:
        matches = list(re.finditer(r"Answer:\s*(Yes|No)\b", cleaned, re.IGNORECASE))
        if matches:
            return 1 if matches[-1].group(1).lower() == "yes" else 0

    # Priority 2: recover "Answer: Yes/No" from the raw text (e.g. stuck
    # inside a <think> block). Use the LAST occurrence so self-corrections
    # are honoured.
    matches_raw = list(re.finditer(r"Answer:\s*(Yes|No)\b", text, re.IGNORECASE))
    if matches_raw:
        return 1 if matches_raw[-1].group(1).lower() == "yes" else 0

    if not cleaned:
        return 0

    # Priority 3: last line of cleaned region
    last_line = cleaned.split("\n")[-1].strip().lower()
    has_yes = bool(re.search(r"\byes\b", last_line))
    has_no = bool(re.search(r"\bno\b", last_line))
    if has_yes and not has_no:
        return 1
    if has_no and not has_yes:
        return 0

    # Priority 4: last occurrence of yes/no anywhere in cleaned region
    last_pos = {"yes": -1, "no": -1}
    for m in re.finditer(r"\b(yes|no)\b", cleaned, re.IGNORECASE):
        last_pos[m.group(1).lower()] = m.start()
    if last_pos["yes"] > last_pos["no"]:
        return 1
    return 0


# ─────────────────────────────────────────────────────
# Metrics
# ─────────────────────────────────────────────────────

def compute_metrics(labels: list[int], predictions: list[int]) -> dict:
    y_true, y_pred = np.array(labels), np.array(predictions)
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "f1_yes": float(f1_score(y_true, y_pred, pos_label=1, zero_division=0)),
        "precision_yes": float(precision_score(y_true, y_pred, pos_label=1, zero_division=0)),
        "recall_yes": float(recall_score(y_true, y_pred, pos_label=1, zero_division=0)),
        "f1_weighted": float(f1_score(y_true, y_pred, average="weighted", zero_division=0)),
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=[0, 1]).tolist(),
        "classification_report": classification_report(
            y_true, y_pred,
            labels=[0, 1],
            target_names=["No (0)", "Yes (1)"],
            output_dict=True,
            zero_division=0,
        ),
        "n_samples": len(labels),
        "label_dist": {
            "true_yes": int(y_true.sum()),
            "true_no": int(len(y_true) - y_true.sum()),
        },
        "pred_dist": {
            "pred_yes": int(y_pred.sum()),
            "pred_no": int(len(y_pred) - y_pred.sum()),
        },
    }


def compute_metrics_by_complexity(
    labels: list[int],
    predictions: list[int],
    num_variables: list[int],
) -> dict[int, dict]:
    """Metrics broken down by number of variables (complexity)."""
    results = {}
    for nv in sorted(set(num_variables)):
        idx = [i for i, n in enumerate(num_variables) if n == nv]
        sub_labels = [labels[i] for i in idx]
        sub_preds = [predictions[i] for i in idx]
        results[nv] = compute_metrics(sub_labels, sub_preds)
    return results


# ─────────────────────────────────────────────────────
# Evaluation entry point
# ─────────────────────────────────────────────────────

def evaluate_experiment(experiment_dir: str) -> dict:
    """Load saved results.json and compute all metrics."""
    path = Path(experiment_dir)
    with open(path / "results.json") as f:
        data = json.load(f)

    labels = data["labels"]
    predictions = data["predictions"]
    num_vars = data.get("num_variables", [])

    metrics = compute_metrics(labels, predictions)
    if num_vars:
        metrics["by_complexity"] = {
            str(k): v
            for k, v in compute_metrics_by_complexity(
                labels, predictions, num_vars
            ).items()
        }

    with open(path / "evaluation.json", "w") as f:
        json.dump(metrics, f, indent=2)

    _print_summary(path.name, metrics)
    return metrics


def _print_summary(name: str, m: dict) -> None:
    print(f"\n{'=' * 55}")
    print(f"  {name}")
    print(f"{'=' * 55}")
    print(f"  Samples:    {m['n_samples']}")
    print(f"  Accuracy:   {m['accuracy']:.4f}")
    print(f"  F1 (Yes):   {m['f1_yes']:.4f}")
    print(f"  Precision:  {m['precision_yes']:.4f}")
    print(f"  Recall:     {m['recall_yes']:.4f}")
    print(f"  F1 (wt):    {m['f1_weighted']:.4f}")
    cm = m["confusion_matrix"]
    print(f"\n  Confusion matrix (rows=true, cols=pred):")
    print(f"            Pred No  Pred Yes")
    print(f"  True No    {cm[0][0]:>6}    {cm[0][1]:>6}")
    print(f"  True Yes   {cm[1][0]:>6}    {cm[1][1]:>6}")

    if "by_complexity" in m:
        print(f"\n  {'Vars':>6} {'N':>6} {'F1':>8} {'Prec':>8} {'Recall':>8}")
        print(f"  {'─' * 44}")
        for nv in sorted(m["by_complexity"], key=int):
            c = m["by_complexity"][nv]
            print(
                f"  {nv:>6} {c['n_samples']:>6} "
                f"{c['f1_yes']:>8.4f} {c['precision_yes']:>8.4f} "
                f"{c['recall_yes']:>8.4f}"
            )
    print(f"{'=' * 55}\n")
