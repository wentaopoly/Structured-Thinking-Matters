#!/usr/bin/env python3
"""Offline, two-party selector for the frozen gold seed-52 race.

There are deliberately no HTTP, Ray, Kubernetes, credential, submit, stop, or
subprocess APIs here.  This module consumes only the content-addressed
terminal/tar admissions written by ``rebuttal_terminal_evidence_20260727``.
"""
from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path, PurePosixPath
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import rebuttal_terminal_evidence_20260727 as evidence
from scripts.gold_cpdag_seed52_speculative_race_protocol_20260726 import (
    A100,
    DATASET_SHA256,
    H100,
    MODEL_REVISION,
    ORACLE_SHA256,
    RACE_ID,
)
# v4 is deliberately a separate import surface: the legacy v2 functions
# below remain readable for old completed evidence, while new collection must
# use this outcome-blind projection/selector path.
from scripts import gold_seed52_symmetric_race_v4 as v4

SCHEMA = "gold-seed52-shared-selector/v2"
ENVELOPE_SCHEMA = "gold-seed52-candidate-envelope/v2"
POINTER_NAME = "gold_seed52_shared_selector_v2.pointer.json"
LEGACY_WATCHER_SHA256 = "753805cdc34596600d5f0aef9e3b738d80fed937696d1b9a7485397be60ba880"
LEGACY_AUTHORIZE_SHA256 = "fc3a00e8cc64438461ef982b418bcfeee9b55d875003584247dd82e5c89dad37"
REJECTED_LEGACY_HASHES = frozenset((LEGACY_WATCHER_SHA256, LEGACY_AUTHORIZE_SHA256))
FROZEN_LAUNCHES = {
    "a100": (
        "experiments/rebuttal_20260726/gold_decomposition/"
        "gold-cpdag-decomposition-a100-seed52-20260726-v3.launch.json",
        "d8322e4353deb1522733e13ecafe9183071d8f92c787c133d6d908130677b7e1",
    ),
    "h100": (
        "experiments/rebuttal_20260726/gold_cpdag_decomposition/"
        "gold-cpdag-decomposition-h100-seed52-speculative-20260727-v4.launch.json",
        "bbab45314cb3d0cbca4f7416e9ef24b80d32576fc64e9df4532e2e48bc5d0d59",
    ),
}
FROZEN_RUNNERS = {
    "a100": (
        "scripts/ray_gold_cpdag_decomposition_a100_seed52_20260726.py",
        "0bdd79875ddbfaa722799e464fd3fd0b22a9d75308c7395b80a1eaeaf2c82da5",
    ),
    "h100": (
        "scripts/ray_gold_cpdag_decomposition_h100_seed52_speculative_20260726.py",
        "cd012ecd196070d9d112fdf5724d20da6b069ac2c931a6614e29c02a5bd8392f",
    ),
}


def _hash_file(path: Path) -> str:
    return evidence.sha256_hex(path.read_bytes())


def _hash(value: Any, label: str) -> str:
    if not isinstance(value, str) or len(value) != 64:
        raise evidence.EvidenceError(label + " must be SHA256")
    int(value, 16)
    return value


def _exact(value: Any, keys: set[str], label: str) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != keys:
        raise evidence.EvidenceError(label + " schema mismatch")
    return value


def _candidate(role: str) -> dict[str, Any]:
    if role == "a100":
        return A100
    if role == "h100":
        return H100
    raise evidence.EvidenceError("unknown candidate role")


def _selected_terminal_metadata(role: str) -> dict[str, str]:
    """Return only fields that were frozen in the exact submitted Ray job.

    The A100 source predates the speculative race and therefore never carried
    ``race_id`` or ``tensor_parallel_size`` in Ray metadata.  Requiring those
    nonexistent fields would structurally exclude A100.  Each role instead
    has a strict, role-specific whitelist bound to its actual frozen launch.
    """
    if role == "a100":
        return {
            "campaign": A100["campaign"],
            "accelerator": "A100",
            "seed": "52",
            "model_revision": MODEL_REVISION,
            "dataset_sha256": DATASET_SHA256,
            "oracle_sha256": ORACLE_SHA256,
            "sample_policy": "fixed_smoke16_then_tier128_no_outcome_selection",
        }
    if role == "h100":
        return {
            "campaign": H100["campaign"],
            "race_id": RACE_ID,
            "accelerator": "H100",
            "tensor_parallel_size": "1",
            "seed": "52",
            "source_campaign": A100["campaign"],
            "source_submission_id": A100["submission_id"],
            "model_revision": MODEL_REVISION,
            "dataset_sha256": DATASET_SHA256,
            "oracle_sha256": ORACLE_SHA256,
            "s3_run_prefix": H100["campaign"],
        }
    raise evidence.EvidenceError("unknown candidate role")


