#!/usr/bin/env python3
"""Deterministic descriptive stratification for the frozen graph-only pilot."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def mean(values: list[bool]) -> float | None:
    return sum(values) / len(values) if values else None


def metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    original_correct = [r["original_prediction"] == r["original_truth"] for r in rows]
    counterfactual_correct = [r["counterfactual_prediction"] == r["counterfactual_truth"] for r in rows]
    control_correct = [r["control_prediction"] == r["original_truth"] for r in rows]
    target_flips = [r["original_prediction"] != r["counterfactual_prediction"] for r in rows]
    consistent_flips = [o and c for o, c in zip(original_correct, counterfactual_correct)]
    control_flips = [r["original_prediction"] != r["control_prediction"] for r in rows]
    return {
        "n": len(rows),
        "counts": {
            "original_correct": sum(original_correct),
            "counterfactual_correct": sum(counterfactual_correct),
            "control_correct": sum(control_correct),
            "answer_flips": sum(target_flips),
            "target_consistent_flips": sum(consistent_flips),
            "inappropriate_control_flips": sum(control_flips),
        },
        "rates": {
            "original_accuracy": mean(original_correct),
            "counterfactual_accuracy": mean(counterfactual_correct),
            "control_accuracy": mean(control_correct),
            "answer_flip_rate": mean(target_flips),
            "target_consistent_flip_rate": mean(consistent_flips),
            "inappropriate_control_flip_rate": mean(control_flips),
            "answer_flip_minus_control_flip": mean(target_flips) - mean(control_flips),
            "consistent_flip_minus_control_flip": mean(consistent_flips) - mean(control_flips),
        },
    }


def grouped(rows: list[dict[str, Any]], keys: tuple[str, ...]) -> dict[str, Any]:
    buckets: dict[tuple[Any, ...], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        buckets[tuple(row[k] for k in keys)].append(row)
    return {
        "keys": list(keys),
        "groups": {
            "|".join(str(x) for x in key): metrics(bucket)
            for key, bucket in sorted(buckets.items(), key=lambda item: tuple(str(x) for x in item[0]))
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--summary", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    manifest_path = Path(args.manifest).resolve()
    summary_path = Path(args.summary).resolve()
    manifest = json.loads(manifest_path.read_text())
    summary = json.loads(summary_path.read_text())
    if summary.get("status") != "COMPLETE_PILOT":
        raise ValueError("stratification requires a COMPLETE_PILOT summary")

    metadata = {item["idx"]: item for item in manifest["items"]}
    paired = summary["per_instance"]
    if len(metadata) != 192 or len(paired) != 192 or set(metadata) != {row["idx"] for row in paired}:
        raise ValueError("manifest/summary IDs are not the same frozen 192-item set")

    rows: list[dict[str, Any]] = []
    for paired_row in paired:
        meta = metadata[paired_row["idx"]]
        row = {
            **paired_row,
            "n_vars": meta["n_vars"],
            "hypothesis_kind": meta["hypothesis_kind"],
        }
        rows.append(row)

    overall = metrics(rows)
    stored = summary["paired"]
    for key in ("answer_flip_rate", "target_consistent_flip_rate", "inappropriate_control_flip_rate"):
        if overall["rates"][key] != stored[key]:
            raise ValueError(f"recomputed {key} does not match authoritative summary")

    result = {
        "status": "DESCRIPTIVE_POSTHOC_NO_INFERENCE",
        "scope": "Frozen COMPLETE_PILOT only; no bootstrap, confidence interval, or hypothesis test.",
        "source": {
            "manifest": str(manifest_path),
            "manifest_sha256": sha256(manifest_path),
            "summary": str(summary_path),
            "summary_sha256": sha256(summary_path),
        },
        "overall": overall,
        "by_original_truth": grouped(rows, ("original_truth",)),
        "by_n_vars": grouped(rows, ("n_vars",)),
        "by_hypothesis_kind": grouped(rows, ("hypothesis_kind",)),
        "by_n_vars_and_hypothesis_kind": grouped(rows, ("n_vars", "hypothesis_kind")),
        "by_frozen_selection_stratum": grouped(rows, ("original_truth", "n_vars", "hypothesis_kind")),
        "validation": {
            "manifest_items": len(metadata),
            "paired_items": len(paired),
            "identical_frozen_id_set": True,
            "overall_rates_match_authoritative_summary": True,
        },
    }

    output_path = Path(args.out).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"status": result["status"], "n": len(rows), "out": str(output_path)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
