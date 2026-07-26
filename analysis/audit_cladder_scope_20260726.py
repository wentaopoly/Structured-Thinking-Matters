#!/usr/bin/env python3
"""Strict, read-only audit of the four local legacy CLADDER pilot pairs.

This intentionally describes only the saved, positionally aligned vectors.  It
does not turn those legacy artifacts into a preregistered or reproducible
benchmark: the required provenance fields are reported as missing.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import tempfile
from pathlib import Path
from typing import Any


EXPECTED_N = 300
PAIRS = (
    ("27b_rung1", "cladder-pilot-baseline", "cladder-pilot-structured"),
    ("9b_rung1", "cladder-pilot-9b-baseline", "cladder-pilot-9b-structured"),
    (
        "9b_anti_commonsense",
        "cladder-pilot-9b-anticomm-baseline",
        "cladder-pilot-9b-anticomm-structured",
    ),
    ("9b_rung2", "cladder-pilot-9b-rung2-baseline", "cladder-pilot-9b-rung2-structured"),
)
ID_KEYS = ("ids", "sample_ids", "example_ids", "orig_indices", "question_ids")
SEED_KEYS = ("seed", "random_seed", "rng_seed")
REVISION_KEYS = ("revision", "model_revision", "commit", "commit_hash")


class AuditError(ValueError):
    """Input is not a valid, matched legacy-pilot artifact."""


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise AuditError(f"missing required input: {path}") from exc
    except json.JSONDecodeError as exc:
        raise AuditError(f"invalid JSON: {path}: {exc.msg}") from exc
    if not isinstance(value, dict):
        raise AuditError(f"JSON object required: {path}")
    return value


def nested_contains_key(value: Any, keys: tuple[str, ...]) -> bool:
    if isinstance(value, dict):
        return any(key in value for key in keys) or any(
            nested_contains_key(item, keys) for item in value.values()
        )
    if isinstance(value, list):
        return any(nested_contains_key(item, keys) for item in value)
    return False


def require_binary_vector(value: Any, field: str, run_dir: Path) -> list[int]:
    if not isinstance(value, list):
        raise AuditError(f"{run_dir}: {field} must be a list")
    if len(value) != EXPECTED_N:
        raise AuditError(f"{run_dir}: {field} must contain exactly {EXPECTED_N} items; got {len(value)}")
    if any(type(item) is not int or item not in (0, 1) for item in value):
        raise AuditError(f"{run_dir}: {field} must contain only integer binary values 0 or 1")
    return value


def accuracy(labels: list[int], predictions: list[int]) -> float:
    return sum(label == prediction for label, prediction in zip(labels, predictions)) / len(labels)


def load_run(run_dir: Path) -> dict[str, Any]:
    """Read and validate one run without modifying it."""
    files = {name: run_dir / name for name in ("results.json", "evaluation.json", "metadata.json")}
    payloads = {name: read_json(path) for name, path in files.items()}
    results, evaluation, metadata = (
        payloads["results.json"], payloads["evaluation.json"], payloads["metadata.json"]
    )
    labels = require_binary_vector(results.get("labels"), "results.labels", run_dir)
    predictions = require_binary_vector(results.get("predictions"), "results.predictions", run_dir)
    num_variables = results.get("num_variables")
    if not isinstance(num_variables, list) or len(num_variables) != EXPECTED_N:
        got = len(num_variables) if isinstance(num_variables, list) else "non-list"
        raise AuditError(f"{run_dir}: results.num_variables must contain exactly {EXPECTED_N} items; got {got}")
    recorded_accuracy = evaluation.get("accuracy")
    if type(recorded_accuracy) not in (int, float) or not math.isfinite(recorded_accuracy):
        raise AuditError(f"{run_dir}: evaluation.accuracy must be a finite number")
    recomputed_accuracy = accuracy(labels, predictions)
    if not math.isclose(recorded_accuracy, recomputed_accuracy, rel_tol=0.0, abs_tol=1e-12):
        raise AuditError(
            f"{run_dir}: evaluation.accuracy={recorded_accuracy!r} does not match "
            f"recomputed accuracy={recomputed_accuracy!r}"
        )
    for source, name in ((evaluation, "evaluation"), (metadata, "metadata")):
        if source.get("n_samples") != EXPECTED_N:
            raise AuditError(f"{run_dir}: {name}.n_samples must equal {EXPECTED_N}")
    model = metadata.get("model")
    model_id = model.get("model_id") if isinstance(model, dict) else None
    for field, value in (("metadata.model.model_id", model_id), ("metadata.dataset", metadata.get("dataset")),
                         ("metadata.method", metadata.get("method"))):
        if not isinstance(value, str) or not value:
            raise AuditError(f"{run_dir}: {field} must be a non-empty string")
    return {
        "run_dir": str(run_dir),
        "labels": labels,
        "predictions": predictions,
        "num_variables": num_variables,
        "accuracy": recomputed_accuracy,
        "metadata": {"model": model_id, "dataset": metadata["dataset"], "method": metadata["method"]},
        "input_sha256": {name: sha256_file(path) for name, path in files.items()},
        "has_explicit_sample_ids": nested_contains_key(results, ID_KEYS),
        "has_seed": nested_contains_key(metadata, SEED_KEYS),
        "has_immutable_revision": nested_contains_key(metadata, REVISION_KEYS),
    }


def exact_mcnemar_p(baseline_only_correct: int, structured_only_correct: int) -> float:
    """Two-sided exact binomial McNemar p value (no continuity approximation)."""
    discordant = baseline_only_correct + structured_only_correct
    if discordant == 0:
        return 1.0
    lower_tail = sum(math.comb(discordant, k) for k in range(min(baseline_only_correct, structured_only_correct) + 1))
    return min(1.0, 2.0 * lower_tail / (2**discordant))


def audit_pair(name: str, baseline_dir: Path, structured_dir: Path) -> dict[str, Any]:
    baseline, structured = load_run(baseline_dir), load_run(structured_dir)
    if baseline["labels"] != structured["labels"]:
        raise AuditError(f"{name}: baseline and structured labels are not exactly identical")
    if baseline["num_variables"] != structured["num_variables"]:
        raise AuditError(f"{name}: baseline and structured num_variables are not exactly identical")
    baseline_only = sum(
        label == b_prediction and label != s_prediction
        for label, b_prediction, s_prediction in zip(
            baseline["labels"], baseline["predictions"], structured["predictions"]
        )
    )
    structured_only = sum(
        label != b_prediction and label == s_prediction
        for label, b_prediction, s_prediction in zip(
            baseline["labels"], baseline["predictions"], structured["predictions"]
        )
    )
    return {
        "pair": name,
        "n": EXPECTED_N,
        "alignment_checks": {
            "labels_exactly_identical": True,
            "num_variables_exactly_identical": True,
            "positional_alignment_only": True,
        },
        "baseline": {key: baseline[key] for key in ("accuracy", "metadata", "input_sha256")},
        "structured": {key: structured[key] for key in ("accuracy", "metadata", "input_sha256")},
        "delta_accuracy_percentage_points": (structured["accuracy"] - baseline["accuracy"]) * 100.0,
        "correctness_discordance": {
            "baseline_only_correct": baseline_only,
            "structured_only_correct": structured_only,
            "discordant_n": baseline_only + structured_only,
            "exact_mcnemar_two_sided_p": exact_mcnemar_p(baseline_only, structured_only),
        },
        "provenance_boundary": {
            "explicit_sample_ids_present": baseline["has_explicit_sample_ids"] or structured["has_explicit_sample_ids"],
            "seed_present": baseline["has_seed"] or structured["has_seed"],
            "immutable_model_revision_present": baseline["has_immutable_revision"] or structured["has_immutable_revision"],
        },
    }


def audit(root: Path) -> dict[str, Any]:
    experiments = root / "experiments"
    pair_reports = [audit_pair(name, experiments / baseline, experiments / structured)
                    for name, baseline, structured in PAIRS]
    for pair in pair_reports:
        provenance = pair["provenance_boundary"]
        if any(provenance.values()):
            raise AuditError(f"{pair['pair']}: expected legacy provenance boundary was not observed")
    return {
        "audit_schema_version": "cladder_scope_audit_20260726.v1",
        "audit_mode": "strict_read_only",
        "scope": {
            "artifact_class": "legacy_local_pilot",
            "allowed_interpretation": "limitation_and_context_only",
            "not_a_grade": True,
            "reason": "No explicit sample IDs, seed, or immutable model revision; positional alignment cannot establish a reproducible benchmark provenance.",
        },
        "pairs": pair_reports,
    }


def write_json_atomically(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(value, handle, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_name, path)
    except BaseException:
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent,
                        help="repository root containing experiments/ (default: this script's parent)")
    parser.add_argument("--output", type=Path, required=True, help="destination JSON; written atomically")
    args = parser.parse_args()
    try:
        report = audit(args.root.resolve())
        write_json_atomically(args.output, report)
    except AuditError as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
