#!/usr/bin/env python3
"""Finalize the paired seed-52 race from already admitted local evidence.

This is deliberately an offline finalization step.  It neither contacts Ray or
Kubernetes nor interprets an outcome to choose a candidate.  It waits for the
two exact terminal/tar admissions, validates both complete artifact trees, and
then delegates the sole selection/publishing decision to the shared selector.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path, PurePosixPath
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from analysis import validate_gold_cpdag_decomposition_20260726 as validator
from scripts import collect_gold_cpdag_seed52_race_20260727 as selector
from scripts import rebuttal_terminal_evidence_20260727 as evidence
from scripts import gold_seed52_symmetric_race_v4 as v4

ROLES = ("a100", "h100")
ARTIFACTS = ("frozen_plan.json", "results.json", "summary.json", "tier_decision.json")
FINALIZER_SCHEMA = "gold-seed52-finalizer/v1"
V4_FINALIZER_SCHEMA = "gold-seed52-finalizer/v4"
V4_POINTER_SCHEMA = "gold-seed52-v4-pointer/v1"
V4_POINTER_NAME = "gold_seed52_v4.pointer.json"
LEGACY_WATCHER = ROOT / "scripts/watch_gold_cpdag_h100_race_20260727.py"
LEGACY_CERTIFICATE = ROOT / "scripts/authorize_gold_cpdag_seed52_speculative_loser_stop_20260726.py"
LEGACY_AUTHORIZATION_PATHS = (
    ROOT / "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/uat_h100_seed52_v4",
    ROOT / "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/uat_h100_seed52_v4_winner_validation.json",
)


def finalize_v4_selected(evidence_root: Path, certificate_sha256: str, selected_artifact_dir: Path) -> dict[str, Any]:
    """Run semantic analysis for one certificate-selected racer only.

    This intentionally has no counterpart parameter: semantic invalidity is a
    failed experiment, never an invitation to inspect or substitute the loser.
    """
    certificate = v4.require_unrevoked(evidence_root, certificate_sha256)
    if certificate.get("validator_sha256") != _hash_file(ROOT / "analysis/validate_gold_cpdag_decomposition_20260726.py"):
        raise evidence.EvidenceError("v4 certificate validator source hash mismatch")
    selection = certificate.get("selection")
    if not isinstance(selection, dict) or not isinstance(selection.get("winner"), dict):
        raise evidence.EvidenceError("v4 certificate lacks selected racer")
    winner = selection["winner"]
    if winner.get("role") not in ROLES or winner.get("submission_id") != selector._candidate(winner["role"])["submission_id"]:
        raise evidence.EvidenceError("v4 selected racer identity mismatch")
    manifest, root_hash = selector._safe_artifact_manifest(selected_artifact_dir)
    # The selected artifact must be the structurally certified one; there is
    # no path through this function to a different candidate.
    structural_hash = winner.get("structural_sha256")
    candidate = certificate.get("candidates", {}).get(winner["role"]) if isinstance(certificate.get("candidates"), dict) else None
    if (not isinstance(structural_hash, str) or not isinstance(candidate, dict)
            or candidate.get("candidate_sha256") != winner.get("candidate_sha256")
            or candidate.get("artifact_root_sha256") != root_hash):
        raise evidence.EvidenceError("v4 selected racer lacks structural binding")
    rows, oracle, audit = _validator_inputs()
    report = validator.validate_run(_find_exact_run_dir(selected_artifact_dir), rows, oracle, audit)
    if report.get("validation_errors") != [] or report.get("outcome_evidence") is not True:
        raise evidence.EvidenceError("selected racer semantic validation failed; no loser fallback")
    validator_sha256 = _hash_file(ROOT / "analysis/validate_gold_cpdag_decomposition_20260726.py")
    value = {"schema_version": V4_FINALIZER_SCHEMA, "certificate_sha256": certificate_sha256,
             "selected_role": winner["role"], "selected_submission_id": winner["submission_id"],
             "artifact_root_sha256": root_hash, "artifact_manifest_sha256": evidence.canonical_hash(manifest),
             "validator_sha256": validator_sha256, "semantic_report": report}
    _, digest = _write_record(evidence_root, "v4_semantic_finalization", value)
    pointer = {
        "schema_version": V4_POINTER_SCHEMA,
        "target_sha256": digest,
        "certificate_sha256": certificate_sha256,
        "selected_role": winner["role"],
        "selected_submission_id": winner["submission_id"],
        "artifact_root_sha256": root_hash,
        "validator_sha256": validator_sha256,
    }
    pointer_path = evidence_root / "pointers" / V4_POINTER_NAME
    pointer_body = evidence.canonical_json_bytes(pointer)
    if pointer_path.exists() and pointer_path.read_bytes() != pointer_body:
        raise evidence.ConflictError("Gold seed52 v4 pointer already targets different evidence")
    evidence.create_if_absent(pointer_path, pointer_body)
    if pointer_path.read_bytes() != pointer_body:
        raise evidence.EvidenceError("Gold seed52 v4 pointer publication readback mismatch")
    return {
        "finalization_sha256": digest,
        "pointer": str(pointer_path),
        "pointer_sha256": _hash_file(pointer_path),
        "selected_role": winner["role"],
        "semantic_report": report,
    }


def _hash_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _admission_path(evidence_root: Path, directory: str, submission_id: str) -> Path:
    return evidence_root / directory / (evidence.sha256_hex(submission_id.encode()) + ".json")


def _load_admissions(evidence_root: Path, role: str) -> tuple[dict[str, Any], dict[str, Any]]:
    contract = selector._candidate(role)
    terminal = evidence.strict_json_load_path(
        _admission_path(evidence_root, "admissions", contract["submission_id"]), require_object=True)
    tar = evidence.strict_json_load_path(
        _admission_path(evidence_root, "tar_admissions", contract["submission_id"]), require_object=True)
    if terminal.get("submission_id") != contract["submission_id"] or tar.get("submission_id") != contract["submission_id"]:
        raise evidence.EvidenceError("admission identity mismatch")
    if terminal.get("mapping_sha256") != tar.get("mapping_sha256"):
        raise evidence.EvidenceError("terminal/tar mappings differ")
    return terminal, tar


def wait_for_admissions(evidence_root: Path, *, wait_seconds: float, timeout_seconds: float | None) -> dict[str, tuple[dict[str, Any], dict[str, Any]]]:
    """Wait only for both required local admissions; never inspect job state."""
    started = time.monotonic()
    while True:
        available: dict[str, tuple[dict[str, Any], dict[str, Any]]] = {}
        for role in ROLES:
            contract = selector._candidate(role)
            terminal = _admission_path(evidence_root, "admissions", contract["submission_id"])
            tar = _admission_path(evidence_root, "tar_admissions", contract["submission_id"])
            if terminal.is_file() and tar.is_file():
                available[role] = _load_admissions(evidence_root, role)
        if set(available) == set(ROLES):
            mappings = {pair[0].get("mapping_sha256") for pair in available.values()}
            if len(mappings) != 1:
                raise evidence.EvidenceError("paired candidates have different frozen mappings")
            return available
        if timeout_seconds is not None and time.monotonic() - started >= timeout_seconds:
            raise evidence.EvidenceError("timed out waiting for paired terminal and tar admissions")
        print(json.dumps({"schema_version": FINALIZER_SCHEMA, "state": "waiting_for_paired_admissions", "ready_roles": sorted(available)}, sort_keys=True), flush=True)
        time.sleep(wait_seconds)


def _safe_member_name(member: tarfile.TarInfo) -> PurePosixPath:
    path = PurePosixPath(member.name)
    if not member.name or path.is_absolute() or any(part in ("", ".", "..") for part in path.parts):
        raise evidence.EvidenceError("unsafe tar member path")
    return path


def _extract_tar_safely(raw_tar: bytes, destination: Path) -> None:
    """Extract only a prevalidated plain-file tar into a new directory."""
    try:
        with tarfile.open(fileobj=io.BytesIO(raw_tar), mode="r:*") as archive:
            members = archive.getmembers()
            names: set[str] = set()
            for member in members:
                _safe_member_name(member)
                if member.name in names:
                    raise evidence.EvidenceError("duplicate tar member path")
                names.add(member.name)
                if not member.isdir() and (not member.isfile() or member.issym() or member.islnk()):
                    raise evidence.EvidenceError("tar contains nonregular/link member")
            destination.mkdir(parents=True)
            for member in members:
                relative = _safe_member_name(member)
                target = destination.joinpath(*relative.parts)
                if member.isdir():
                    target.mkdir(parents=True, exist_ok=False)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                stream = archive.extractfile(member)
                if stream is None:
                    raise evidence.EvidenceError("cannot read tar member")
                with stream, target.open("xb") as output:
                    shutil.copyfileobj(stream, output)
    except (tarfile.TarError, EOFError) as exc:
        raise evidence.EvidenceError("invalid admitted tar") from exc


def extract_admitted_tar(evidence_root: Path, tar_admission: Mapping[str, Any]) -> Path:
    """Materialize an admitted CAS tar once and confirm its exact manifest."""
    tar_hash = tar_admission.get("tar_sha256")
    if not isinstance(tar_hash, str):
        raise evidence.EvidenceError("tar admission lacks tar hash")
    raw_tar = evidence.verify_content_addressed_file(evidence_root / "raw_tar" / (tar_hash + ".tar"), tar_hash)
    admitted_manifest = tar_admission.get("manifest")
    admitted_root = tar_admission.get("manifest_root_sha256")
    manifest, manifest_root = evidence.tar_member_manifest(raw_tar)
    if manifest != admitted_manifest or manifest_root != admitted_root:
        raise evidence.EvidenceError("admitted tar manifest mismatch")
    destination = evidence_root / "finalizer" / "artifacts" / tar_hash
    if destination.exists():
        actual, root = selector._safe_artifact_manifest(destination)
        if actual != manifest or root != manifest_root:
            raise evidence.EvidenceError("existing extracted tree differs from admitted tar")
        return destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".extract-", dir=destination.parent)) / "tree"
    try:
        _extract_tar_safely(raw_tar, staging)
        actual, root = selector._safe_artifact_manifest(staging)
        if actual != manifest or root != manifest_root:
            raise evidence.EvidenceError("safe extraction differs from admitted tar")
        try:
            os.rename(staging, destination)
        except FileExistsError:
            actual, root = selector._safe_artifact_manifest(destination)
            if actual != manifest or root != manifest_root:
                raise evidence.EvidenceError("concurrent extracted tree differs from admitted tar")
    finally:
        shutil.rmtree(staging.parent, ignore_errors=True)
    return destination


def _find_exact_run_dir(artifact_dir: Path) -> Path:
    runs = [path for path in (artifact_dir, *artifact_dir.rglob("*"))
            if path.is_dir() and not path.is_symlink() and all((path / name).is_file() for name in ARTIFACTS)]
    if len(runs) != 1:
        raise evidence.EvidenceError("expected exactly one complete run directory in admitted tar")
    return runs[0]


def _validator_inputs() -> tuple[list[dict[str, str]], list[Any], dict[str, Any]]:
    if validator.sha256(validator.DATASET) != validator.DATASET_SHA256 or validator.sha256(validator.ORACLE) != validator.ORACLE_SHA256:
        raise evidence.EvidenceError("canonical validator input hash mismatch")
    return (list(csv.DictReader(validator.DATASET.open())), json.loads(validator.ORACLE.read_text()), json.loads(validator.LABEL_AUDIT.read_text()))


def _write_record(evidence_root: Path, category: str, value: Mapping[str, Any]) -> tuple[Path, str]:
    body = evidence.canonical_json_bytes(value)
    digest = evidence.sha256_hex(body)
    path = evidence_root / "finalizer" / category / (digest + ".json")
    evidence.create_if_absent(path, body)
    return path, digest


def _write_root_record(evidence_root: Path, category: str, value: Mapping[str, Any]) -> tuple[Path, str]:
    """Write a canonical record where the shared selector/compiler expects it."""
    body = evidence.canonical_json_bytes(value)
    digest = evidence.sha256_hex(body)
    path = evidence_root / category / (digest + ".json")
    evidence.create_if_absent(path, body)
    if path.read_bytes() != body:
        raise evidence.EvidenceError("shared root record publication readback mismatch")
    return path, digest


def _write_candidate_envelope(evidence_root: Path, envelope: Mapping[str, Any]) -> Path:
    """Index a selector envelope by its declared hash over the pre-hash body."""
    envelope_hash = envelope.get("envelope_sha256")
    if not isinstance(envelope_hash, str) or len(envelope_hash) != 64:
        raise evidence.EvidenceError("candidate envelope lacks its selector self-hash")
    pre_hash = dict(envelope)
    pre_hash.pop("envelope_sha256")
    if evidence.canonical_hash(pre_hash) != envelope_hash:
        raise evidence.EvidenceError("candidate envelope selector self-hash mismatch")
    envelope_path = evidence_root / "candidate_envelopes" / (envelope_hash + ".json")
    envelope_body = evidence.canonical_json_bytes(envelope)
    evidence.create_if_absent(envelope_path, envelope_body)
    if envelope_path.read_bytes() != envelope_body:
        raise evidence.EvidenceError("candidate envelope publication readback mismatch")
    return envelope_path


def _frozen_launch(role: str) -> dict[str, Any]:
    contract = selector._candidate(role)
    source_launch_path, source_launch_sha256 = selector.FROZEN_LAUNCHES[role]
    runner_path, runner_sha256 = selector.FROZEN_RUNNERS[role]
    launch = {"schema_version": "gold-seed52-launch/v1", "role": role,
              "campaign": contract["campaign"], "hardware": contract["hardware"],
              "tensor_parallel_size": contract["tensor_parallel_size"], "submission_id": contract["submission_id"],
              "model_revision": selector.MODEL_REVISION, "source_launch_path": source_launch_path,
              "source_launch_sha256": source_launch_sha256, "runner_path": runner_path,
              "runner_sha256": runner_sha256}
    launch["frozen_launch_sha256"] = evidence.canonical_hash(launch)
    return launch


def validate_candidate(evidence_root: Path, role: str, terminal: Mapping[str, Any], tar: Mapping[str, Any], rows: list[dict[str, str]], oracle: list[Any], audit: dict[str, Any]) -> dict[str, Any]:
    artifact_dir = extract_admitted_tar(evidence_root, tar)
    report_detail = validator.validate_run(_find_exact_run_dir(artifact_dir), rows, oracle, audit)
    if report_detail.get("validation_errors") != [] or report_detail.get("outcome_evidence") is not True:
        raise evidence.EvidenceError("candidate common validation did not produce outcome evidence")
    artifact_manifest, artifact_root = selector._safe_artifact_manifest(artifact_dir)
    if artifact_manifest != tar.get("manifest") or artifact_root != tar.get("manifest_root_sha256"):
        raise evidence.EvidenceError("candidate artifact tree no longer matches tar admission")
    provenance = {"schema_version": "gold-common-validation-provenance/v1", "role": role,
                  "terminal_admission_sha256": _hash_file(_admission_path(evidence_root, "admissions", selector._candidate(role)["submission_id"])),
                  "tar_admission_sha256": _hash_file(_admission_path(evidence_root, "tar_admissions", selector._candidate(role)["submission_id"])),
                  "artifact_root_sha256": artifact_root, "validator_detail": report_detail}
    _, provenance_hash = _write_root_record(evidence_root, "validation_provenance", provenance)
    common_report = {"schema_version": "gold-common-validation/v1", "role": role,
                     "validator_sha256": _hash_file(ROOT / "analysis/validate_gold_cpdag_decomposition_20260726.py"),
                     "artifact_root_sha256": artifact_root, "validation_errors": [], "provenance_sha256": provenance_hash}
    report_path, _ = _write_root_record(evidence_root, "validation_reports", common_report)
    launch = _frozen_launch(role)
    launch_path, _ = _write_record(evidence_root, "frozen_launches", launch)
    mapping_hash = terminal.get("mapping_sha256")
    if not isinstance(mapping_hash, str):
        raise evidence.EvidenceError("terminal admission lacks mapping hash")
    frozen_mapping = evidence.strict_json_load_path(evidence_root / "mappings" / (mapping_hash + ".json"), require_object=True)
    envelope = selector.build_candidate_envelope(evidence_root=evidence_root, role=role, frozen_mapping=frozen_mapping,
                                                 frozen_launch=launch, artifact_dir=artifact_dir, validation_report=common_report)
    # ``envelope_sha256`` is the selector's self-hash over the envelope with
    # that field omitted.  The shared-selector certificate refers to this
    # digest, so candidate envelopes must be indexed by the declared
    # self-hash rather than by the hash of the final object including the
    # self-hash field.
    envelope_path = _write_candidate_envelope(evidence_root, envelope)
    return {"envelope": envelope, "artifact_dir": str(artifact_dir), "validation_report": str(report_path),
            "frozen_launch": str(launch_path), "candidate_envelope": str(envelope_path)}


def _legacy_lines() -> list[str]:
    try:
        completed = subprocess.run(["ps", "-axo", "pid=,command="], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    except (OSError, subprocess.CalledProcessError) as exc:
        raise evidence.EvidenceError("cannot perform fresh legacy process audit") from exc
    return completed.stdout.splitlines()


def fresh_legacy_audit(*, now_utc: str | None = None) -> dict[str, Any]:
    """Audit only local legacy invocation surfaces immediately before publish."""
    watcher_marker = "watch_gold_cpdag_h100_race_20260727"
    certificate_marker = "authorize_gold_cpdag_seed52_speculative_loser_stop_20260726"
    process_matches = [line.strip() for line in _legacy_lines() if watcher_marker in line or certificate_marker in line]
    try:
        scheduled = subprocess.run(["crontab", "-l"], check=False, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True).stdout.splitlines()
    except OSError:
        scheduled = []
    scheduler_matches = [line.strip() for line in scheduled if watcher_marker in line or certificate_marker in line]
    def display_path(path: Path) -> str:
        try:
            return str(path.relative_to(ROOT))
        except ValueError:
            return str(path)
    present_authorization_paths = [display_path(path) for path in LEGACY_AUTHORIZATION_PATHS if path.exists()]
    if process_matches or scheduler_matches or present_authorization_paths:
        raise evidence.EvidenceError("legacy watcher authorization surface remains present")
    status_paths = [display_path(path) for path in LEGACY_AUTHORIZATION_PATHS]
    return {"schema_version": "legacy-h100-neutralization-invocation-audit/v1",
            "audited_utc": now_utc or evidence.canonical_utc(), "legacy_watcher_source_sha256": _hash_file(LEGACY_WATCHER),
            "legacy_certificate_source_sha256": _hash_file(LEGACY_CERTIFICATE), "watcher_processes": [], "scheduler_entries": [],
            "legacy_status_paths": status_paths, "status_paths_sha256": evidence.canonical_hash(status_paths)}


def finalize(evidence_root: Path, *, wait_seconds: float = 30, timeout_seconds: float | None = None, now_utc: str | None = None) -> dict[str, Any]:
    if wait_seconds <= 0 or (timeout_seconds is not None and timeout_seconds <= 0):
        raise evidence.EvidenceError("wait and timeout values must be positive")
    admissions = wait_for_admissions(evidence_root, wait_seconds=wait_seconds, timeout_seconds=timeout_seconds)
    rows, oracle, audit = _validator_inputs()
    validated = {role: validate_candidate(evidence_root, role, *admissions[role], rows, oracle, audit) for role in ROLES}
    # This audit is intentionally after both candidates are valid and immediately before publication.
    legacy = fresh_legacy_audit(now_utc=now_utc)
    publish_now = now_utc or evidence.canonical_utc()
    published = selector.publish_winner(evidence_root=evidence_root, candidates={role: validated[role]["envelope"] for role in ROLES}, legacy_invocation_audit=legacy, now_utc=publish_now)
    if published is None:
        raise evidence.EvidenceError("paired valid envelopes did not yield a winner")
    _, audit_hash = _write_record(evidence_root, "legacy_audits", legacy)
    return {"schema_version": FINALIZER_SCHEMA, "candidates": validated, "legacy_audit_sha256": audit_hash, "publication": published}


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--evidence-root", type=Path, required=True)
    result.add_argument("--wait-seconds", type=float, default=30.0)
    result.add_argument("--timeout-seconds", type=float)
    result.add_argument("--v4-certificate-sha256")
    result.add_argument("--v4-selected-artifact", type=Path)
    return result


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if bool(args.v4_certificate_sha256) != bool(args.v4_selected_artifact):
        raise evidence.EvidenceError("v4 certificate and selected artifact must be supplied together")
    if args.v4_certificate_sha256:
        result = finalize_v4_selected(args.evidence_root, args.v4_certificate_sha256, args.v4_selected_artifact)
    else:
        result = finalize(args.evidence_root, wait_seconds=args.wait_seconds, timeout_seconds=args.timeout_seconds)
    print(json.dumps(result, sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
