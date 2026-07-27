#!/usr/bin/env python3
"""Prove a staged tar equals one terminal job's remote tree, then admit it.

This is a read-only Kubernetes operation.  It streams the exact completed
directory a second time, compares only safe file paths/sizes/SHA256 values,
and binds the staged tar to the already admitted Ray terminal capture.  File
contents and experiment outcome metrics are never printed or interpreted.
"""
from __future__ import annotations

import argparse
import io
import json
import re
import subprocess
import sys
import tarfile
import time
from pathlib import Path, PurePosixPath
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import capture_rebuttal_ray_terminal_20260727 as capture
from scripts import rebuttal_terminal_evidence_20260727 as evidence

SUBMISSION_RE = re.compile(r"^[A-Za-z0-9_-]+$")
POD_RE = re.compile(r"^[a-z0-9]([-a-z0-9.]*[a-z0-9])?$")


def _run(arguments: list[str]) -> bytes:
    result = subprocess.run(arguments, check=True, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    return result.stdout


def _pod_uid(kubeconfig: Path, namespace: str, pod: str) -> str:
    raw = _run([
        "kubectl", "--kubeconfig", str(kubeconfig), "-n", namespace,
        "get", "pod", pod, "-o", "json",
    ])
    value = evidence.strict_json_loads(raw, require_object=True)
    uid = value.get("metadata", {}).get("uid")
    if not isinstance(uid, str) or not uid:
        raise evidence.EvidenceError("worker pod UID is absent")
    return uid


def _remote_manifest(raw_tar: bytes, archive_root: str) -> tuple[list[dict[str, Any]], str]:
    """Safely normalize ``tar -C <remote> .`` to ``<archive_root>/...``."""
    try:
        with tarfile.open(fileobj=io.BytesIO(raw_tar), mode="r:*") as archive:
            manifest: list[dict[str, Any]] = []
            names: set[str] = set()
            for member in archive.getmembers():
                raw_name = member.name
                while raw_name.startswith("./"):
                    raw_name = raw_name[2:]
                if not raw_name:
                    if member.isdir():
                        continue
                    raise evidence.EvidenceError("unsafe empty remote tar member")
                path = PurePosixPath(raw_name)
                if path.is_absolute() or any(part in ("", ".", "..") for part in path.parts):
                    raise evidence.EvidenceError("unsafe remote tar member")
                normalized = PurePosixPath(archive_root, *path.parts).as_posix()
                if normalized in names:
                    raise evidence.EvidenceError("duplicate remote tar member")
                names.add(normalized)
                if member.isdir():
                    continue
                if not member.isfile() or member.issym() or member.islnk():
                    raise evidence.EvidenceError("remote tar contains nonregular/link member")
                stream = archive.extractfile(member)
                if stream is None:
                    raise evidence.EvidenceError("remote tar member cannot be read")
                body = stream.read()
                if len(body) != member.size:
                    raise evidence.EvidenceError("remote tar member is truncated")
                manifest.append({
                    "path": normalized,
                    "type": "file",
                    "size": member.size,
                    "sha256": evidence.sha256_hex(body),
                })
    except (tarfile.TarError, EOFError) as exc:
        raise evidence.EvidenceError("remote tar stream is invalid") from exc
    manifest.sort(key=lambda item: item["path"])
    return manifest, evidence.canonical_hash(manifest)


def _normalized_remote_tar(raw_tar: bytes, archive_root: str) -> bytes:
    """Create the sole admitted tar with deterministic file-only headers."""
    output = io.BytesIO()
    try:
        with tarfile.open(fileobj=io.BytesIO(raw_tar), mode="r:*") as source, \
                tarfile.open(fileobj=output, mode="w") as target:
            seen: set[str] = set()
            for member in source.getmembers():
                raw_name = member.name
                while raw_name.startswith("./"):
                    raw_name = raw_name[2:]
                if not raw_name:
                    if member.isdir():
                        continue
                    raise evidence.EvidenceError("unsafe empty remote tar member")
                path = PurePosixPath(raw_name)
                if path.is_absolute() or any(part in ("", ".", "..") for part in path.parts):
                    raise evidence.EvidenceError("unsafe remote tar member")
                normalized = PurePosixPath(archive_root, *path.parts).as_posix()
                if normalized in seen:
                    raise evidence.EvidenceError("duplicate remote tar member")
                seen.add(normalized)
                if member.isdir():
                    continue
                if not member.isfile() or member.issym() or member.islnk():
                    raise evidence.EvidenceError("remote tar contains nonregular/link member")
                stream = source.extractfile(member)
                if stream is None:
                    raise evidence.EvidenceError("remote tar member cannot be read")
                body = stream.read()
                if len(body) != member.size:
                    raise evidence.EvidenceError("remote tar member is truncated")
                header = tarfile.TarInfo(normalized)
                header.size = len(body)
                header.mode = 0o644
                header.mtime = 0
                header.uid = header.gid = 0
                header.uname = header.gname = ""
                target.addfile(header, io.BytesIO(body))
    except (tarfile.TarError, EOFError) as exc:
        raise evidence.EvidenceError("remote tar stream is invalid") from exc
    return output.getvalue()


def admit(args: argparse.Namespace) -> dict[str, Any]:
    if not SUBMISSION_RE.fullmatch(args.submission_id):
        raise evidence.EvidenceError("unsafe submission id")
    if not POD_RE.fullmatch(args.pod):
        raise evidence.EvidenceError("unsafe pod name")
    if not args.remote_directory.startswith("/") or ".." in PurePosixPath(args.remote_directory).parts:
        raise evidence.EvidenceError("remote directory must be an absolute literal path")
    if "/" in args.archive_root or args.archive_root in ("", ".", ".."):
        raise evidence.EvidenceError("archive root must be one safe path component")
    mapping = evidence.strict_json_load_path(args.mapping, require_object=True)
    mapping = evidence.validate_control_plane_mapping(mapping)
    mapping_hash = evidence.canonical_hash(mapping)
    if args.mapping.stem != mapping_hash:
        raise evidence.EvidenceError("mapping filename/hash mismatch")
    admission_name = evidence.sha256_hex(args.submission_id.encode()) + ".json"
    terminal_path = args.evidence_root / "admissions" / admission_name
    started_wait = time.monotonic()
    while not terminal_path.is_file():
        if args.wait_seconds is None:
            raise evidence.EvidenceError("terminal admission is absent")
        if args.timeout_seconds is not None and time.monotonic() - started_wait > args.timeout_seconds:
            raise evidence.EvidenceError("timed out waiting for terminal admission")
        print(json.dumps({
            "submission_id": args.submission_id,
            "state": "waiting_for_terminal_admission",
        }, sort_keys=True), flush=True)
        time.sleep(args.wait_seconds)

    def observe() -> dict[str, Any]:
        return capture.observe_mapping(
            logical_cluster=mapping["logical_cluster"], kubeconfig=args.kubeconfig,
            namespace=mapping["k8s_namespace"],
            head_kind=mapping["head_target"]["kind"],
            head_name=mapping["head_target"]["name"],
            local_port=mapping["local_dashboard_port"],
            port_forward_pid=mapping["port_forward_pid"],
            observed_utc=mapping["observed_utc"],
        )

    pre_mapping = observe()
    pre_uid = _pod_uid(args.kubeconfig, mapping["k8s_namespace"], args.pod)
    command = [
        "kubectl", "--kubeconfig", str(args.kubeconfig), "-n",
        mapping["k8s_namespace"], "exec", args.pod, "--",
        "tar", "-cf", "-", "-C", args.remote_directory, ".",
    ]
    remote_tar = _run(command)
    post_uid = _pod_uid(args.kubeconfig, mapping["k8s_namespace"], args.pod)
    post_mapping = observe()
    if pre_mapping != mapping or post_mapping != mapping or pre_uid != post_uid:
        raise evidence.EvidenceError("control-plane or worker identity changed during tar proof")

    raw_tar = args.tar.read_bytes() if args.tar is not None else _normalized_remote_tar(
        remote_tar, args.archive_root
    )
    staged_manifest, staged_root = evidence.tar_member_manifest(raw_tar)
    remote_manifest, remote_root = _remote_manifest(remote_tar, args.archive_root)
    if staged_manifest != remote_manifest or staged_root != remote_root:
        raise evidence.EvidenceError("staged tar does not exactly match remote completed tree")

    terminal = evidence.strict_json_load_path(
        terminal_path, require_object=True
    )
    capture_hash = terminal.get("capture_sha256")
    if not isinstance(capture_hash, str):
        raise evidence.EvidenceError("terminal admission lacks capture hash")
    proof = {
        "schema_version": "kubectl-tar-source-proof/v1",
        "submission_id": args.submission_id,
        "mapping_sha256": mapping_hash,
        "terminal_capture_sha256": capture_hash,
        "pod": args.pod,
        "pod_uid": pre_uid,
        "remote_directory": args.remote_directory,
        "archive_root": args.archive_root,
        "command_sha256": evidence.canonical_hash(command),
        "staged_tar_sha256": evidence.sha256_hex(raw_tar),
        "remote_stream_sha256": evidence.sha256_hex(remote_tar),
        "manifest_root_sha256": staged_root,
        "pre_mapping_sha256": evidence.canonical_hash(pre_mapping),
        "post_mapping_sha256": evidence.canonical_hash(post_mapping),
    }
    proof_bytes = evidence.canonical_json_bytes(proof)
    proof_hash = evidence.sha256_hex(proof_bytes)
    evidence.create_if_absent(
        args.evidence_root / "source_proofs" / (proof_hash + ".json"), proof_bytes
    )
    source = {
        "kind": "kubectl",
        "pod_uid": pre_uid,
        "immutable_path": args.remote_directory,
        "command_identity": "sha256:" + proof_hash,
    }

    def validator(submission_id: str, terminal_hash: str,
                  received_source: dict[str, Any],
                  received_manifest: list[dict[str, Any]]) -> bool:
        return (
            submission_id == args.submission_id
            and terminal_hash == capture_hash
            and received_source == source
            and received_manifest == staged_manifest
        )

    result = evidence.admit_tar(
        args.evidence_root, mapping_hash, args.submission_id, capture_hash,
        source, raw_tar, validator,
    )
    return {
        "submission_id": args.submission_id,
        "source_proof_sha256": proof_hash,
        "tar_admission_sha256": evidence.canonical_hash(result),
        "raw_tar_sha256": result["tar_sha256"],
        "manifest_root_sha256": result["manifest_root_sha256"],
        "manifest_file_count": len(result["manifest"]),
    }


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--evidence-root", type=Path, required=True)
    result.add_argument("--mapping", type=Path, required=True)
    result.add_argument("--kubeconfig", type=Path, required=True)
    result.add_argument("--submission-id", required=True)
    result.add_argument("--pod", required=True)
    result.add_argument("--remote-directory", required=True)
    result.add_argument("--archive-root", default="candidate")
    result.add_argument(
        "--tar", type=Path,
        help="Existing staged tar to prove; if omitted, admit one deterministic tar made from the remote stream.",
    )
    result.add_argument("--wait-seconds", type=float)
    result.add_argument("--timeout-seconds", type=float)
    return result


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.wait_seconds is not None and args.wait_seconds < 10:
        raise evidence.EvidenceError("wait interval must be at least 10 seconds")
    if args.timeout_seconds is not None and args.timeout_seconds <= 0:
        raise evidence.EvidenceError("timeout must be positive")
    output = admit(args)
    print(json.dumps(output, sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