def _admission_paths(root: Path, submission_id: str) -> tuple[Path, Path]:
    name = evidence.sha256_hex(submission_id.encode()) + ".json"
    return root / "admissions" / name, root / "tar_admissions" / name


def _safe_artifact_manifest(directory: Path) -> tuple[list[dict[str, Any]], str]:
    if not directory.is_dir() or directory.is_symlink():
        raise evidence.EvidenceError("artifact directory is unsafe or absent")
    files: list[dict[str, Any]] = []
    for path in sorted(directory.rglob("*")):
        if path.is_symlink():
            raise evidence.EvidenceError("artifact contains symlink")
        if path.is_dir():
            continue
        if not path.is_file():
            raise evidence.EvidenceError("artifact contains non-file")
        rel = path.relative_to(directory).as_posix()
        pure = PurePosixPath(rel)
        if not rel or any(part in ("", ".", "..") for part in pure.parts):
            raise evidence.EvidenceError("unsafe artifact path")
        data = path.read_bytes()
        files.append({"path": rel, "type": "file", "size": len(data),
                      "sha256": evidence.sha256_hex(data)})
    return files, evidence.canonical_hash(files)


def _validate_launch(value: Mapping[str, Any], role: str) -> dict[str, Any]:
    expected = _candidate(role)
    value = _exact(value, {"schema_version", "role", "campaign", "hardware",
                           "tensor_parallel_size", "submission_id", "model_revision",
                           "source_launch_path", "source_launch_sha256", "runner_path",
                           "runner_sha256", "frozen_launch_sha256"}, "frozen launch")
    if value["schema_version"] != "gold-seed52-launch/v1" or value["role"] != role:
        raise evidence.EvidenceError("wrong frozen launch schema or role")
    for key in ("campaign", "hardware", "tensor_parallel_size", "submission_id"):
        if value[key] != expected[key]:
            raise evidence.EvidenceError("frozen launch identity mismatch: " + key)
    if value["model_revision"] != MODEL_REVISION:
        raise evidence.EvidenceError("frozen launch model mismatch")
    launch_path, launch_sha = FROZEN_LAUNCHES[role]
    runner_path, runner_sha = FROZEN_RUNNERS[role]
    if (value["source_launch_path"] != launch_path
            or value["source_launch_sha256"] != launch_sha
            or value["runner_path"] != runner_path
            or value["runner_sha256"] != runner_sha
            or _hash_file(ROOT / launch_path) != launch_sha
            or _hash_file(ROOT / runner_path) != runner_sha):
        raise evidence.EvidenceError("frozen launch/runner source binding mismatch")
    digest = dict(value); claimed = digest.pop("frozen_launch_sha256")
    if evidence.canonical_hash(digest) != claimed:
        raise evidence.EvidenceError("frozen launch digest mismatch")
    return dict(value)


def _validate_report(value: Mapping[str, Any], role: str, artifact_root: str) -> dict[str, Any]:
    value = _exact(value, {"schema_version", "role", "validator_sha256", "artifact_root_sha256",
                           "validation_errors", "provenance_sha256"}, "common validation report")
    if value["schema_version"] != "gold-common-validation/v1" or value["role"] != role:
        raise evidence.EvidenceError("common validator report mismatch")
    if value["validation_errors"] != []:
        raise evidence.EvidenceError("common validation did not pass")
    for key in ("validator_sha256", "artifact_root_sha256", "provenance_sha256"):
        _hash(value[key], key)
    if value["validator_sha256"] != _hash_file(ROOT / "analysis/validate_gold_cpdag_decomposition_20260726.py"):
        raise evidence.EvidenceError("common validator source changed")
    if value["artifact_root_sha256"] != artifact_root:
        raise evidence.EvidenceError("report/artifact mismatch")
    return dict(value)


