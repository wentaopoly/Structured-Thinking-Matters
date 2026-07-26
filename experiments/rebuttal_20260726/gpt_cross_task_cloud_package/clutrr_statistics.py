"""Denominator-preserving CLUTRR campaign statistics.

The input is the campaign's ``records.json`` array.  Invalid or incomplete
paired records raise an error instead of silently reducing a denominator.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import random
from typing import Mapping, Sequence

from clutrr_common import durable_json


PAIR_SPECS = (
    ("Structured2_vs_Prose2", "Structured2", "Prose2"),
    ("Gold1_vs_Structured2", "Gold1", "Structured2"),
)
REQUIRED_FIELDS = ("model", "arm", "example_id", "task", "length", "gold", "prediction", "outcome")


def analyze_records(
    records: Sequence[Mapping[str, object]], *, bootstrap_reps: int = 20_000, seed: int = 20_260_726,
) -> dict[str, object]:
    """Return full-denominator metrics and complete-item paired comparisons."""
    validated = _validate_records(records)
    _validate_bootstrap_options(bootstrap_reps, seed)
    by_model: dict[str, list[dict[str, object]]] = defaultdict(list)
    for row in validated:
        by_model[str(row["model"])].append(row)
    if not by_model:
        raise ValueError("records must not be empty")

    models = {
        model: _model_report(rows, bootstrap_reps=bootstrap_reps, seed=seed)
        for model, rows in sorted(by_model.items())
    }
    return {
        "schema_version": 1,
        "bootstrap": {
            "method": "item_paired_percentile",
            "reps": bootstrap_reps,
            "seed": seed,
            "confidence_level": 0.95,
        },
        "models": models,
    }


def load_records(path: Path) -> list[Mapping[str, object]]:
    """Read a JSON records array, rejecting malformed top-level values."""
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"cannot read records JSON at {path}: {error}") from error
    if not isinstance(payload, list):
        raise ValueError("records JSON must be an array")
    return payload


def write_json_atomic(path: Path, payload: Mapping[str, object]) -> None:
    """Write stable JSON with the package's fsync/replace durability contract."""
    durable_json(path, payload)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compute denominator-preserving CLUTRR campaign statistics.")
    parser.add_argument("records", type=Path, help="Path to the campaign records.json array.")
    parser.add_argument("--output", type=Path, help="Optional report path; otherwise writes JSON to stdout.")
    parser.add_argument("--bootstrap-reps", type=int, default=20_000, help="Paired bootstrap repetitions (default: 20000).")
    parser.add_argument("--seed", type=int, default=20_260_726, help="Paired bootstrap random seed (default: 20260726).")
    arguments = parser.parse_args(argv)
    report = analyze_records(
        load_records(arguments.records), bootstrap_reps=arguments.bootstrap_reps, seed=arguments.seed,
    )
    if arguments.output is None:
        print(json.dumps(report, sort_keys=True, ensure_ascii=False, indent=2))
    else:
        write_json_atomic(arguments.output, report)
    return 0


