#!/usr/bin/env python3
"""Reproducible, graph-theoretic CPDAG audit for the frozen full-64 run.

The audit intentionally validates the *raw parsed* Turn-1 graph, including
graphs that the runner did not subsequently materialize as ``predicted_graph``.
It is an offline report: no model, dataset, or premise is re-run or repaired.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RESULTS = (
    ROOT
    / "experiments/rebuttal_20260725/gold_decomposition/nextron_tp2_full64/output/full64/results.json"
)
SCHEMA_FIELDS = ("variables", "skeleton", "non_adjacent", "v_structures", "directed", "undirected")
GRAPH_FIELDS = ("variables", "skeleton", "v_structures", "directed", "undirected")

if str(ROOT / "analysis") not in sys.path:
    sys.path.insert(0, str(ROOT / "analysis"))
from validity_preserving_probe_20260723 import validate_cpdag  # noqa: E402


def _canonical_fields(graph: dict[str, Any], fields: tuple[str, ...]) -> dict[str, list[Any]]:
    """Canonicalize list ordering only; tokens retain their reported meaning."""
    return {field: sorted(graph[field]) for field in fields}


def _validate(graph: Any) -> tuple[bool, list[str], int]:
    """Run the shared validator while making malformed persisted JSON reportable."""
    if not isinstance(graph, dict):
        return False, ["graph_not_object"], 0
    try:
        return validate_cpdag(graph)
    except Exception as exc:  # Defensive: a corrupt artifact should not abort an audit.
        return False, [f"validator_exception:{type(exc).__name__}"], 0


def _graph_equal(left: Any, right: Any, fields: tuple[str, ...]) -> bool:
    if not isinstance(left, dict) or not isinstance(right, dict):
        return False
    try:
        return _canonical_fields(left, fields) == _canonical_fields(right, fields)
    except (KeyError, TypeError):
        return False


def _rate(numerator: int, denominator: int) -> float:
    return numerator / denominator if denominator else 0.0


def audit_results(results_path: Path) -> dict[str, Any]:
    """Audit persisted records and return a JSON-serializable report."""
    payload = json.loads(results_path.read_text())
    records = payload.get("records") if isinstance(payload, dict) else None
    if not isinstance(records, list):
        raise ValueError("results JSON must be an object with a list-valued 'records'")

    missing_ids: list[Any] = []
    invalid_records: list[dict[str, Any]] = []
    valid_count = 0
    present_count = 0
    errors = Counter()
    gold_invalid_records: list[dict[str, Any]] = []
    gold_valid_count = 0
    full_payload_matches: list[Any] = []
    graph_semantic_matches: list[Any] = []

    for position, record in enumerate(records):
        idx = record.get("idx", position) if isinstance(record, dict) else position
        if not isinstance(record, dict):
            missing_ids.append(idx)
            invalid_records.append({"idx": idx, "errors": ["record_not_object"], "extension_count": 0})
            errors["record_not_object"] += 1
            continue

        raw = record.get("predicted_graph_raw_parsed")
        if raw is None:
            missing_ids.append(idx)
        else:
            present_count += 1
            valid, graph_errors, extensions = _validate(raw)
            errors.update(graph_errors)
            if valid:
                valid_count += 1
            else:
                invalid_records.append(
                    {"idx": idx, "errors": graph_errors, "extension_count": extensions}
                )

        gold = record.get("gold_graph")
        gold_valid, gold_errors, gold_extensions = _validate(gold)
        if gold_valid:
            gold_valid_count += 1
        else:
            gold_invalid_records.append(
                {"idx": idx, "errors": gold_errors, "extension_count": gold_extensions}
            )

        # This is a full-schema, order-insensitive equality check.  It is
        # deliberately separate from the CPDAG-only comparison below.
        if raw is not None and _graph_equal(raw, gold, SCHEMA_FIELDS):
            full_payload_matches.append(idx)
        # The graph-theoretic semantics checked by validate_cpdag do not use
        # non_adjacent/sepset strings, so state this narrower comparison too.
        if raw is not None and _graph_equal(raw, gold, GRAPH_FIELDS):
            graph_semantic_matches.append(idx)

    total = len(records)
    missing_count = len(missing_ids)
    invalid_count = len(invalid_records)
    full_payload_mismatch_ids = [
        record.get("idx", position)
        for position, record in enumerate(records)
        if not isinstance(record, dict)
        or record.get("predicted_graph_raw_parsed") is None
        or record.get("idx", position) not in full_payload_matches
    ]
    graph_semantic_mismatch_ids = [
        record.get("idx", position)
        for position, record in enumerate(records)
        if not isinstance(record, dict)
        or record.get("predicted_graph_raw_parsed") is None
        or record.get("idx", position) not in graph_semantic_matches
    ]

    return {
        "schema_version": "turn1_full_cpdag_validity_audit.v1",
        "results_path": str(results_path.resolve()),
        "population": {
            "total_records": total,
            "predicted_graph_raw_parsed_present": present_count,
            "predicted_graph_raw_parsed_missing": missing_count,
            "missing_predicted_graph_raw_parsed_ids": missing_ids,
        },
        "predicted_raw_graph_theoretic_cpdag_validity": {
            "valid": valid_count,
            "invalid": invalid_count,
            "valid_overall_rate": _rate(valid_count, total),
            "valid_among_present_rate": _rate(valid_count, present_count),
            "error_code_counts": dict(sorted(errors.items())),
            "invalid_records": invalid_records,
            "interpretation": (
                "This is graph-theoretic essential-graph/CPDAG validity for raw parsed "
                "graphs. It is not a complete summary semantic-validity metric."
            ),
        },
        "gold_graph_theoretic_cpdag_control": {
            "valid": gold_valid_count,
            "invalid": len(gold_invalid_records),
            "total": total,
            "valid_rate": _rate(gold_valid_count, total),
            "invalid_records": gold_invalid_records,
        },
        "exact_match_to_gold_order_insensitive": {
            "full_schema_payload": {
                "matches": len(full_payload_matches),
                "matches_among_present_rate": _rate(len(full_payload_matches), present_count),
                "matching_ids": full_payload_matches,
                "mismatching_or_missing_ids": full_payload_mismatch_ids,
                "definition": "Every schema field is compared after sorting its list; token text is otherwise unchanged.",
            },
            "cpdag_graph_fields_only": {
                "matches": len(graph_semantic_matches),
                "matches_among_present_rate": _rate(len(graph_semantic_matches), present_count),
                "matching_ids": graph_semantic_matches,
                "mismatching_or_missing_ids": graph_semantic_mismatch_ids,
                "definition": "variables, skeleton, v_structures, directed, and undirected after order canonicalization; excludes non_adjacent.",
            },
        },
        "validator_scope_and_boundaries": {
            "validator": "analysis/validity_preserving_probe_20260723.py:validate_cpdag",
            "checks": [
                "schema/list shape and duplicate list entries",
                "PDAG extension existence, acyclicity, and stored v-structures",
                "whether directed versus undirected edges equal the essential graph induced by all valid extensions",
            ],
            "non_adjacent_and_sepset_boundary": (
                "non_adjacent is required to be a list and participates in duplicate detection, but its tokens and "
                "sepsets are not parsed or validated by validate_cpdag."
            ),
            "premise_consistency_boundary": (
                "This offline graph-only audit does not reconstruct the source premise, verify CI/sepset claims, "
                "or compare a graph to premise-derived/oracle constraints."
            ),
        },
    }


def audit_kg_dir(kg_dir: Path) -> dict[str, Any]:
    """Audit KG-generation sample files without using a dataset or oracle.

    ``valid`` is the generation pipeline's persisted flag.  The exact CPDAG
    result is independently recomputed with the shared graph validator and is
    reported both across all files and conditional on that pipeline flag.
    """
    files = sorted(kg_dir.glob("sample_*.json"), key=lambda path: path.name)
    sample_pattern = re.compile(r"sample_(\d+)\.json\Z")
    indexed: list[tuple[int, Path]] = []
    unindexed_names: list[str] = []
    for path in files:
        match = sample_pattern.fullmatch(path.name)
        if match is None:
            unindexed_names.append(path.name)
        else:
            indexed.append((int(match.group(1)), path))
    indexed.sort()
    indices = [index for index, _ in indexed]
    duplicate_indices = sorted(index for index, count in Counter(indices).items() if count > 1)
    expected = list(range(indices[-1] + 1)) if indices else []
    missing_indices = sorted(set(expected) - set(indices))

    pipeline_valid = 0
    exact_valid = 0
    exact_valid_given_pipeline_valid = 0
    error_counts = Counter()
    invalid_records: list[dict[str, Any]] = []
    unreadable_files: list[dict[str, str]] = []
    for index, path in indexed:
        try:
            item = json.loads(path.read_text())
        except Exception as exc:
            errors = [f"artifact_unreadable:{type(exc).__name__}"]
            error_counts.update(errors)
            invalid_records.append({"index": index, "filename": path.name, "errors": errors, "extension_count": 0})
            unreadable_files.append({"filename": path.name, "error": type(exc).__name__})
            continue
        is_pipeline_valid = isinstance(item, dict) and item.get("valid") is True
        if is_pipeline_valid:
            pipeline_valid += 1
        graph = item.get("parsed") if isinstance(item, dict) else None
        valid, graph_errors, extensions = _validate(graph)
        if valid:
            exact_valid += 1
            if is_pipeline_valid:
                exact_valid_given_pipeline_valid += 1
        else:
            error_counts.update(graph_errors)
            invalid_records.append(
                {"index": index, "filename": path.name, "errors": graph_errors, "extension_count": extensions}
            )

    total = len(files)
    return {
        "schema_version": "turn1_full_cpdag_validity_audit.kg.v1",
        "mode": "kg_generation_graph_only",
        "kg_dir": str(kg_dir.resolve()),
        "n_files": total,
        "pipeline_valid": {
            "valid": pipeline_valid,
            "overall_rate": _rate(pipeline_valid, total),
            "definition": "Persisted sample JSON has valid exactly equal to true.",
        },
        "exact_essential_graph_cpdag_validity": {
            "valid": exact_valid,
            "invalid": total - exact_valid,
            "overall_rate": _rate(exact_valid, total),
            "valid_given_pipeline_valid": exact_valid_given_pipeline_valid,
            "conditional_rate_given_pipeline_valid": _rate(exact_valid_given_pipeline_valid, pipeline_valid),
            "error_code_counts": dict(sorted(error_counts.items())),
            "invalid_records": invalid_records,
            "validator": "analysis/validity_preserving_probe_20260723.py:validate_cpdag",
        },
        "filename_index_continuity": {
            "indexed_files": len(indexed),
            "unindexed_sample_filenames": unindexed_names,
            "first_index": indices[0] if indices else None,
            "last_index": indices[-1] if indices else None,
            "duplicate_indices": duplicate_indices,
            "missing_indices_from_zero_through_last": missing_indices,
            "continuous_zero_based": bool(indices) and indices == expected and not duplicate_indices,
        },
        "scope_and_boundaries": {
            "graph_only": (
                "KG mode audits only each persisted parsed graph. It does not validate non_adjacent/sepset token "
                "semantics or consistency with the source premise."
            ),
            "non_adjacent_boundary": (
                "validate_cpdag requires non_adjacent to be a list and detects duplicate entries, but does not parse "
                "or validate its sepsets."
            ),
            "turn2_boundary": (
                "KG artifacts are Turn-1 only. In the E5 oracle-CPDAG run, final Turn-2 prompting uses an "
                "oracle replacement, so this report must not be interpreted as an audit of its final Turn-2 input."
            ),
        },
        "unreadable_files": unreadable_files,
    }


def atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp")
    temporary.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    os.replace(temporary, path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--results", type=Path, help="n=64 results.json to audit (the default mode)")
    source.add_argument("--kg-dir", type=Path, help="KG-generation directory of sample_*.json files to audit")
    parser.add_argument("--output", type=Path, help="optional JSON report destination (written atomically)")
    args = parser.parse_args(argv)
    report = audit_kg_dir(args.kg_dir) if args.kg_dir is not None else audit_results(args.results or DEFAULT_RESULTS)
    if args.output is None:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        atomic_json(args.output, report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