def build_candidate_envelope(*, evidence_root: Path, role: str, frozen_mapping: Mapping[str, Any],
                             frozen_launch: Mapping[str, Any], artifact_dir: Path,
                             validation_report: Mapping[str, Any]) -> dict[str, Any]:
    """Re-validate one admitted candidate; validity is strictly internal."""
    contract = _candidate(role)
    mapping = evidence.validate_control_plane_mapping(frozen_mapping)
    mapping_hash = evidence.canonical_hash(mapping)
    launch = _validate_launch(frozen_launch, role)
    terminal_path, tar_path = _admission_paths(evidence_root, contract["submission_id"])
    # Admission filenames are keyed by submission-id hash (not body hash), so
    # retain their bytes for the envelope but do not mislabel them as content
    # addressed blobs.  Their internal bindings are checked below.
    terminal_bytes = terminal_path.read_bytes()
    tar_bytes = tar_path.read_bytes()
    terminal = evidence.strict_json_loads(terminal_bytes, require_object=True)
    tar = evidence.strict_json_loads(tar_bytes, require_object=True)
    if terminal.get("schema_version") != "terminal-admission/v1" or terminal.get("mapping_sha256") != mapping_hash or terminal.get("submission_id") != contract["submission_id"]:
        raise evidence.EvidenceError("terminal admission identity mismatch")
    projected = evidence.validate_projected_terminal(terminal.get("projected_terminal"))
    selected = projected["selected_metadata"]
    required_meta = _selected_terminal_metadata(role)
    if selected != required_meta:
        raise evidence.EvidenceError("terminal metadata mapping mismatch")
    capture_hash = terminal.get("capture_sha256"); _hash(capture_hash, "capture_sha256")
    capture = evidence.strict_json_loads(evidence.verify_content_addressed_file(
        evidence_root / "captures" / (capture_hash + ".json"), capture_hash), require_object=True)
    raw_hash = terminal.get("raw_sha256"); _hash(raw_hash, "raw_sha256")
    raw = evidence.verify_content_addressed_file(evidence_root / "raw" / (raw_hash + ".json"), raw_hash)
    if capture.get("mapping_sha256") != mapping_hash or capture.get("response_sha256") != raw_hash or capture.get("projected_terminal") != projected:
        raise evidence.EvidenceError("terminal capture provenance mismatch")
    if evidence.projected_terminal(evidence.strict_json_loads(raw, require_object=True), contract["submission_id"], required_meta) != projected:
        raise evidence.EvidenceError("raw terminal projection mismatch")
    if tar.get("schema_version") != evidence.TAR_SCHEMA_VERSION or tar.get("mapping_sha256") != mapping_hash or tar.get("submission_id") != contract["submission_id"] or tar.get("terminal_capture_sha256") != capture_hash:
        raise evidence.EvidenceError("tar admission identity mismatch")
    raw_tar_hash = tar.get("tar_sha256"); _hash(raw_tar_hash, "tar_sha256")
    raw_tar = evidence.verify_content_addressed_file(evidence_root / "raw_tar" / (raw_tar_hash + ".tar"), raw_tar_hash)
    manifest, manifest_root = evidence.tar_member_manifest(raw_tar)
    if tar.get("manifest") != manifest or tar.get("manifest_root_sha256") != manifest_root:
        raise evidence.EvidenceError("tar admission manifest mismatch")
    artifact_manifest, artifact_root = _safe_artifact_manifest(artifact_dir)
    if artifact_manifest != manifest or artifact_root != manifest_root:
        raise evidence.EvidenceError("extracted artifact does not exactly match admitted tar")
    report = _validate_report(validation_report, role, artifact_root)
    # A100's generic runner_exit is intentionally never interpreted as an H100
    # declaration.  Both envelopes have the same shape; their role-specific
    # launch and report hashes prove their respective runners.
    envelope = {"schema_version": ENVELOPE_SCHEMA, "role": role,
                "submission_id": contract["submission_id"], "mapping_sha256": mapping_hash,
                "end_time_ms": projected["end_time_ms"], "terminal_admission_sha256": evidence.sha256_hex(terminal_bytes),
                "terminal_capture_sha256": capture_hash, "raw_terminal_sha256": raw_hash,
                "tar_admission_sha256": evidence.sha256_hex(tar_bytes), "raw_tar_sha256": raw_tar_hash,
                "artifact_root_sha256": artifact_root, "launch_sha256": evidence.canonical_hash(launch),
                "report_sha256": evidence.canonical_hash(report), "runner_sha256": launch["runner_sha256"],
                "validator_sha256": report["validator_sha256"], "valid": True}
    envelope["envelope_sha256"] = evidence.canonical_hash(envelope)
    return envelope


