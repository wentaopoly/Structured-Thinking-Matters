"""Primary denominator-preserving metrics and paired-arm comparisons."""
from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Mapping, Sequence

from clutrr_archive import write_archive


def primary_metrics(records: Sequence[Mapping[str, object]]) -> dict[str, object]:
    rows = [dict(record) for record in records]
    n_primary = len(rows)
    n_correct = sum(row.get("outcome") == "correct" for row in rows)
    labels = sorted({str(row["gold"]) for row in rows if isinstance(row.get("gold"), str)})
    macro_f1 = _macro_f1(rows, labels)
    return {"n_primary": n_primary, "n_correct": n_correct,
            "accuracy": n_correct / n_primary if n_primary else 0.0,
            "coverage": sum(row.get("prediction") is not None for row in rows) / n_primary if n_primary else 0.0,
            "macro_f1": macro_f1,
            "incorrect_protocol": sum(row.get("failure_class") == "item_protocol_incorrect" for row in rows)}


def _macro_f1(rows: Sequence[Mapping[str, object]], labels: Sequence[str]) -> float:
    if not labels:
        return 0.0
    scores: list[float] = []
    for label in labels:
        tp = sum(row.get("gold") == label and row.get("prediction") == label for row in rows)
        fp = sum(row.get("gold") != label and row.get("prediction") == label for row in rows)
        fn = sum(row.get("gold") == label and row.get("prediction") != label for row in rows)
        denominator = 2 * tp + fp + fn
        scores.append(2 * tp / denominator if denominator else 0.0)
    return sum(scores) / len(scores)


def paired_comparison(left: Sequence[Mapping[str, object]], right: Sequence[Mapping[str, object]]) -> dict[str, int]:
    left_by_id = {str(record["example_id"]): record for record in left}
    right_by_id = {str(record["example_id"]): record for record in right}
    common = sorted(set(left_by_id) & set(right_by_id))
    return {"paired": len(common),
            "left_only_correct": sum(left_by_id[key].get("outcome") == "correct" and right_by_id[key].get("outcome") != "correct" for key in common),
            "right_only_correct": sum(right_by_id[key].get("outcome") == "correct" and left_by_id[key].get("outcome") != "correct" for key in common)}


def archive_report(directory: Path, *, records: Sequence[Mapping[str, object]], metrics: Mapping[str, object]) -> Path:
    return write_archive(directory, {"records": [dict(record) for record in records], "metrics": dict(metrics)})
