#!/usr/bin/env python3
"""Fail-closed post-hoc correction for the frozen Seed62 cross-cluster merger.

The frozen merger is retained verbatim.  This wrapper may remove its single
path-identity false negative only after independently proving that the two
frozen manifests differ solely in the three descriptive, worker-local source
paths.  It neither replaces the frozen validation nor relaxes any content,
protocol, model, decoder, dataset, oracle, or global-ID identity check.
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
FROZEN_MERGER_RELATIVE = "analysis/validate_seed62_turn2_factorial_crosscluster_20260727.py"
FROZEN_MERGER_SHA256 = "92843ab01caac6e2e55067897c5a31795c3483db8041bb27464865b4bc4a093e"
POST_HOC_MARKER = "POST_HOC_CORRECTED_ANALYSIS"
SOURCE_LOCAL_PATH_FIELDS = frozenset({"plan", "results", "validation"})
CORRECTION_SCOPE = (
    "Remove cross_shard_frozen_identity_mismatch only when the frozen source "
    "objects have identical keys and values except named absolute worker-local "
    "source.plan/results/validation strings."
)


def _module(name: str, relative: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


frozen_merger = _module("seed62_posthoc_frozen_merger", FROZEN_MERGER_RELATIVE)


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_frozen_merger() -> str:
    """Require the exact, named frozen merger before applying any amendment."""
    actual = _sha256_file(ROOT / FROZEN_MERGER_RELATIVE)
    if actual != FROZEN_MERGER_SHA256:
        raise ValueError("frozen_merger_sha256_mismatch")
    return actual


def _absolute_local_path(value: Any) -> bool:
    return isinstance(value, str) and Path(value).is_absolute()


def path_only_frozen_identity_mismatch(manifests: list[dict[str, Any]]) -> bool:
    """Return true only for the narrowly documented source-path difference."""
    if len(manifests) != 2 or not all(isinstance(item, dict) for item in manifests):
        return False
    base = manifests[0]
    candidate = manifests[1]
    for key in frozen_merger.INVARIANT_MANIFEST_KEYS:
        if key != "source" and candidate.get(key) != base.get(key):
            return False
    left, right = base.get("source"), candidate.get("source")
    if not isinstance(left, dict) or not isinstance(right, dict):
        return False
    if left.keys() != right.keys():
        return False
    saw_local_path_difference = False
    for key, left_value in left.items():
        right_value = right[key]
        if left_value == right_value:
            continue
        if (
            key in SOURCE_LOCAL_PATH_FIELDS
            and _absolute_local_path(left_value)
            and _absolute_local_path(right_value)
        ):
            saw_local_path_difference = True
            continue
        return False
    return saw_local_path_difference


def _post_hoc_metadata(
    original_errors: list[Any], applied: bool
) -> dict[str, Any]:
    return {
        "analysis": POST_HOC_MARKER,
        "frozen_merger_sha256": verify_frozen_merger(),
        "correction_scope": CORRECTION_SCOPE,
        "original_validation_errors": original_errors,
        "path_only_source_identity_verified": applied,
    }


def merge(
    shard_dirs: list[Path],
    dataset: Path,
    oracle: Path,
    collection_specs: list[dict[str, Any]],
) -> dict[str, Any]:
    """Run the frozen merger, then correct its one proven path-only error."""
    verify_frozen_merger()
    original = frozen_merger.merge(shard_dirs, dataset, oracle, collection_specs)
    result = dict(original)
    original_errors = list(original.get("validation_errors", []))
    applied = False
    if original_errors.count("cross_shard_frozen_identity_mismatch") == 1:
        try:
            manifests = [
                json.loads((Path(directory) / "frozen_manifest.json").read_text())
                for directory in shard_dirs
            ]
        except (OSError, json.JSONDecodeError):
            manifests = []
        if path_only_frozen_identity_mismatch(manifests):
            remaining_errors = list(original_errors)
            remaining_errors.remove("cross_shard_frozen_identity_mismatch")
            result["validation_errors"] = remaining_errors
            result["outcome_evidence"] = not remaining_errors
            result["merge_valid"] = not remaining_errors
            applied = True
    result["post_hoc_correction"] = _post_hoc_metadata(original_errors, applied)
    return result


def _load(path: Path) -> Any:
    return json.loads(path.read_text())


def _write_once(path: Path, value: dict[str, Any]) -> None:
    body = json.dumps(value, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    if path.exists():
        if not path.is_file() or path.is_symlink() or path.read_bytes() != body:
            raise ValueError("refusing_to_overwrite_nonidentical_merged_report")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("xb") as handle:
            handle.write(body)
    except FileExistsError:
        if path.read_bytes() != body:
            raise ValueError("refusing_to_overwrite_nonidentical_merged_report")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", action="append", required=True)
    parser.add_argument("--collection-spec", action="append", required=True)
    parser.add_argument("--dataset", default=str(ROOT / "datasets/corr2cause/test.csv"))
    parser.add_argument("--oracle", default=str(ROOT / "analysis/oracle_cpdag_id.json"))
    parser.add_argument("--merged-report", type=Path)
    args = parser.parse_args(argv)
    try:
        collection_specs = [_load(Path(path)) for path in args.collection_spec]
        value = merge(
            [Path(path) for path in args.out],
            Path(args.dataset),
            Path(args.oracle),
            collection_specs,
        )
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"outcome_evidence": False, "validation_errors": [str(exc)]}, sort_keys=True))
        return 1
    if args.merged_report and value.get("merge_valid") is True:
        _write_once(args.merged_report, value)
    print(json.dumps(value, sort_keys=True))
    return 0 if value.get("merge_valid") is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
