#!/usr/bin/env python3
"""Local-only amendment finalizer for the Seed62 path-identity correction.

This reopens exactly the already admitted terminal/tar evidence through the
frozen finalizer's verification helpers.  It never contacts a cluster or
model, and writes only content-addressed amendment records plus a merge report
when the corrected merger leaves no validation errors.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
POST_HOC_MARKER = "POST_HOC_CORRECTED_ANALYSIS"


def _module(name: str, relative: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


frozen_finalizer = _module(
    "seed62_posthoc_frozen_finalizer",
    "scripts/finalize_seed62_turn2_factorial_20260727.py",
)
corrected_merger = _module(
    "seed62_posthoc_corrected_merger",
    "analysis/validate_seed62_turn2_factorial_crosscluster_posthoc_20260727.py",
)


class AmendmentError(ValueError):
    """The admitted evidence cannot support this narrowly scoped amendment."""


def _record(output_root: Path, value: dict[str, Any]) -> tuple[str, Path]:
    body = frozen_finalizer.evidence.canonical_json_bytes(value)
    digest = hashlib.sha256(body).hexdigest()
    path = output_root / "amendment_records" / (digest + ".json")
    frozen_finalizer.evidence.create_if_absent(path, body)
    return digest, path


def amend(evidence_root: Path, output_root: Path) -> dict[str, Any]:
    """Revalidate admitted shards and publish only an error-free correction."""
    missing = frozen_finalizer.wait_for_admissions(evidence_root, None, None)
    if missing:
        status = {
            "schema_version": 1,
            "analysis": POST_HOC_MARKER,
            "state": "WAITING_FOR_EXACT_TERMINAL_TAR_AND_S3_RECEIPT_EVIDENCE",
            "missing": missing,
            "submission_ids": [item.submission_id for item in frozen_finalizer.SHARDS],
        }
        digest, path = _record(output_root, status)
        return {"state": status["state"], "status_record_sha256": digest, "status_record": str(path)}
    verified = [
        frozen_finalizer._verify_admitted_inputs(shard, evidence_root)
        for shard in frozen_finalizer.SHARDS
    ]
    directories: list[Path] = []
    specs: list[dict[str, Any]] = []
    validation_records: list[str] = []
    for shard, input_value in zip(frozen_finalizer.SHARDS, verified):
        directory = output_root / "extracted_admitted_tars" / input_value["tar_sha256"]
        if directory.exists():
            expected_tree = frozen_finalizer._artifact_manifest_from_admission(input_value["manifest"])
            if frozen_finalizer._tree_manifest(directory) != expected_tree:
                raise AmendmentError("existing_content_addressed_extraction_mismatch")
        else:
            frozen_finalizer.extract_admitted_tar(input_value["archive"], input_value["manifest"], directory)
        spec = frozen_finalizer._absolute_spec(shard.spec_path, directory, input_value["raw_terminal"])
        check = frozen_finalizer.strict_collector.validate(
            launch_manifest=Path(spec["launch_manifest"]),
            ray_terminal_json=Path(spec["ray_terminal_json"]),
            receipt_path=Path(spec["receipt"]),
            runtime_observation_path=Path(spec["runtime_observation"]),
            remote_receipt_capture_path=Path(spec["remote_receipt_capture"]),
            artifact_dir=directory,
            expected_submission_id=spec["expected_submission_id"],
            expected_s3_uri=spec["expected_s3_uri"],
            expected_shard_index=int(spec["expected_shard_index"]),
        )
        record = {
            "schema_version": 1,
            "analysis": POST_HOC_MARKER,
            "stage": "strict_shard_revalidation",
            "submission_id": shard.submission_id,
            "shard_index": shard.shard_index,
            "tar_sha256": input_value["tar_sha256"],
            "staging_hashes": input_value["staging_hashes"],
            "strict_validation": check,
        }
        digest, _ = _record(output_root, record)
        validation_records.append(digest)
        directories.append(directory)
        specs.append(spec)
    merged = corrected_merger.merge(
        directories,
        ROOT / "datasets/corr2cause/test.csv",
        ROOT / "analysis/oracle_cpdag_id.json",
        specs,
    )
    merge_record = {
        "schema_version": 1,
        "analysis": POST_HOC_MARKER,
        "stage": "corrected_crosscluster_merge",
        "submission_ids": [item.submission_id for item in frozen_finalizer.SHARDS],
        "validation_record_sha256": validation_records,
        "merge": merged,
    }
    merge_digest, merge_path = _record(output_root, merge_record)
    complete = (
        merged.get("merge_valid") is True
        and merged.get("outcome_evidence") is True
        and merged.get("validation_errors") == []
    )
    status = {
        "schema_version": 1,
        "analysis": POST_HOC_MARKER,
        "state": "COMPLETE" if complete else "VALIDATION_OR_MERGE_FAILED",
        "submission_ids": [item.submission_id for item in frozen_finalizer.SHARDS],
        "validation_record_sha256": validation_records,
        "merge_record_sha256": merge_digest,
        "validation_error_count": len(merged.get("validation_errors", [])),
    }
    status_digest, status_path = _record(output_root, status)
    if complete:
        frozen_finalizer._write_once(output_root / "merged_report.json", merged)
    return {
        "state": status["state"],
        "status_record_sha256": status_digest,
        "status_record": str(status_path),
        "merge_record_sha256": merge_digest,
        "merge_record": str(merge_path),
        "validation_record_sha256": validation_records,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = amend(args.evidence_root, args.output_root)
    except (
        AmendmentError,
        OSError,
        ValueError,
        json.JSONDecodeError,
        frozen_finalizer.evidence.EvidenceError,
    ) as exc:
        print(json.dumps({"state": "INVALID", "error": str(exc)}, sort_keys=True))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0 if result["state"] in {
        "COMPLETE",
        "WAITING_FOR_EXACT_TERMINAL_TAR_AND_S3_RECEIPT_EVIDENCE",
    } else 1


if __name__ == "__main__":
    raise SystemExit(main())
