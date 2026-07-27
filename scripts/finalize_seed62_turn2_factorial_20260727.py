#!/usr/bin/env python3
"""Fail-closed local finalizer for the frozen Seed62 factorial pair.

This program never contacts Ray, Kubernetes, or object storage.  It waits only
for immutable local terminal/tar admissions and independently captured S3
final-receipt evidence, admits no replacement candidate, and finalizes the two
submission IDs named below in their frozen shard order.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import shutil
import sys
import tarfile
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE_ROOT = ROOT / "experiments/rebuttal_20260726/terminal_evidence_20260727"
DEFAULT_OUTPUT_ROOT = ROOT / "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial"


def _module(name: str, relative: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


evidence = _module("seed62_finalizer_evidence", "scripts/rebuttal_terminal_evidence_20260727.py")
strict_collector = _module("seed62_finalizer_strict", "analysis/validate_seed62_factorial_collected_shard_20260727.py")
merger = _module("seed62_finalizer_merger", "analysis/validate_seed62_turn2_factorial_crosscluster_20260727.py")


@dataclass(frozen=True)
class Shard:
    submission_id: str
    shard_index: int
    spec_path: Path
    metadata_contract: Path
    metadata_contract_sha256: str


SHARDS = (
    Shard(
        "raysubmit_Seed62T2FactBLCR0V2", 0,
        ROOT / "experiments/rebuttal_20260726/gold_cpdag_decomposition/seed62-factorial-shard0-blcr-v2.collection-spec.prepared.json",
        DEFAULT_EVIDENCE_ROOT / "contracts/raysubmit_Seed62T2FactBLCR0V2.metadata.json",
        "04d09ac170fedd584fa8ea9cdb6016a34d92ff14a6740508f0b4ad474f55720e",
    ),
    Shard(
        "raysubmit_Seed62T2FactPetko1V2", 1,
        ROOT / "experiments/rebuttal_20260726/gold_cpdag_decomposition/seed62-factorial-shard1-petko-v2.collection-spec.prepared.json",
        DEFAULT_EVIDENCE_ROOT / "contracts/raysubmit_Seed62T2FactPetko1V2.metadata.json",
        "021c86cde5113c3259e1163d27358d37c5e7c39240cb88618c8077c973ad020c",
    ),
)


class FinalizationError(ValueError):
    """A local input does not prove the frozen finalization contract."""


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _canonical(path: Path, label: str) -> tuple[bytes, dict[str, Any]]:
    if path.is_symlink() or not path.is_file():
        raise FinalizationError(label + "_not_plain_file")
    try:
        raw = path.read_bytes()
        value = evidence.strict_json_loads(raw, require_object=True)
    except (OSError, evidence.EvidenceError) as exc:
        raise FinalizationError(label + "_invalid_json") from exc
    if raw != evidence.canonical_json_bytes(value):
        raise FinalizationError(label + "_not_canonical_json")
    return raw, value


def _content(root: Path, relative: Path, digest: str, label: str) -> bytes:
    path = root / relative
    if path.is_symlink() or not path.is_file():
        raise FinalizationError(label + "_not_plain_file")
    try:
        return evidence.verify_content_addressed_file(path, digest)
    except evidence.EvidenceError as exc:
        raise FinalizationError(label + "_content_hash_mismatch") from exc


def _admission_name(submission_id: str) -> str:
    return _sha256(submission_id.encode("utf-8"))


def _required_admissions(evidence_root: Path) -> list[str]:
    missing: list[str] = []
    for shard in SHARDS:
        name = _admission_name(shard.submission_id) + ".json"
        for kind in ("admissions", "tar_admissions"):
            path = evidence_root / kind / name
            if not path.is_file() or path.is_symlink():
                missing.append(kind + ":" + shard.submission_id)
        try:
            specification = json.loads(shard.spec_path.read_text())
            receipt_capture = ROOT / specification["remote_receipt_capture"]
        except (OSError, KeyError, json.JSONDecodeError):
            missing.append("remote_receipt_capture_spec:" + shard.submission_id)
        else:
            if not receipt_capture.is_file() or receipt_capture.is_symlink():
                missing.append("remote_receipt_capture:" + shard.submission_id)
    return missing


def wait_for_admissions(evidence_root: Path, interval_seconds: float | None,
                        timeout_seconds: float | None) -> list[str]:
    """Wait exclusively on the four local immutable admission markers."""
    started = time.monotonic()
    while True:
        missing = _required_admissions(evidence_root)
        if not missing or interval_seconds is None:
            return missing
        if timeout_seconds is not None and time.monotonic() - started >= timeout_seconds:
            return missing
        time.sleep(interval_seconds)


def _contract(path: Path, expected_sha256: str) -> dict[str, Any]:
    """Load the preterminal contract without imposing a JSON whitespace form."""
    if path.is_symlink() or not path.is_file():
        raise FinalizationError("metadata_contract_not_plain_file")
    raw = path.read_bytes()
    if _sha256(raw) != expected_sha256:
        raise FinalizationError("metadata_contract_hash_mismatch")
    try:
        value = evidence.strict_json_loads(raw, require_object=True)
    except evidence.EvidenceError as exc:
        raise FinalizationError("metadata_contract_invalid_json") from exc
    if not value:
        raise FinalizationError("metadata_contract_empty")
    return value


def _verify_admitted_inputs(shard: Shard, evidence_root: Path) -> dict[str, Any]:
    """Verify the terminal-to-tar chain before touching a tar extractor."""
    name = _admission_name(shard.submission_id)
    for category in ("terminal", "tar"):
        directory = evidence_root / "conflicts" / category
        if directory.exists():
            if directory.is_symlink() or not directory.is_dir():
                raise FinalizationError(category + "_conflict_directory_invalid")
            if any(path.name.startswith(name + ".") for path in directory.iterdir()):
                raise FinalizationError(category + "_admission_conflict_present")
    terminal_raw, terminal = _canonical(evidence_root / "admissions" / (name + ".json"), "terminal_admission")
    terminal_keys = {"schema_version", "mapping_sha256", "submission_id", "raw_sha256", "projected_terminal", "capture_sha256"}
    if set(terminal) != terminal_keys or terminal.get("schema_version") != "terminal-admission/v1":
        raise FinalizationError("terminal_admission_schema")
    mapping_hash, raw_hash, capture_hash = (terminal.get(key) for key in ("mapping_sha256", "raw_sha256", "capture_sha256"))
    if terminal.get("submission_id") != shard.submission_id or not all(isinstance(value, str) and len(value) == 64 for value in (mapping_hash, raw_hash, capture_hash)):
        raise FinalizationError("terminal_admission_identity")
    mapping_raw, mapping = _canonical(evidence_root / "mappings" / (mapping_hash + ".json"), "frozen_mapping")
    if evidence.canonical_hash(mapping) != mapping_hash:
        raise FinalizationError("frozen_mapping_hash_mismatch")
    evidence.validate_control_plane_mapping(mapping)
    projected = evidence.validate_projected_terminal(terminal["projected_terminal"])
    expected_metadata = _contract(
        shard.metadata_contract,
        shard.metadata_contract_sha256,
    )
    if projected.get("submission_id") != shard.submission_id or projected.get("selected_metadata") != expected_metadata:
        raise FinalizationError("projected_terminal_exact_contract_mismatch")
    capture_bytes = _content(evidence_root, Path("captures") / (capture_hash + ".json"), capture_hash, "terminal_capture")
    capture = evidence.strict_json_loads(capture_bytes, require_object=True)
    capture_keys = {"schema_version", "mapping_sha256", "submission_id", "endpoint", "capture_utc", "pre_observation_sha256", "post_observation_sha256", "response_sha256", "response_length", "response_path", "projected_terminal"}
    if set(capture) != capture_keys or capture.get("schema_version") != evidence.CAPTURE_SCHEMA_VERSION:
        raise FinalizationError("terminal_capture_schema")
    if (capture.get("mapping_sha256") != mapping_hash or capture.get("submission_id") != shard.submission_id
            or capture.get("response_sha256") != raw_hash or capture.get("projected_terminal") != projected
            or capture.get("response_path") != f"raw/{raw_hash}.json"):
        raise FinalizationError("terminal_capture_provenance")
    evidence.validate_projected_terminal(projected, capture.get("capture_utc"))
    raw_terminal = _content(evidence_root, Path("raw") / (raw_hash + ".json"), raw_hash, "raw_terminal")
    if capture.get("response_length") != len(raw_terminal):
        raise FinalizationError("raw_terminal_length_mismatch")
    raw_value = evidence.strict_json_loads(raw_terminal, require_object=True)
    if evidence.projected_terminal(raw_value, shard.submission_id, expected_metadata) != projected:
        raise FinalizationError("raw_terminal_projection_mismatch")
    tar_raw, tar = _canonical(evidence_root / "tar_admissions" / (name + ".json"), "tar_admission")
    tar_keys = {"schema_version", "mapping_sha256", "submission_id", "terminal_capture_sha256", "source", "tar_sha256", "manifest", "manifest_root_sha256"}
    if set(tar) != tar_keys or tar.get("schema_version") != evidence.TAR_SCHEMA_VERSION:
        raise FinalizationError("tar_admission_schema")
    tar_hash, manifest_hash = tar.get("tar_sha256"), tar.get("manifest_root_sha256")
    if (tar.get("mapping_sha256") != mapping_hash or tar.get("submission_id") != shard.submission_id
            or tar.get("terminal_capture_sha256") != capture_hash
            or not isinstance(tar_hash, str) or not isinstance(manifest_hash, str)):
        raise FinalizationError("tar_admission_identity")
    evidence.validate_tar_source(tar.get("source"))
    archive = evidence_root / "raw_tar" / (tar_hash + ".tar")
    archive_bytes = _content(evidence_root, Path("raw_tar") / (tar_hash + ".tar"), tar_hash, "raw_tar")
    manifest, computed_manifest_hash = evidence.tar_member_manifest(archive_bytes)
    if tar.get("manifest") != manifest or manifest_hash != computed_manifest_hash:
        raise FinalizationError("raw_tar_manifest_mismatch")
    return {
        "archive": archive, "manifest": manifest, "raw_terminal": evidence_root / "raw" / (raw_hash + ".json"),
        "tar_sha256": tar_hash, "staging_hashes": {
            "mapping_sha256": mapping_hash, "terminal_admission_sha256": _sha256(terminal_raw),
            "terminal_capture_sha256": capture_hash, "raw_terminal_sha256": raw_hash,
            "tar_admission_sha256": _sha256(tar_raw), "raw_tar_sha256": tar_hash,
            "tar_manifest_root_sha256": manifest_hash, "tar_source_sha256": evidence.canonical_hash(tar["source"]),
            "frozen_mapping_sha256": _sha256(mapping_raw),
        },
    }


def _tree_manifest(root: Path) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise FinalizationError("extracted_tree_contains_symlink")
        if path.is_file():
            result.append({"path": path.relative_to(root).as_posix(), "type": "file", "size": path.stat().st_size, "sha256": _sha256_file(path)})
        elif not path.is_dir():
            raise FinalizationError("extracted_tree_contains_nonregular_member")
    return result


def _project_manifest(manifest: list[dict[str, Any]], prefix: str) -> list[dict[str, Any]]:
    projected: list[dict[str, Any]] = []
    marker = prefix + "/" if prefix else ""
    for member in manifest:
        path = member.get("path")
        if not isinstance(path, str) or (marker and not path.startswith(marker)):
            raise FinalizationError("admitted_tar_contains_outside_artifact_root")
        item = dict(member)
        item["path"] = path[len(marker):] if marker else path
        projected.append(item)
    return projected


def _artifact_manifest_from_admission(manifest: list[dict[str, Any]]) -> list[dict[str, Any]]:
    roots = []
    for member in manifest:
        path = member.get("path") if isinstance(member, dict) else None
        if isinstance(path, str) and path.endswith("frozen_manifest.json"):
            roots.append(path[:-len("frozen_manifest.json")].rstrip("/"))
    if len(roots) != 1:
        raise FinalizationError("admitted_tar_expected_exactly_one_artifact_root")
    return _project_manifest(manifest, roots[0])


def extract_admitted_tar(archive_path: Path, admitted_manifest: list[dict[str, Any]], destination: Path) -> Path:
    """Extract only regular admitted members and preserve the exact tree hash."""
    if destination.exists():
        raise FinalizationError("content_addressed_extraction_already_exists")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".seed62-finalize-", dir=destination.parent) as temporary:
        extracted = Path(temporary) / "extract"
        try:
            with tarfile.open(archive_path, mode="r:*") as archive:
                members = archive.getmembers()
                seen: set[str] = set()
                for member in members:
                    pure = PurePosixPath(member.name)
                    if (not member.name or pure.is_absolute() or any(part in ("", ".", "..") for part in pure.parts)
                            or member.name in seen or (not member.isdir() and not member.isfile()) or member.issym() or member.islnk()):
                        raise FinalizationError("unsafe_tar_member")
                    seen.add(member.name)
                    target = extracted.joinpath(*pure.parts)
                    if member.isdir():
                        target.mkdir(parents=True, exist_ok=True)
                    else:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        source = archive.extractfile(member)
                        if source is None:
                            raise FinalizationError("unreadable_tar_member")
                        with source, target.open("xb") as output:
                            shutil.copyfileobj(source, output)
        except (OSError, tarfile.TarError) as exc:
            raise FinalizationError("unsafe_or_unreadable_tar") from exc
        candidates = [item for item in [extracted, *extracted.rglob("*")]
                      if item.is_dir() and (item / "frozen_manifest.json").is_file()]
        if len(candidates) != 1:
            raise FinalizationError("expected_exactly_one_artifact_root")
        artifact_root = candidates[0]
        prefix = artifact_root.relative_to(extracted).as_posix()
        if prefix == ".":
            prefix = ""
        if _tree_manifest(artifact_root) != _project_manifest(admitted_manifest, prefix):
            raise FinalizationError("extracted_tree_not_exact_admitted_manifest")
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(artifact_root), destination)
    return destination


def _record(output_root: Path, value: dict[str, Any]) -> tuple[str, Path]:
    body = evidence.canonical_json_bytes(value)
    digest = _sha256(body)
    path = output_root / "finalizer_records" / (digest + ".json")
    evidence.create_if_absent(path, body)
    return digest, path


def _absolute_spec(spec_path: Path, artifact_dir: Path, raw_terminal: Path) -> dict[str, Any]:
    value = json.loads(spec_path.read_text())
    for key in ("launch_manifest", "runtime_observation", "remote_receipt_capture"):
        value[key] = str((ROOT / value[key]).resolve())
    value["artifact_dir"] = str(artifact_dir)
    value["ray_terminal_json"] = str(raw_terminal)
    value["receipt"] = str(artifact_dir / "s3_receipts/final.json")
    return value


def _write_once(path: Path, value: dict[str, Any]) -> None:
    body = evidence.canonical_json_bytes(value) + b"\n"
    if path.exists():
        if path.is_symlink() or not path.is_file() or path.read_bytes() != body:
            raise FinalizationError("refusing_to_overwrite_nonidentical_final_report")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".seed62-final-report-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(body)
            handle.flush()
            os.fsync(handle.fileno())
        os.link(temporary, path)
    except FileExistsError:
        if path.read_bytes() != body:
            raise FinalizationError("refusing_to_overwrite_nonidentical_final_report")
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def finalize(evidence_root: Path = DEFAULT_EVIDENCE_ROOT, output_root: Path = DEFAULT_OUTPUT_ROOT,
             wait_seconds: float | None = None, timeout_seconds: float | None = None) -> dict[str, Any]:
    missing = wait_for_admissions(evidence_root, wait_seconds, timeout_seconds)
    if missing:
        status = {"schema_version": 1, "protocol": "seed62-factorial-strict-finalizer-20260727", "state": "WAITING_FOR_EXACT_TERMINAL_TAR_AND_S3_RECEIPT_EVIDENCE", "missing": missing,
                  "submission_ids": [item.submission_id for item in SHARDS]}
        digest, path = _record(output_root, status)
        return {"state": status["state"], "status_record_sha256": digest, "status_record": str(path), "missing": missing}
    verified = [_verify_admitted_inputs(shard, evidence_root) for shard in SHARDS]
    dirs: list[Path] = []
    specs: list[dict[str, Any]] = []
    validation_records: list[str] = []
    for shard, input_value in zip(SHARDS, verified):
        directory = output_root / "extracted_admitted_tars" / input_value["tar_sha256"]
        if directory.exists():
            # Re-extract to a sibling temporary path and compare manifests; a
            # pre-existing directory is never silently trusted or overwritten.
            if _tree_manifest(directory) != _artifact_manifest_from_admission(input_value["manifest"]):
                raise FinalizationError("existing_content_addressed_extraction_mismatch")
        else:
            extract_admitted_tar(input_value["archive"], input_value["manifest"], directory)
        spec = _absolute_spec(shard.spec_path, directory, input_value["raw_terminal"])
        check = strict_collector.validate(
            launch_manifest=Path(spec["launch_manifest"]), ray_terminal_json=Path(spec["ray_terminal_json"]),
            receipt_path=Path(spec["receipt"]), runtime_observation_path=Path(spec["runtime_observation"]),
            remote_receipt_capture_path=Path(spec["remote_receipt_capture"]), artifact_dir=directory,
            expected_submission_id=spec["expected_submission_id"], expected_s3_uri=spec["expected_s3_uri"],
            expected_shard_index=int(spec["expected_shard_index"]),
        )
        record = {"schema_version": 1, "protocol": "seed62-factorial-strict-finalizer-20260727", "stage": "strict_shard_validation",
                  "submission_id": shard.submission_id, "shard_index": shard.shard_index, "tar_sha256": input_value["tar_sha256"],
                  "staging_hashes": input_value["staging_hashes"], "strict_validation": check}
        digest, _ = _record(output_root, record)
        validation_records.append(digest)
        dirs.append(directory); specs.append(spec)
    merged = merger.merge(dirs, ROOT / "datasets/corr2cause/test.csv", ROOT / "analysis/oracle_cpdag_id.json", specs)
    merge_record = {"schema_version": 1, "protocol": "seed62-factorial-strict-finalizer-20260727", "stage": "exact_crosscluster_merge",
                    "submission_ids": [item.submission_id for item in SHARDS], "validation_record_sha256": validation_records,
                    "merge": merged}
    merge_digest, merge_path = _record(output_root, merge_record)
    complete = merged.get("merge_valid") is True and merged.get("outcome_evidence") is True and merged.get("validation_errors") == []
    status = {"schema_version": 1, "protocol": "seed62-factorial-strict-finalizer-20260727",
              "state": "COMPLETE" if complete else "VALIDATION_OR_MERGE_FAILED", "submission_ids": [item.submission_id for item in SHARDS],
              "validation_record_sha256": validation_records, "merge_record_sha256": merge_digest,
              "validation_error_count": len(merged.get("validation_errors", []))}
    status_digest, status_path = _record(output_root, status)
    if complete:
        _write_once(output_root / "merged_report.json", merged)
    return {"state": status["state"], "status_record_sha256": status_digest, "status_record": str(status_path),
            "merge_record_sha256": merge_digest, "merge_record": str(merge_path), "validation_record_sha256": validation_records}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-root", type=Path, default=DEFAULT_EVIDENCE_ROOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--wait-seconds", type=float)
    parser.add_argument("--timeout-seconds", type=float)
    args = parser.parse_args(argv)
    if args.wait_seconds is not None and args.wait_seconds <= 0:
        parser.error("--wait-seconds must be positive")
    if args.timeout_seconds is not None and args.timeout_seconds < 0:
        parser.error("--timeout-seconds must be nonnegative")
    try:
        result = finalize(args.evidence_root, args.output_root, args.wait_seconds, args.timeout_seconds)
    except (FinalizationError, OSError, json.JSONDecodeError, evidence.EvidenceError) as exc:
        print(json.dumps({"state": "INVALID", "error": str(exc)}, sort_keys=True))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0 if result["state"] in {
        "COMPLETE",
        "WAITING_FOR_EXACT_TERMINAL_TAR_AND_S3_RECEIPT_EVIDENCE",
    } else 1


if __name__ == "__main__":
    raise SystemExit(main())
