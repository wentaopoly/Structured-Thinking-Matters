#!/usr/bin/env python3
"""Capture one exact Seed62 final receipt through an independent S3 GET.

The program waits for the exact immutable Ray terminal and tar admissions
before it performs any object-store read.  It executes one fixed-key GET from
the already bound worker, never lists a bucket, and compares the downloaded
bytes with the final receipt in the admitted artifact tar.  Credentials stay
inside the worker's mode-0600 environment file and are never returned.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path, PurePosixPath
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import capture_rebuttal_ray_terminal_20260727 as ray_capture
from scripts import rebuttal_terminal_evidence_20260727 as evidence

SUBMISSION_RE = re.compile(r"^[A-Za-z0-9_-]+$")
POD_RE = re.compile(r"^[a-z0-9]([-a-z0-9.]*[a-z0-9])?$")
REMOTE_SCRIPT = r"""
import base64
import hashlib
import json
import os
import stat
import sys
from dataclasses import replace
from pathlib import Path
from urllib.parse import urlparse

source_root, raw_uri = sys.argv[1:]
sys.path.insert(0, source_root)
env_path = Path("/tmp/.structured-thinking-s3.env")
info = env_path.lstat()
if not stat.S_ISREG(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o600:
    raise SystemExit("S3 environment file is not regular mode-0600")
allowed = {
    "PROJ_S3_ACCESS_KEY_ID",
    "PROJ_S3_SECRET_ACCESS_KEY",
    "PROJ_S3_ENDPOINT_URL",
    "PROJ_S3_SAVE_PATH",
    "PROJ_S3_REGION",
    "PROJ_S3_VERIFY_SSL",
}
for raw_line in env_path.read_text().splitlines():
    line = raw_line.strip()
    if not line or line.startswith("#"):
        continue
    if line.startswith("export "):
        line = line[7:].strip()
    key, separator, value = line.partition("=")
    if not separator or key.strip() not in allowed:
        raise SystemExit("S3 environment file contains an unapproved setting")
    os.environ.setdefault(key.strip(), value.strip().strip("'\""))
from src.s3_artifacts import get_bytes, load_s3_config_from_env, s3_key

parsed = urlparse(raw_uri)
if parsed.scheme != "s3" or not parsed.netloc or not parsed.path.strip("/"):
    raise SystemExit("invalid exact S3 campaign URI")
config = load_s3_config_from_env(required=True)
config = replace(config, bucket=parsed.netloc, prefix=parsed.path.strip("/"))
body = get_bytes(config, s3_key(config, "s3_receipts/final.json"))
print(json.dumps({
    "length": len(body),
    "receipt_b64": base64.b64encode(body).decode("ascii"),
    "sha256": hashlib.sha256(body).hexdigest(),
}, sort_keys=True, separators=(",", ":")))
"""


class ReceiptCaptureError(ValueError):
    """The exact remote receipt cannot be independently bound."""


def _run(arguments: list[str]) -> bytes:
    result = subprocess.run(
        arguments, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )
    return result.stdout


def _admission_path(evidence_root: Path, directory: str, submission_id: str) -> Path:
    name = evidence.sha256_hex(submission_id.encode("utf-8")) + ".json"
    return evidence_root / directory / name


def wait_for_admissions(
    evidence_root: Path,
    submission_id: str,
    *,
    wait_seconds: float | None,
    timeout_seconds: float | None,
) -> None:
    started = time.monotonic()
    required = (
        _admission_path(evidence_root, "admissions", submission_id),
        _admission_path(evidence_root, "tar_admissions", submission_id),
    )
    while not all(path.is_file() and not path.is_symlink() for path in required):
        if wait_seconds is None:
            raise ReceiptCaptureError("exact terminal/tar admissions are absent")
        if timeout_seconds is not None and time.monotonic() - started >= timeout_seconds:
            raise ReceiptCaptureError("timed out waiting for exact terminal/tar admissions")
        print(
            json.dumps(
                {"state": "waiting_for_terminal_and_tar_admissions", "submission_id": submission_id},
                sort_keys=True,
            ),
            flush=True,
        )
        time.sleep(wait_seconds)


def _load_admitted_receipt(
    evidence_root: Path, submission_id: str, expected_s3_uri: str
) -> tuple[bytes, dict[str, Any], dict[str, Any]]:
    terminal = evidence.strict_json_load_path(
        _admission_path(evidence_root, "admissions", submission_id),
        require_object=True,
    )
    tar_admission = evidence.strict_json_load_path(
        _admission_path(evidence_root, "tar_admissions", submission_id),
        require_object=True,
    )
    if (
        terminal.get("submission_id") != submission_id
        or tar_admission.get("submission_id") != submission_id
        or terminal.get("mapping_sha256") != tar_admission.get("mapping_sha256")
        or terminal.get("capture_sha256") != tar_admission.get("terminal_capture_sha256")
    ):
        raise ReceiptCaptureError("terminal/tar admission identity mismatch")
    tar_hash = tar_admission.get("tar_sha256")
    if not isinstance(tar_hash, str):
        raise ReceiptCaptureError("tar admission lacks tar SHA256")
    raw_tar = evidence.verify_content_addressed_file(
        evidence_root / "raw_tar" / (tar_hash + ".tar"), tar_hash
    )
    matches: list[bytes] = []
    try:
        with tarfile.open(fileobj=io.BytesIO(raw_tar), mode="r:*") as archive:
            for member in archive.getmembers():
                path = PurePosixPath(member.name)
                if (
                    path.is_absolute()
                    or any(part in ("", ".", "..") for part in path.parts)
                    or member.issym()
                    or member.islnk()
                ):
                    raise ReceiptCaptureError("unsafe admitted tar member")
                if path.parts[-2:] != ("s3_receipts", "final.json"):
                    continue
                if not member.isfile():
                    raise ReceiptCaptureError("final receipt is not a regular file")
                stream = archive.extractfile(member)
                if stream is None:
                    raise ReceiptCaptureError("admitted final receipt is unreadable")
                matches.append(stream.read())
    except (tarfile.TarError, EOFError) as exc:
        raise ReceiptCaptureError("admitted tar is unreadable") from exc
    if len(matches) != 1:
        raise ReceiptCaptureError("expected exactly one admitted final receipt")
    receipt = evidence.strict_json_loads(matches[0], require_object=True)
    if (
        receipt.get("status") != "SUCCESS"
        or receipt.get("stage") != "final"
        or receipt.get("s3_uri") != expected_s3_uri
    ):
        raise ReceiptCaptureError("admitted final receipt identity mismatch")
    return matches[0], terminal, tar_admission


def _pod_uid(kubeconfig: Path, namespace: str, pod: str) -> str:
    value = evidence.strict_json_loads(
        _run(
            [
                "kubectl",
                "--kubeconfig",
                str(kubeconfig),
                "-n",
                namespace,
                "get",
                "pod",
                pod,
                "-o",
                "json",
            ]
        ),
        require_object=True,
    )
    uid = value.get("metadata", {}).get("uid")
    if not isinstance(uid, str) or not uid:
        raise ReceiptCaptureError("worker pod UID is absent")
    return uid


def _observe_mapping(mapping: dict[str, Any], kubeconfig: Path) -> dict[str, Any]:
    return ray_capture.observe_mapping(
        logical_cluster=mapping["logical_cluster"],
        kubeconfig=kubeconfig,
        namespace=mapping["k8s_namespace"],
        head_kind=mapping["head_target"]["kind"],
        head_name=mapping["head_target"]["name"],
        local_port=mapping["local_dashboard_port"],
        port_forward_pid=mapping["port_forward_pid"],
        observed_utc=mapping["observed_utc"],
    )


def _existing_output(path: Path, expected_s3_uri: str, receipt_hash: str) -> dict[str, Any] | None:
    if not path.exists():
        return None
    value = evidence.strict_json_load_path(path, require_object=True)
    if (
        value.get("transport") != "s3_get"
        or value.get("s3_uri") != expected_s3_uri
        or value.get("object_uri") != expected_s3_uri.rstrip("/") + "/s3_receipts/final.json"
        or value.get("downloaded_receipt_sha256") != receipt_hash
        or value.get("outcome_evidence") is not False
    ):
        raise ReceiptCaptureError("existing output does not match exact receipt contract")
    return value


def capture(args: argparse.Namespace) -> dict[str, Any]:
    if not SUBMISSION_RE.fullmatch(args.submission_id):
        raise ReceiptCaptureError("unsafe submission ID")
    if not POD_RE.fullmatch(args.pod):
        raise ReceiptCaptureError("unsafe worker pod")
    if not args.remote_source_root.startswith("/") or ".." in PurePosixPath(args.remote_source_root).parts:
        raise ReceiptCaptureError("remote source root must be one absolute literal path")
    wait_for_admissions(
        args.evidence_root,
        args.submission_id,
        wait_seconds=args.wait_seconds,
        timeout_seconds=args.timeout_seconds,
    )
    admitted_body, terminal, tar_admission = _load_admitted_receipt(
        args.evidence_root, args.submission_id, args.expected_s3_uri
    )
    receipt_hash = hashlib.sha256(admitted_body).hexdigest()
    existing = _existing_output(args.output, args.expected_s3_uri, receipt_hash)
    if existing is not None:
        return existing
    mapping_hash = terminal.get("mapping_sha256")
    if not isinstance(mapping_hash, str):
        raise ReceiptCaptureError("terminal admission lacks mapping SHA256")
    mapping = evidence.strict_json_load_path(
        args.evidence_root / "mappings" / (mapping_hash + ".json"),
        require_object=True,
    )
    mapping = evidence.validate_control_plane_mapping(mapping)
    if evidence.canonical_hash(mapping) != mapping_hash:
        raise ReceiptCaptureError("frozen mapping hash mismatch")

    pre_mapping = _observe_mapping(mapping, args.kubeconfig)
    pre_uid = _pod_uid(args.kubeconfig, mapping["k8s_namespace"], args.pod)
    raw_result = _run(
        [
            "kubectl",
            "--kubeconfig",
            str(args.kubeconfig),
            "-n",
            mapping["k8s_namespace"],
            "exec",
            args.pod,
            "--",
            "python3",
            "-c",
            REMOTE_SCRIPT,
            args.remote_source_root,
            args.expected_s3_uri,
        ]
    )
    post_uid = _pod_uid(args.kubeconfig, mapping["k8s_namespace"], args.pod)
    post_mapping = _observe_mapping(mapping, args.kubeconfig)
    if pre_mapping != mapping or post_mapping != mapping or pre_uid != post_uid:
        raise ReceiptCaptureError("control-plane or worker identity changed during S3 GET")
    result = evidence.strict_json_loads(raw_result, require_object=True)
    try:
        remote_body = base64.b64decode(result["receipt_b64"], validate=True)
    except (KeyError, ValueError) as exc:
        raise ReceiptCaptureError("remote S3 GET payload is malformed") from exc
    if (
        result.get("sha256") != hashlib.sha256(remote_body).hexdigest()
        or result.get("length") != len(remote_body)
        or remote_body != admitted_body
    ):
        raise ReceiptCaptureError("remote S3 GET differs from admitted final receipt")

    record = {
        "schema_version": 1,
        "status": "CAPTURED_EXACT_FINAL_RECEIPT",
        "transport": "s3_get",
        "s3_uri": args.expected_s3_uri,
        "object_uri": args.expected_s3_uri.rstrip("/") + "/s3_receipts/final.json",
        "downloaded_receipt_sha256": receipt_hash,
        "retrieved_utc": evidence.canonical_utc(),
        "capture_scope": (
            "Exact worker-side S3 GET consistency evidence; credentials remained "
            "inside the bound mode-0600 worker file."
        ),
        "outcome_evidence": False,
        "submission_id": args.submission_id,
        "mapping_sha256": mapping_hash,
        "terminal_capture_sha256": terminal["capture_sha256"],
        "tar_sha256": tar_admission["tar_sha256"],
        "tar_source_sha256": evidence.canonical_hash(tar_admission["source"]),
        "pod": args.pod,
        "pod_uid": pre_uid,
        "remote_source_root_sha256": evidence.sha256_hex(
            args.remote_source_root.encode("utf-8")
        ),
    }
    body = evidence.canonical_json_bytes(record)
    digest = evidence.sha256_hex(body)
    evidence.create_if_absent(
        args.evidence_root / "s3_receipt_captures" / (digest + ".json"), body
    )
    if args.output.exists():
        return _existing_output(args.output, args.expected_s3_uri, receipt_hash) or record
    args.output.parent.mkdir(parents=True, exist_ok=True)
    evidence.create_if_absent(args.output, body)
    return record


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--evidence-root", type=Path, required=True)
    result.add_argument("--submission-id", required=True)
    result.add_argument("--kubeconfig", type=Path, required=True)
    result.add_argument("--pod", required=True)
    result.add_argument("--remote-source-root", required=True)
    result.add_argument("--expected-s3-uri", required=True)
    result.add_argument("--output", type=Path, required=True)
    result.add_argument("--wait-seconds", type=float)
    result.add_argument("--timeout-seconds", type=float)
    return result


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.wait_seconds is not None and args.wait_seconds < 10:
        raise SystemExit("--wait-seconds must be at least 10")
    if args.timeout_seconds is not None and args.timeout_seconds <= 0:
        raise SystemExit("--timeout-seconds must be positive")
    try:
        value = capture(args)
    except (ReceiptCaptureError, evidence.EvidenceError, OSError, subprocess.CalledProcessError) as exc:
        print(json.dumps({"state": "INVALID", "error": str(exc)}, sort_keys=True))
        return 1
    print(
        json.dumps(
            {
                "state": value.get("status"),
                "submission_id": value.get("submission_id"),
                "downloaded_receipt_sha256": value.get("downloaded_receipt_sha256"),
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