def _model_report(rows: Sequence[dict[str, object]], *, bootstrap_reps: int, seed: int) -> dict[str, object]:
    by_arm: dict[str, list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        by_arm[str(row["arm"])].append(row)
    arms = {arm: _arm_metrics(arm_rows) for arm, arm_rows in sorted(by_arm.items())}
    paired = {
        name: _paired_report(
            by_arm.get(left, []), by_arm.get(right, []),
            left_name=left, right_name=right, bootstrap_reps=bootstrap_reps, seed=seed,
        )
        for name, left, right in PAIR_SPECS
    }
    return {"arms": arms, "paired": paired, "breakdowns": _breakdowns(rows)}


def _breakdowns(rows: Sequence[dict[str, object]]) -> dict[str, object]:
    return {
        "task": _breakdown(rows, "task"),
        "relation_length": _breakdown(rows, "length"),
    }


def _breakdown(rows: Sequence[dict[str, object]], field: str) -> dict[str, object]:
    groups: dict[int, list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        groups[int(row[field])].append(row)
    return {
        str(value): {
            arm: _arm_metrics(arm_rows)
            for arm, arm_rows in sorted(_group_by_arm(group_rows).items())
        }
        for value, group_rows in sorted(groups.items())
    }


def _group_by_arm(rows: Sequence[dict[str, object]]) -> dict[str, list[dict[str, object]]]:
    grouped: dict[str, list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        grouped[str(row["arm"])].append(row)
    return grouped


def _arm_metrics(rows: Sequence[dict[str, object]]) -> dict[str, object]:
    n = len(rows)
    correct = sum(_is_correct(row) for row in rows)
    labels = sorted({str(row["gold"]) for row in rows})
    failure_classes = Counter(
        str(row["failure_class"]) for row in rows if row.get("failure_class") is not None
    )
    failure_stages = Counter(
        str(row["failure_stage"]) for row in rows if row.get("failure_class") is not None and row.get("failure_stage") is not None
    )
    return {
        "n": n,
        "correct": correct,
        "accuracy": correct / n if n else 0.0,
        "coverage": sum(row["prediction"] is not None for row in rows) / n if n else 0.0,
        "macro_f1": _macro_f1(rows, labels),
        "protocol_failures": {
            "by_class": dict(sorted(failure_classes.items())),
            "by_stage": dict(sorted(failure_stages.items())),
        },
    }


def _macro_f1(rows: Sequence[dict[str, object]], labels: Sequence[str]) -> float:
    if not labels:
        return 0.0
    scores: list[float] = []
    for label in labels:
        true_positive = sum(row["gold"] == label and row["prediction"] == label for row in rows)
        false_positive = sum(row["gold"] != label and row["prediction"] == label for row in rows)
        false_negative = sum(row["gold"] == label and row["prediction"] != label for row in rows)
        denominator = 2 * true_positive + false_positive + false_negative
        scores.append(2 * true_positive / denominator if denominator else 0.0)
    return sum(scores) / len(scores)


def _paired_report(
    left_rows: Sequence[dict[str, object]], right_rows: Sequence[dict[str, object]], *,
    left_name: str, right_name: str, bootstrap_reps: int, seed: int,
) -> dict[str, object]:
    left_by_id = _index_by_example_id(left_rows, left_name)
    right_by_id = _index_by_example_id(right_rows, right_name)
    if set(left_by_id) != set(right_by_id):
        raise ValueError(f"paired item sets differ for {left_name} and {right_name}")
    item_ids = sorted(left_by_id)
    differences = [int(_is_correct(left_by_id[item_id])) - int(_is_correct(right_by_id[item_id])) for item_id in item_ids]
    left_only = sum(difference == 1 for difference in differences)
    right_only = sum(difference == -1 for difference in differences)
    return {
        "left_arm": left_name,
        "right_arm": right_name,
        "n": len(item_ids),
        "accuracy_difference": sum(differences) / len(differences),
        "four_cell": {
            "both_correct": sum(_is_correct(left_by_id[item_id]) and _is_correct(right_by_id[item_id]) for item_id in item_ids),
            "left_only_correct": left_only,
            "right_only_correct": right_only,
            "both_incorrect": sum(not _is_correct(left_by_id[item_id]) and not _is_correct(right_by_id[item_id]) for item_id in item_ids),
        },
        "mcnemar_exact_two_sided_p": _mcnemar_exact_two_sided_p(left_only, right_only),
        "bootstrap_95_percentile_ci": _bootstrap_percentile_ci(differences, reps=bootstrap_reps, seed=seed),
    }


def _index_by_example_id(rows: Sequence[dict[str, object]], arm: str) -> dict[str, dict[str, object]]:
    if not rows:
        raise ValueError(f"missing required arm {arm}")
    indexed = {str(row["example_id"]): row for row in rows}
    if len(indexed) != len(rows):
        raise ValueError(f"duplicate example_id within arm {arm}")
    return indexed


def _mcnemar_exact_two_sided_p(left_only: int, right_only: int) -> float:
    discordant = left_only + right_only
    if discordant == 0:
        return 1.0
    smaller = min(left_only, right_only)
    cumulative = sum(math.comb(discordant, count) for count in range(smaller + 1))
    return min(1.0, 2.0 * cumulative / (1 << discordant))


def _bootstrap_percentile_ci(differences: Sequence[int], *, reps: int, seed: int) -> dict[str, float]:
    if not differences:
        raise ValueError("paired comparisons require at least one item")
    generator = random.Random(seed)
    n = len(differences)
    samples = sorted(sum(differences[generator.randrange(n)] for _ in range(n)) / n for _ in range(reps))
    return {"lower": _percentile(samples, 0.025), "upper": _percentile(samples, 0.975)}


def _percentile(values: Sequence[float], quantile: float) -> float:
    position = (len(values) - 1) * quantile
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return values[lower]
    fraction = position - lower
    return values[lower] + (values[upper] - values[lower]) * fraction


def _validate_records(records: Sequence[Mapping[str, object]]) -> list[dict[str, object]]:
    if isinstance(records, (str, bytes)) or not isinstance(records, Sequence):
        raise ValueError("records must be a sequence of objects")
    normalized: list[dict[str, object]] = []
    for index, record in enumerate(records):
        if not isinstance(record, Mapping):
            raise ValueError(f"record {index} must be an object")
        missing = [field for field in REQUIRED_FIELDS if field not in record]
        if missing:
            raise ValueError(f"record {index} is missing required fields: {', '.join(missing)}")
        for field in ("model", "arm", "example_id", "gold", "outcome"):
            if not isinstance(record[field], str) or not record[field]:
                raise ValueError(f"record {index} field {field} must be a non-empty string")
        for field in ("task", "length"):
            if isinstance(record[field], bool) or not isinstance(record[field], int):
                raise ValueError(f"record {index} field {field} must be an integer")
        if record["prediction"] is not None and not isinstance(record["prediction"], str):
            raise ValueError(f"record {index} field prediction must be a string or null")
        for field in ("failure_class", "failure_stage"):
            if field in record and record[field] is not None and not isinstance(record[field], str):
                raise ValueError(f"record {index} field {field} must be a string or null")
        normalized.append(dict(record))
    return normalized


def _validate_bootstrap_options(reps: int, seed: int) -> None:
    if isinstance(reps, bool) or not isinstance(reps, int) or reps < 1:
        raise ValueError("bootstrap_reps must be a positive integer")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")


def _is_correct(row: Mapping[str, object]) -> bool:
    return row["outcome"] == "correct"


if __name__ == "__main__":
    raise SystemExit(main())
