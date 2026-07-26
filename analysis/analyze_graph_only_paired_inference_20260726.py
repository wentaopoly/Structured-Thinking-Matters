#!/usr/bin/env python3
"""Post-hoc paired inference for the frozen 192-triplet graph-only probe.

This script performs no model calls and does not modify the frozen pilot
inputs.  It treats each original/counterfactual/permutation triplet as the
resampling and pairing unit.  The resulting uncertainty is conditional on
this frozen pilot; it is not across-seed or across-model uncertainty.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import tempfile
from pathlib import Path
from typing import Any, Callable


ROOT = Path(__file__).resolve().parents[1]
PILOT_DIR = (
    ROOT
    / "experiments/rebuttal_20260724/graph_only_validity_probe/"
    "pilot_192_frozen"
)
DEFAULT_SUMMARY = PILOT_DIR / "summary.json"
DEFAULT_OUTCOMES = PILOT_DIR / "outcomes.json"
DEFAULT_MANIFEST = PILOT_DIR / "frozen_manifest.json"
DEFAULT_OUTPUT = PILOT_DIR / "posthoc_paired_inference.json"
BOOTSTRAP_SEED = 20260726
BOOTSTRAP_RESAMPLES = 20_000


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(
        prefix=path.name + ".", suffix=".tmp", dir=path.parent
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, sort_keys=True)
            handle.write("\n")
        os.replace(temporary, path)
    except BaseException:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise


def exact_mcnemar_two_sided(target_only: int, control_only: int) -> float:
    """Exact two-sided binomial McNemar p-value, capped at one."""
    discordant = target_only + control_only
    if discordant == 0:
        return 1.0
    smaller = min(target_only, control_only)
    lower_tail = sum(
        math.comb(discordant, value) for value in range(smaller + 1)
    ) / (2**discordant)
    return min(1.0, 2.0 * lower_tail)


def percentile(values: list[float], q: float) -> float:
    """R/NumPy-style type-7 linear percentile on already collected values."""
    if not values:
        raise ValueError("percentile requires at least one value")
    if not 0.0 <= q <= 1.0:
        raise ValueError("q must be between zero and one")
    ordered = sorted(values)
    position = (len(ordered) - 1) * q
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    weight = position - lower
    return ordered[lower] * (1.0 - weight) + ordered[upper] * weight


def paired_table(
    rows: list[dict[str, Any]],
    target: Callable[[dict[str, Any]], bool],
    control: Callable[[dict[str, Any]], bool],
) -> dict[str, Any]:
    both = target_only = control_only = neither = 0
    for row in rows:
        target_value = bool(target(row))
        control_value = bool(control(row))
        if target_value and control_value:
            both += 1
        elif target_value:
            target_only += 1
        elif control_value:
            control_only += 1
        else:
            neither += 1
    n = len(rows)
    target_count = both + target_only
    control_count = both + control_only
    return {
        "n": n,
        "both": both,
        "target_only": target_only,
        "control_only": control_only,
        "neither": neither,
        "target_count": target_count,
        "target_rate": target_count / n,
        "control_count": control_count,
        "control_rate": control_count / n,
        "paired_difference": (target_count - control_count) / n,
        "discordant_n": target_only + control_only,
        "exact_mcnemar_two_sided_p": exact_mcnemar_two_sided(
            target_only, control_only
        ),
    }


def bootstrap_intervals(
    rows: list[dict[str, Any]],
    *,
    resamples: int,
    seed: int,
) -> dict[str, Any]:
    if resamples <= 0:
        raise ValueError("resamples must be positive")
    rng = random.Random(seed)
    n = len(rows)
    values: dict[str, list[float]] = {
        "target_consistent_flip_rate": [],
        "answer_flip_rate": [],
        "control_flip_rate": [],
        "target_consistent_minus_control": [],
        "answer_flip_minus_control": [],
    }
    for _ in range(resamples):
        sample = [rows[rng.randrange(n)] for _ in range(n)]
        target_consistent = sum(
            bool(row["target_consistent_flip"]) for row in sample
        ) / n
        answer_flip = sum(bool(row["target_flip"]) for row in sample) / n
        control_flip = sum(bool(row["control_flip"]) for row in sample) / n
        values["target_consistent_flip_rate"].append(target_consistent)
        values["answer_flip_rate"].append(answer_flip)
        values["control_flip_rate"].append(control_flip)
        values["target_consistent_minus_control"].append(
            target_consistent - control_flip
        )
        values["answer_flip_minus_control"].append(
            answer_flip - control_flip
        )
    return {
        name: {
            "lower": percentile(samples, 0.025),
            "upper": percentile(samples, 0.975),
        }
        for name, samples in values.items()
    }


def validate_rows(summary: dict[str, Any], outcomes: dict[str, Any]) -> list[dict[str, Any]]:
    rows = summary.get("per_instance")
    if not isinstance(rows, list) or len(rows) != 192:
        raise ValueError("expected exactly 192 summary per_instance rows")
    required = {
        "idx",
        "original_truth",
        "counterfactual_truth",
        "original_prediction",
        "counterfactual_prediction",
        "control_prediction",
        "target_flip",
        "target_consistent_flip",
        "control_flip",
    }
    if any(not required.issubset(row) for row in rows):
        raise ValueError("per_instance row missing required fields")
    ids = [int(row["idx"]) for row in rows]
    if len(set(ids)) != len(ids):
        raise ValueError("per_instance IDs are not unique")
    for row in rows:
        if int(row["counterfactual_truth"]) != 1 - int(row["original_truth"]):
            raise ValueError("counterfactual truth does not flip original truth")
        if bool(row["target_flip"]) != (
            int(row["counterfactual_prediction"])
            != int(row["original_prediction"])
        ):
            raise ValueError("target_flip bookkeeping mismatch")
        if bool(row["control_flip"]) != (
            int(row["control_prediction"]) != int(row["original_prediction"])
        ):
            raise ValueError("control_flip bookkeeping mismatch")
        expected_consistent = bool(row["target_flip"]) and (
            int(row["counterfactual_prediction"])
            == int(row["counterfactual_truth"])
        )
        if bool(row["target_consistent_flip"]) != expected_consistent:
            raise ValueError("target_consistent_flip bookkeeping mismatch")

    outcome_rows = outcomes.get("outcomes")
    if not isinstance(outcome_rows, list) or len(outcome_rows) != 576:
        raise ValueError("expected exactly 576 raw outcome tasks")
    if {int(row["idx"]) for row in outcome_rows} != set(ids):
        raise ValueError("summary and raw outcome ID sets differ")
    if any(row.get("prediction") not in (0, 1) for row in outcome_rows):
        raise ValueError("raw outcome contains an unparsed prediction")
    return rows


def direction_breakdown(rows: list[dict[str, Any]]) -> dict[str, Any]:
    output: dict[str, Any] = {}
    for original_truth, name in (
        (0, "counterfactual_requires_yes"),
        (1, "counterfactual_requires_no"),
    ):
        selected = [
            row for row in rows if int(row["original_truth"]) == original_truth
        ]
        consistent = sum(bool(row["target_consistent_flip"]) for row in selected)
        answer_flips = sum(bool(row["target_flip"]) for row in selected)
        control_flips = sum(bool(row["control_flip"]) for row in selected)
        output[name] = {
            "original_truth": original_truth,
            "counterfactual_truth": 1 - original_truth,
            "n": len(selected),
            "target_consistent_flip_count": consistent,
            "target_consistent_flip_rate": consistent / len(selected),
            "answer_flip_count": answer_flips,
            "answer_flip_rate": answer_flips / len(selected),
            "target_consistent_given_answer_flip_rate": (
                consistent / answer_flips if answer_flips else None
            ),
            "control_flip_count": control_flips,
            "control_flip_rate": control_flips / len(selected),
        }
    return output


def analyze(
    summary: dict[str, Any],
    outcomes: dict[str, Any],
    *,
    summary_path: Path,
    outcomes_path: Path,
    manifest_path: Path,
    resamples: int,
    seed: int,
) -> dict[str, Any]:
    rows = validate_rows(summary, outcomes)
    target_consistent = paired_table(
        rows,
        target=lambda row: bool(row["target_consistent_flip"]),
        control=lambda row: bool(row["control_flip"]),
    )
    any_answer_flip = paired_table(
        rows,
        target=lambda row: bool(row["target_flip"]),
        control=lambda row: bool(row["control_flip"]),
    )
    opposite_direction = sum(
        bool(row["target_flip"]) and not bool(row["target_consistent_flip"])
        for row in rows
    )
    opposite_direction_ids = [
        int(row["idx"])
        for row in rows
        if bool(row["target_flip"])
        and not bool(row["target_consistent_flip"])
    ]
    return {
        "schema_version": 1,
        "analysis_type": "posthoc_paired_inference_on_frozen_triplets",
        "model_calls": 0,
        "inputs": {
            "summary": {
                "path": str(summary_path.relative_to(ROOT)),
                "sha256": sha256(summary_path),
            },
            "outcomes": {
                "path": str(outcomes_path.relative_to(ROOT)),
                "sha256": sha256(outcomes_path),
            },
            "frozen_manifest": {
                "path": str(manifest_path.relative_to(ROOT)),
                "sha256": sha256(manifest_path),
            },
        },
        "validation": {
            "triplets": len(rows),
            "raw_tasks": len(outcomes["outcomes"]),
            "unique_triplet_ids": len({int(row["idx"]) for row in rows}),
            "binary_predictions": True,
            "truth_flips_verified": True,
            "bookkeeping_recomputed": True,
        },
        "paired": {
            "target_consistent_flip_vs_serialization_control": target_consistent,
            "any_answer_flip_vs_serialization_control": any_answer_flip,
            "answer_flips_in_opposite_direction_to_counterfactual_truth": {
                "count": opposite_direction,
                "rate": opposite_direction / len(rows),
                "rate_among_answer_flips": (
                    opposite_direction / any_answer_flip["target_count"]
                ),
                "ids": opposite_direction_ids,
            },
        },
        "direction_breakdown": direction_breakdown(rows),
        "triplet_bootstrap_95_percentile_ci": {
            "seed": seed,
            "resamples": resamples,
            "unit": "frozen_triplet",
            "percentile_method": (
                "type-7 linear interpolation at 0.025 and 0.975"
            ),
            "intervals": bootstrap_intervals(
                rows, resamples=resamples, seed=seed
            ),
        },
        "interpretation_guard": {
            "posthoc_not_preregistered": True,
            "original_experiment_remains_descriptive_pilot": True,
            "conditional_scope": (
                "Intervals and McNemar tests condition on the frozen 192 "
                "triplets and paired model outputs. They do not quantify "
                "uncertainty across inference seeds, model revisions, "
                "benchmarks, or the outcome-informed pilot design history."
            ),
            "premise_graph_conflict_not_removed": (
                "The original premise remains present while the alternate "
                "valid CPDAG may be incompatible with it. These statistics "
                "strengthen the paired comparison with the serialization "
                "control but do not remove that behavioral conflict."
            ),
            "endpoint_comparability": (
                "Any-answer-flip versus control-flip is the most symmetric "
                "behavioral sensitivity comparison. Target-consistent flip "
                "also requires the counterfactual answer direction to match "
                "oracle truth, whereas control-flip counts any change; its "
                "McNemar result is therefore supporting directional analysis."
            ),
            "multiple_comparisons": (
                "Two paired endpoints and direction splits are reported. "
                "No multiplicity-adjusted confirmatory claim is made."
            ),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--summary", type=Path, default=DEFAULT_SUMMARY)
    parser.add_argument("--outcomes", type=Path, default=DEFAULT_OUTCOMES)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--bootstrap-resamples", type=int, default=BOOTSTRAP_RESAMPLES)
    parser.add_argument("--bootstrap-seed", type=int, default=BOOTSTRAP_SEED)
    args = parser.parse_args()

    payload = analyze(
        json.loads(args.summary.read_text()),
        json.loads(args.outcomes.read_text()),
        summary_path=args.summary.resolve(),
        outcomes_path=args.outcomes.resolve(),
        manifest_path=args.manifest.resolve(),
        resamples=args.bootstrap_resamples,
        seed=args.bootstrap_seed,
    )
    atomic_json(args.output, payload)
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
