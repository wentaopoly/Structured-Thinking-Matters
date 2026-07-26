#!/usr/bin/env python3
"""Fail-closed offline decomposition of Corr2Cause generated graphs and Turn-2 answers.

This deliberately consumes only frozen CSV/JSON artifacts.  It does not call a
model, repair a graph, or replace the official dataset label with solver output.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "analysis") not in sys.path:
    sys.path.insert(0, str(ROOT / "analysis"))

from validity_preserving_probe_20260723 import cpdag_query_truth, validate_cpdag  # noqa: E402
import reference_cpdag_solver as solver  # noqa: E402


SAMPLE_RE = re.compile(r"sample_(\d+)\.json\Z")
CATEGORY_ORDER = (
    ("both_stages_correct", "z=target,yhat=target"),
    ("pure_turn2_readout_error", "z=target,yhat!=target"),
    ("turn1_query_wrong_faithful_follow", "z!=target,yhat=z"),
    ("graph_override_bypass", "z!=target,yhat=target"),
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name("." + path.name + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    os.replace(temporary, path)


def rate(numerator: int, denominator: int) -> float:
    return numerator / denominator if denominator else 0.0


def binary(values: Any, name: str, n: int) -> list[int]:
    if not isinstance(values, list) or len(values) != n:
        raise ValueError(f"{name} must be a list of exact length {n}")
    if any(type(value) is not int or value not in (0, 1) for value in values):
        raise ValueError(f"{name} must contain only integer binary values")
    return values


def read_inputs(
    dataset: Path,
    kg_dir: Path,
    compact_path: Path,
    expected_dataset_sha256: str | None = None,
    expected_compact_sha256: str | None = None,
    expected_kg_manifest_sha256: str | None = None,
) -> tuple[list[dict[str, str]], dict[str, Any], list[tuple[int, Path]], dict[str, Any]]:
    if not dataset.is_file() or not compact_path.is_file() or not kg_dir.is_dir():
        raise ValueError("dataset, compact-predictions, and kg-dir must exist as a file, file, and directory")
    dataset_hash, compact_hash = sha256_file(dataset), sha256_file(compact_path)
    if expected_dataset_sha256 is not None and dataset_hash.lower() != expected_dataset_sha256.lower():
        raise ValueError("dataset SHA256 mismatch")
    if expected_compact_sha256 is not None and compact_hash.lower() != expected_compact_sha256.lower():
        raise ValueError("compact predictions SHA256 mismatch")
    with dataset.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    required_columns = {"input", "label", "num_variables"}
    if not rows or not required_columns <= set(rows[0]):
        raise ValueError("dataset must contain input,label,num_variables columns and at least one row")
    try:
        official = [int(float(row["label"])) for row in rows]
        nvars = [int(row["num_variables"]) for row in rows]
    except (TypeError, ValueError) as exc:
        raise ValueError("dataset label/num_variables contains non-integer data") from exc
    if any(x not in (0, 1) for x in official):
        raise ValueError("dataset labels must be binary")
    try:
        compact = json.loads(compact_path.read_text())
    except Exception as exc:
        raise ValueError(f"compact predictions unreadable: {type(exc).__name__}") from exc
    if not isinstance(compact, dict):
        raise ValueError("compact predictions must be a JSON object")
    n = len(rows)
    predictions = binary(compact.get("predictions"), "compact.predictions", n)
    labels = binary(compact.get("labels"), "compact.labels", n)
    compact_nvars = compact.get("num_variables")
    if not isinstance(compact_nvars, list) or len(compact_nvars) != n or any(type(x) is not int for x in compact_nvars):
        raise ValueError(f"compact.num_variables must be an integer list of exact length {n}")
    if labels != official:
        raise ValueError("compact labels do not match CSV official labels rowwise")
    if compact_nvars != nvars:
        raise ValueError("compact num_variables do not match CSV rowwise")

    # Every JSON artifact is in scope: a silently ignored JSON file would make
    # the claimed one-file-per-row provenance ambiguous.
    indexed: list[tuple[int, Path]] = []
    unindexed: list[str] = []
    for path in sorted(kg_dir.glob("*.json"), key=lambda p: p.name):
        match = SAMPLE_RE.fullmatch(path.name)
        if match is None:
            unindexed.append(path.name)
        else:
            indexed.append((int(match.group(1)), path))
    indexed.sort(key=lambda pair: (pair[0], pair[1].name))
    ids = [idx for idx, _ in indexed]
    duplicate = sorted(idx for idx, count in Counter(ids).items() if count > 1)
    expected = list(range(n))
    if unindexed or duplicate or ids != expected:
        missing = sorted(set(expected) - set(ids))
        extras = sorted(set(ids) - set(expected))
        raise ValueError(
            f"kg files must be exactly sample_0.json through sample_{n - 1}.json "
            f"(unindexed={unindexed}, duplicates={duplicate}, missing={missing}, extras={extras})"
        )
    # Readability is a gate, not a row-level graph-invalid result: otherwise a
    # truncated input could alter the population after the fact.
    for _, path in indexed:
        try:
            json.loads(path.read_text())
        except Exception as exc:
            raise ValueError(f"kg artifact unreadable: {path.name}: {type(exc).__name__}") from exc
    manifest = [{"idx": idx, "filename": path.name, "sha256": sha256_file(path)} for idx, path in indexed]
    kg_manifest_hash = hashlib.sha256(canonical_json(manifest).encode()).hexdigest()
    if (
        expected_kg_manifest_sha256 is not None
        and kg_manifest_hash.lower() != expected_kg_manifest_sha256.lower()
    ):
        raise ValueError("KG manifest SHA256 mismatch")
    hashes = {
        "dataset_sha256": dataset_hash,
        "compact_predictions_sha256": compact_hash,
        "kg_files": manifest,
        "kg_manifest_sha256": kg_manifest_hash,
    }
    return rows, compact, indexed, hashes


def independent_solver_truth(text: str) -> tuple[int, str, int]:
    premise, hypothesis = text.split("Hypothesis:", 1)
    variables, adj, skeleton, vstructs, forced, free, _conflict = solver.build_instance(premise)
    dags = solver.enumerate_mec(variables, adj, skeleton, vstructs, forced, free)
    kind, a, b = solver.parse_hypothesis(hypothesis)
    return int(solver.eval_hypothesis(kind, a, b, dags, variables)), kind, len(dags)


def confusion(records: list[dict[str, Any]], target_key: str) -> dict[str, Any]:
    usable = [r for r in records if r.get(target_key) in (0, 1)]
    counts = Counter((r["yhat"], r[target_key]) for r in usable)
    # First axis is prediction, second is target.
    return {"denominator": len(usable), "matrix_prediction_by_target": {
        "predicted_0": {"target_0": counts[(0, 0)], "target_1": counts[(0, 1)]},
        "predicted_1": {"target_0": counts[(1, 0)], "target_1": counts[(1, 1)]},
    }, "accuracy": rate(sum(r["yhat"] == r[target_key] for r in usable), len(usable))}


def category_view(records: list[dict[str, Any]], target_key: str) -> dict[str, Any]:
    usable = [r for r in records if r.get("exact_valid") is True and r.get("z") in (0, 1) and r.get(target_key) in (0, 1)]
    groups = {key: [] for key, _ in CATEGORY_ORDER}
    for record in usable:
        z, yhat, target = record["z"], record["yhat"], record[target_key]
        if z == target and yhat == target:
            key = "both_stages_correct"
        elif z == target and yhat != target:
            key = "pure_turn2_readout_error"
        elif z != target and yhat == z:
            key = "turn1_query_wrong_faithful_follow"
        elif z != target and yhat == target:
            key = "graph_override_bypass"
        else:  # Binary variables make this unreachable; retain a hard guard.
            raise AssertionError("non-exhaustive binary decomposition")
        groups[key].append(record["idx"])
    assert sum(map(len, groups.values())) == len(usable)
    return {"denominator_exact_valid_with_target": len(usable), "categories": {
        key: {"definition": definition, "ids": groups[key], "count": len(groups[key]), "rate": rate(len(groups[key]), len(usable))}
        for key, definition in CATEGORY_ORDER
    }}


def graph_metrics(records: list[dict[str, Any]], target_key: str) -> dict[str, Any]:
    usable = [r for r in records if r.get("exact_valid") is True and r.get("z") in (0, 1) and r.get(target_key) in (0, 1)]
    return {
        "denominator_exact_valid_with_target": len(usable),
        "generated_graph_agreement_yhat_eq_z": {"count": sum(r["yhat"] == r["z"] for r in usable), "rate": rate(sum(r["yhat"] == r["z"] for r in usable), len(usable))},
        "generated_graph_query_correct_z_eq_target": {"count": sum(r["z"] == r[target_key] for r in usable), "rate": rate(sum(r["z"] == r[target_key] for r in usable), len(usable))},
        "model_correct_yhat_eq_target": {"count": sum(r["yhat"] == r[target_key] for r in usable), "rate": rate(sum(r["yhat"] == r[target_key] for r in usable), len(usable))},
        "model_vs_generated_graph_confusion": {"denominator": len(usable), "matrix_model_by_graph_truth": {
            "model_0": {"graph_0": sum(r["yhat"] == 0 and r["z"] == 0 for r in usable), "graph_1": sum(r["yhat"] == 0 and r["z"] == 1 for r in usable)},
            "model_1": {"graph_0": sum(r["yhat"] == 1 and r["z"] == 0 for r in usable), "graph_1": sum(r["yhat"] == 1 and r["z"] == 1 for r in usable)},
        }},
        "model_vs_target_confusion": confusion(usable, target_key),
        "graph_vs_target_confusion": {"denominator": len(usable), "matrix_graph_truth_by_target": {
            "graph_0": {"target_0": sum(r["z"] == 0 and r[target_key] == 0 for r in usable), "target_1": sum(r["z"] == 0 and r[target_key] == 1 for r in usable)},
            "graph_1": {"target_0": sum(r["z"] == 1 and r[target_key] == 0 for r in usable), "target_1": sum(r["z"] == 1 and r[target_key] == 1 for r in usable)},
        }},
    }


def stratify(records: list[dict[str, Any]], target_key: str) -> dict[str, Any]:
    valid = [r for r in records if r.get("exact_valid") is True and r.get("z") in (0, 1) and r.get(target_key) in (0, 1)]
    def one(group: list[dict[str, Any]]) -> dict[str, Any]:
        n = len(group)
        return {"denominator": n, "yhat_eq_z_rate": rate(sum(r["yhat"] == r["z"] for r in group), n),
                "z_eq_target_rate": rate(sum(r["z"] == r[target_key] for r in group), n),
                "yhat_eq_target_rate": rate(sum(r["yhat"] == r[target_key] for r in group), n),
                "categories": category_view(group, target_key)["categories"]}
    by_kind: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_nvars: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in valid:
        by_kind[record.get("query_kind") or "solver_parse_error"].append(record)
        by_nvars[str(record["num_variables"])].append(record)
    return {"by_query_kind": {key: one(by_kind[key]) for key in sorted(by_kind)},
            "by_num_variables": {key: one(by_nvars[key]) for key in sorted(by_nvars, key=int)}}


def decompose(dataset: Path, kg_dir: Path, compact_predictions: Path,
              expected_dataset_sha256: str | None = None, expected_compact_sha256: str | None = None,
              provenance_level: str = "descriptive_unattested", source_s3_prefix: str | None = None,
              expected_kg_manifest_sha256: str | None = None) -> dict[str, Any]:
    rows, compact, indexed, hashes = read_inputs(
        dataset,
        kg_dir,
        compact_predictions,
        expected_dataset_sha256,
        expected_compact_sha256,
        expected_kg_manifest_sha256,
    )
    records: list[dict[str, Any]] = []
    for idx, path in indexed:
        row, item = rows[idx], json.loads(path.read_text())
        record: dict[str, Any] = {"idx": idx, "official_y": int(float(row["label"])), "yhat": compact["predictions"][idx],
                                  "num_variables": int(row["num_variables"]), "pipeline_valid": isinstance(item, dict) and item.get("valid") is True,
                                  "kg_filename": path.name, "kg_sha256": hashes["kg_files"][idx]["sha256"],
                                  "solver_y_star": None, "query_kind": None, "solver_extension_count": None,
                                  "exact_valid": False, "exact_errors": [], "exact_extension_count": 0, "z": None, "record_errors": []}
        try:
            y_star, kind, ext_count = independent_solver_truth(row["input"])
            record.update(solver_y_star=y_star, query_kind=kind, solver_extension_count=ext_count)
        except Exception as exc:
            record["record_errors"].append(f"solver_exception:{type(exc).__name__}")
        graph = item.get("parsed") if isinstance(item, dict) else None
        if not isinstance(graph, dict):
            record["exact_errors"] = ["graph_not_object"]
        else:
            try:
                valid, errors, extensions = validate_cpdag(graph)
                record.update(exact_valid=bool(valid), exact_errors=list(errors), exact_extension_count=extensions)
                if valid:
                    try:
                        z, _ = cpdag_query_truth(graph, row["input"])
                        record["z"] = int(z)
                    except Exception as exc:
                        record["exact_valid"] = False
                        record["exact_errors"].append(f"query_evaluator_exception:{type(exc).__name__}")
                        record["record_errors"].append(f"query_evaluator_exception:{type(exc).__name__}")
            except Exception as exc:
                record["exact_errors"] = [f"validator_exception:{type(exc).__name__}"]
                record["record_errors"].append(f"validator_exception:{type(exc).__name__}")
        records.append(record)
    n = len(records)
    exact_valid = [r for r in records if r["exact_valid"]]
    solver_records = [r for r in records if r["solver_y_star"] in (0, 1)]
    payload = {
        "schema_version": "corr2cause.generated_graph_query_decomposition.v1",
        "inputs": {"dataset": str(dataset.resolve()), "kg_dir": str(kg_dir.resolve()), "compact_predictions": str(compact_predictions.resolve()), **hashes,
                   "script_sha256": sha256_file(Path(__file__))},
        "provenance": {"level": provenance_level, "source_s3_prefix": source_s3_prefix,
                       "interpretation": "Legacy provenance is descriptive unless the caller supplies external attestation."},
        "evaluator_semantics": {
            "target": (
                "For the supplied CPDAG and fixed hypothesis, z=1 exactly when "
                "the hypothesis holds in every consistent DAG extension; otherwise z=0."
            ),
            "ambiguity_handling": (
                "Corr2Cause asks a universal binary query. A hypothesis that does "
                "not hold across every extension is therefore 0, not NA. Only a "
                "validator/evaluator exception is excluded rather than coerced."
            ),
            "implementation": [
                "analysis/validity_preserving_probe_20260723.py:validate_cpdag",
                "analysis/validity_preserving_probe_20260723.py:cpdag_query_truth",
                "analysis/reference_cpdag_solver.py:eval_hypothesis",
            ],
        },
        "population": {"total": n, "valid_graph": len(exact_valid), "invalid_graph": n - len(exact_valid),
                       "pipeline_invalid": sum(not r["pipeline_valid"] for r in records),
                       "official_vs_solver_disagreement": sum(r["solver_y_star"] in (0, 1) and r["official_y"] != r["solver_y_star"] for r in records),
                       "solver_errors": n - len(solver_records), "record_evaluator_errors": sum(bool(r["record_errors"]) for r in records)},
        "final_model_accuracy_full_population": {"official_label_primary": confusion(records, "official_y"), "solver_truth_sensitivity": confusion(records, "solver_y_star")},
        "exact_valid_decomposition": {"official_label_primary": {"categories": category_view(records, "official_y"), "graph_and_model_metrics": graph_metrics(records, "official_y"), "stratified": stratify(records, "official_y")},
                                      "solver_truth_sensitivity": {"categories": category_view(records, "solver_y_star"), "graph_and_model_metrics": graph_metrics(records, "solver_y_star"), "stratified": stratify(records, "solver_y_star")}},
        "validation": {
            "input_gates_passed": True,
            "record_evaluator_errors": sum(bool(r["record_errors"]) for r in records),
            "solver_errors": n - len(solver_records),
            "outcome_evidence": (
                not any(r["record_errors"] for r in records)
                and len(solver_records) == n
            ),
        },
        "interpretation_guards": [
            "Graph validity is graph-theoretic essential-graph/CPDAG validity only; it does not establish premise consistency.",
            "Graph override/bypass is a behavioral category and does not prove a mechanism.",
            "Legacy provenance is descriptive unless the caller supplies attestation.",
            "Official dataset labels remain primary; independent solver truth is retained as a sensitivity view and never silently relabels records.",
            "Evaluator exceptions are explicit record errors and are excluded from exact-valid graph denominators rather than coerced to binary outcomes.",
        ],
        "records": records,
    }
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--kg-dir", type=Path, required=True)
    parser.add_argument("--compact-predictions", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--expected-dataset-sha256")
    parser.add_argument("--expected-compact-sha256")
    parser.add_argument("--expected-kg-manifest-sha256")
    parser.add_argument("--provenance-level", default="descriptive_unattested")
    parser.add_argument("--source-s3-prefix")
    args = parser.parse_args(argv)
    atomic_json(args.output, decompose(args.dataset, args.kg_dir, args.compact_predictions,
                                       args.expected_dataset_sha256, args.expected_compact_sha256,
                                       args.provenance_level, args.source_s3_prefix,
                                       args.expected_kg_manifest_sha256))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
