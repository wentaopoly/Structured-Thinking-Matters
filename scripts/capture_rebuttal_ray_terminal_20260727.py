#!/usr/bin/env python3
"""Freeze a Ray control plane and capture one exact terminal job response.

The program is deliberately read-only with respect to Kubernetes and Ray.  It
never lists jobs, submits work, stops work, reads outcome metrics, or reads
credential contents.  Terminal JSON is stored byte-for-byte through
``rebuttal_terminal_evidence_20260727``.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import rebuttal_terminal_evidence_20260727 as evidence

SUBMISSION_RE = re.compile(r"^[A-Za-z0-9_-]+$")
ALIAS_RE = re.compile(r"^[A-Za-z0-9_.-]+$")


def _run(arguments: list[str]) -> bytes:
    result = subprocess.run(arguments, check=True, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    return result.stdout


def _http_get(url: str) -> tuple[int, dict[str, str], bytes]:
    request = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.status, dict(response.headers.items()), response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers.items()), exc.read()


def _strict_object(data: bytes, label: str) -> dict[str, Any]:
    value = evidence.strict_json_loads(data, require_object=True)
    if not isinstance(value, dict):
        raise evidence.EvidenceError(label + " must be an object")
    return value


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _process_identity(pid: int) -> tuple[str, str]:
    output = _run(["ps", "-p", str(pid), "-o", "lstart=", "-o", "command="])
    line = output.decode("utf-8", "strict").strip()
    if not line:
        raise evidence.EvidenceError("port-forward process is absent")
    # macOS lstart is exactly five whitespace-delimited fields.
    fields = line.split(None, 5)
    if len(fields) != 6:
        raise evidence.EvidenceError("unexpected ps process identity")
    started, command = " ".join(fields[:5]), fields[5]
    if "kubectl" not in command or "port-forward" not in command:
        raise evidence.EvidenceError("PID is not a kubectl port-forward")
    return f"pid={pid};lstart={started}", evidence.sha256_hex(command.encode("utf-8"))


def _socket_identity(pid: int, local_port: int) -> str:
    output = _run([
        "lsof", "-nP", "-a", "-p", str(pid), f"-iTCP:{local_port}",
        "-sTCP:LISTEN", "-F", "pn",
    ]).decode("utf-8", "strict")
    names = sorted(line[1:] for line in output.splitlines() if line.startswith("n"))
    if not names or not all(str(local_port) in name for name in names):
        raise evidence.EvidenceError("port-forward listening socket is absent")
    return "sha256:" + evidence.canonical_hash({"pid": pid, "listeners": names})


def observe_mapping(*, logical_cluster: str, kubeconfig: Path, namespace: str,
                    head_kind: str, head_name: str, local_port: int,
                    port_forward_pid: int, observed_utc: str | None = None) -> dict[str, Any]:
    """Observe only identities required to bind one existing port-forward."""
    if not kubeconfig.is_file():
        raise evidence.EvidenceError("kubeconfig is absent")
    context = _run([
        "kubectl", "--kubeconfig", str(kubeconfig), "config", "current-context",
    ]).decode("utf-8", "strict").strip()
    target = _strict_object(_run([
        "kubectl", "--kubeconfig", str(kubeconfig), "-n", namespace, "get",
        head_kind.lower(), head_name, "-o", "json",
    ]), "Kubernetes head target")
    uid = target.get("metadata", {}).get("uid")
    if not isinstance(uid, str) or not uid:
        raise evidence.EvidenceError("Kubernetes head target UID is absent")
    status, headers, raw_metadata = _http_get(
        f"http://127.0.0.1:{local_port}/api/v0/cluster_metadata"
    )
    if status != 200 or not any(
        key.lower() == "content-type" and value.split(";", 1)[0].strip().lower() == "application/json"
        for key, value in headers.items()
    ):
        raise evidence.EvidenceError("Ray cluster metadata is not 200 application/json")
    cluster = _strict_object(raw_metadata, "Ray cluster metadata")
    data = cluster.get("data")
    if cluster.get("result") is not True or not isinstance(data, dict):
        raise evidence.EvidenceError("Ray cluster metadata response failed")
    process_start, invocation_hash = _process_identity(port_forward_pid)
    mapping = {
        "schema_version": evidence.CONTROL_MAPPING_SCHEMA_VERSION,
        "logical_cluster": logical_cluster,
        "kubeconfig_sha256": _sha256_file(kubeconfig),
        "k8s_context": context,
        "k8s_namespace": namespace,
        "head_target": {"kind": head_kind, "name": head_name, "uid": uid},
        "ray": {
            "version": data.get("rayVersion"),
            "git_commit": data.get("gitCommit"),
            "session_start_ms": data.get("sessionStartTimestampMs"),
        },
        "remote_dashboard_port": 8265,
        "local_dashboard_port": local_port,
        "port_forward_pid": port_forward_pid,
        "process_start_identity": process_start,
        "socket_identity": _socket_identity(port_forward_pid, local_port),
        "invocation_sha256": invocation_hash,
        "observed_utc": observed_utc or evidence.canonical_utc(),
    }
    return evidence.validate_control_plane_mapping(mapping)


def freeze_mapping(args: argparse.Namespace) -> dict[str, Any]:
    if not ALIAS_RE.fullmatch(args.alias):
        raise evidence.EvidenceError("unsafe mapping alias")
    mapping = observe_mapping(
        logical_cluster=args.logical_cluster, kubeconfig=args.kubeconfig,
        namespace=args.namespace, head_kind=args.head_kind, head_name=args.head_name,
        local_port=args.local_port, port_forward_pid=args.port_forward_pid,
    )
    body = evidence.canonical_json_bytes(mapping)
    digest = evidence.sha256_hex(body)
    root = args.evidence_root
    content_path = root / "mappings" / (digest + ".json")
    alias_path = root / "mapping_aliases" / (args.alias + ".json")
    evidence.create_if_absent(content_path, body)
    evidence.create_if_absent(alias_path, body)
    return {"mapping_sha256": digest, "mapping_path": str(content_path),
            "alias_path": str(alias_path)}


def _load_selected_metadata(path: Path) -> dict[str, Any]:
    value = evidence.strict_json_load_path(path, require_object=True)
    if not isinstance(value, dict) or not value:
        raise evidence.EvidenceError("selected metadata must be a nonempty object")
    if any(not isinstance(key, str) or not key for key in value):
        raise evidence.EvidenceError("selected metadata keys must be strings")
    return value


def capture_or_watch(args: argparse.Namespace) -> dict[str, Any]:
    if not SUBMISSION_RE.fullmatch(args.submission_id):
        raise evidence.EvidenceError("unsafe submission id")
    mapping = evidence.strict_json_load_path(args.mapping, require_object=True)
    mapping = evidence.validate_control_plane_mapping(mapping)
    if evidence.canonical_hash(mapping) != args.mapping.stem:
        raise evidence.EvidenceError("mapping filename is not its canonical SHA256")
    selected = _load_selected_metadata(args.selected_metadata)
    endpoint = (
        f"http://127.0.0.1:{mapping['local_dashboard_port']}"
        f"/api/jobs/{args.submission_id}"
    )

    def observer(*_unused: Any) -> Mapping[str, Any]:
        return observe_mapping(
            logical_cluster=mapping["logical_cluster"], kubeconfig=args.kubeconfig,
            namespace=mapping["k8s_namespace"],
            head_kind=mapping["head_target"]["kind"],
            head_name=mapping["head_target"]["name"],
            local_port=mapping["local_dashboard_port"],
            port_forward_pid=mapping["port_forward_pid"],
            observed_utc=mapping["observed_utc"],
        )

    while True:
        status_code, headers, body = _http_get(endpoint)
        if status_code != 200:
            raise evidence.EvidenceError("exact Ray job endpoint did not return 200")
        current = _strict_object(body, "Ray job response")
        if current.get("submission_id") != args.submission_id:
            raise evidence.EvidenceError("Ray endpoint returned a different submission")
        status = current.get("status")
        if status == "SUCCEEDED":
            return evidence.capture_terminal(
                args.evidence_root, mapping, args.submission_id, endpoint, {endpoint},
                selected, observer, _http_get,
                now=dt.datetime.now(dt.timezone.utc),
            )
        if status in {"FAILED", "STOPPED"}:
            raise evidence.EvidenceError("Ray job reached unsuccessful terminal state: " + status)
        print(json.dumps({
            "submission_id": args.submission_id,
            "status": status,
            "observed_utc": evidence.canonical_utc(),
        }, sort_keys=True), flush=True)
        if args.interval_seconds is None:
            raise evidence.EvidenceError("Ray job is not terminal")
        time.sleep(args.interval_seconds)


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description=__doc__)
    sub = result.add_subparsers(dest="command", required=True)
    freeze = sub.add_parser("freeze")
    freeze.add_argument("--evidence-root", type=Path, required=True)
    freeze.add_argument("--alias", required=True)
    freeze.add_argument("--logical-cluster", required=True)
    freeze.add_argument("--kubeconfig", type=Path, required=True)
    freeze.add_argument("--namespace", required=True)
    freeze.add_argument("--head-kind", choices=("Pod", "Service"), required=True)
    freeze.add_argument("--head-name", required=True)
    freeze.add_argument("--local-port", type=int, required=True)
    freeze.add_argument("--port-forward-pid", type=int, required=True)

    capture = sub.add_parser("capture")
    capture.add_argument("--evidence-root", type=Path, required=True)
    capture.add_argument("--mapping", type=Path, required=True)
    capture.add_argument("--kubeconfig", type=Path, required=True)
    capture.add_argument("--submission-id", required=True)
    capture.add_argument("--selected-metadata", type=Path, required=True)
    capture.add_argument("--interval-seconds", type=float)
    return result


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.command == "freeze":
        output = freeze_mapping(args)
    else:
        if args.interval_seconds is not None and args.interval_seconds < 10:
            raise evidence.EvidenceError("interval must be at least 10 seconds")
        output = capture_or_watch(args)
    print(json.dumps(output, sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