def _validate_envelope(value: Mapping[str, Any]) -> dict[str, Any]:
    keys = {"schema_version", "role", "submission_id", "mapping_sha256", "end_time_ms",
            "terminal_admission_sha256", "terminal_capture_sha256", "raw_terminal_sha256",
            "tar_admission_sha256", "raw_tar_sha256", "artifact_root_sha256", "launch_sha256",
            "report_sha256", "runner_sha256", "validator_sha256", "valid", "envelope_sha256"}
    value = _exact(value, keys, "candidate envelope")
    contract = _candidate(value["role"])
    if value["submission_id"] != contract["submission_id"] or value["valid"] is not True:
        raise evidence.EvidenceError("candidate envelope identity/validity mismatch")
    if type(value["end_time_ms"]) is not int or value["end_time_ms"] < evidence.MIN_EPOCH_MS or value["end_time_ms"] > evidence.MAX_EPOCH_MS:
        raise evidence.EvidenceError("candidate end time invalid")
    for key in keys - {"schema_version", "role", "submission_id", "end_time_ms", "valid", "envelope_sha256"}:
        _hash(value[key], key)
    copy = dict(value); claimed = copy.pop("envelope_sha256")
    if value["schema_version"] != ENVELOPE_SCHEMA or evidence.canonical_hash(copy) != claimed:
        raise evidence.EvidenceError("candidate envelope digest mismatch")
    return dict(value)


def select_winner(candidates: Mapping[str, Mapping[str, Any]]) -> dict[str, Any] | None:
    """Return no winner until both independent candidates are valid."""
    if not isinstance(candidates, dict) or set(candidates) != {"a100", "h100"}:
        return None
    try:
        a, h = _validate_envelope(candidates["a100"]), _validate_envelope(candidates["h100"])
    except (evidence.EvidenceError, TypeError, ValueError):
        return None
    if a["mapping_sha256"] != h["mapping_sha256"]:
        return None
    return min((a, h), key=lambda item: (item["end_time_ms"], item["submission_id"]))


def validate_fresh_legacy_audit(value: Mapping[str, Any], *, now_utc: str, max_age_ms: int = 300_000) -> str:
    value = _exact(value, {"schema_version", "audited_utc", "legacy_watcher_source_sha256",
                           "legacy_certificate_source_sha256", "watcher_processes", "scheduler_entries",
                           "legacy_status_paths", "status_paths_sha256"}, "legacy invocation audit")
    if value["schema_version"] != "legacy-h100-neutralization-invocation-audit/v1":
        raise evidence.EvidenceError("legacy audit schema mismatch")
    audited, now = evidence.utc_to_ms(value["audited_utc"]), evidence.utc_to_ms(now_utc)
    if audited > now + 30_000 or now - audited > max_age_ms:
        raise evidence.EvidenceError("legacy audit is stale")
    for key in ("legacy_watcher_source_sha256", "legacy_certificate_source_sha256", "status_paths_sha256"):
        _hash(value[key], key)
    if value["legacy_watcher_source_sha256"] in REJECTED_LEGACY_HASHES or value["legacy_certificate_source_sha256"] in REJECTED_LEGACY_HASHES:
        raise evidence.EvidenceError("old legacy authorizer hash rejected")
    if value["watcher_processes"] != [] or value["scheduler_entries"] != [] or not isinstance(value["legacy_status_paths"], list) or not value["legacy_status_paths"]:
        raise evidence.EvidenceError("legacy watcher/status audit failed")
    return evidence.canonical_hash(value)


def publish_winner(*, evidence_root: Path, candidates: Mapping[str, Mapping[str, Any]],
                   legacy_invocation_audit: Mapping[str, Any], now_utc: str) -> dict[str, Any] | None:
    winner = select_winner(candidates)
    if winner is None:
        return None
    legacy_hash = validate_fresh_legacy_audit(legacy_invocation_audit, now_utc=now_utc)
    mapping_hash = winner["mapping_sha256"]
    policy_hash = _hash_file(Path(__file__))
    core_hash = _hash_file(ROOT / "scripts/rebuttal_terminal_evidence_20260727.py")
    certificate = {"schema_version": SCHEMA, "race_id": RACE_ID, "winner": winner,
                   "candidate_envelopes": {role: candidates[role]["envelope_sha256"] for role in ("a100", "h100")},
                   "legacy_invocation_audit_sha256": legacy_hash, "selector_sha256": policy_hash,
                   "shared_core_sha256": core_hash, "automatic_loser_stop": False}
    cert_bytes = evidence.canonical_json_bytes(certificate)
    cert_hash = evidence.sha256_hex(cert_bytes)
    with evidence.submission_lock(evidence_root, mapping_hash, RACE_ID):
        evidence.create_if_absent(evidence_root / "certificates" / (cert_hash + ".json"), cert_bytes)
        evidence.write_pointer_certificate(evidence_root / "pointers" / POINTER_NAME, cert_hash, certificate)
    return {"winner": winner, "certificate_sha256": cert_hash,
            "pointer": str(evidence_root / "pointers" / POINTER_NAME), "automatic_loser_stop": False}
