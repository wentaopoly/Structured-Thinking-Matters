#!/usr/bin/env python3
"""Immutable, local-only terminal evidence primitives.

This module deliberately has no cluster, credential, or submission code.  A
collector supplies already-frozen control-plane data plus injectable observers.
"""
from __future__ import annotations

import contextlib
import datetime as _dt
import fcntl
import hashlib
import io
import json
import os
import tarfile
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any, Callable, Mapping

CONTROL_MAPPING_SCHEMA_VERSION = "terminal-control-plane/v1"
TERMINAL_SCHEMA_VERSION = "terminal-projection/v1"
CAPTURE_SCHEMA_VERSION = "terminal-capture/v1"
TAR_SCHEMA_VERSION = "terminal-tar-admission/v1"
MIN_EPOCH_MS = 1_500_000_000_000
MAX_EPOCH_MS = 4_000_000_000_000


class EvidenceError(ValueError):
    """Malformed or unverifiable evidence."""


class ConflictError(EvidenceError):
    """An immutable name was already bound to different bytes."""


def _pairs_no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise EvidenceError("duplicate JSON key: %s" % key)
        result[key] = value
    return result


def _bad_constant(value: str) -> None:
    raise EvidenceError("non-finite JSON number: %s" % value)


def strict_json_loads(data: bytes | str, *, require_object: bool = False) -> Any:
    """Load JSON without duplicate keys or NaN/Infinity."""
    try:
        value = json.loads(data, object_pairs_hook=_pairs_no_duplicates,
                           parse_constant=_bad_constant)
    except (TypeError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise EvidenceError("invalid strict JSON") from exc
    if require_object and not isinstance(value, dict):
        raise EvidenceError("JSON value must be an object")
    return value


def strict_json_load_path(path: str | Path, *, require_object: bool = False) -> Any:
    try:
        data = Path(path).read_bytes()
    except OSError as exc:
        raise EvidenceError("cannot read immutable JSON evidence") from exc
    return strict_json_loads(data, require_object=require_object)


def canonical_json_bytes(value: Any) -> bytes:
    try:
        return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
                          allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise EvidenceError("not canonical JSON serializable") from exc


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_hash(value: Any) -> str:
    return sha256_hex(canonical_json_bytes(value))


def _exact_keys(value: Mapping[str, Any], keys: set[str], label: str) -> None:
    if not isinstance(value, dict) or set(value) != keys:
        missing, extra = keys - set(value or {}), set(value or {}) - keys
        raise EvidenceError("%s schema mismatch (missing=%s extra=%s)" %
                            (label, sorted(missing), sorted(extra)))


def _string(value: Any, label: str) -> None:
    if not isinstance(value, str) or not value:
        raise EvidenceError("%s must be a nonempty string" % label)


def _integer(value: Any, label: str, *, low: int | None = None,
             high: int | None = None) -> None:
    if type(value) is not int or (low is not None and value < low) or \
            (high is not None and value > high):
        raise EvidenceError("%s must be an integer in range" % label)


def _hash(value: Any, label: str) -> None:
    if not isinstance(value, str) or len(value) != 64:
        raise EvidenceError("%s must be a SHA256 hex digest" % label)
    try:
        int(value, 16)
    except ValueError as exc:
        raise EvidenceError("%s must be a SHA256 hex digest" % label) from exc


def canonical_utc(value: _dt.datetime | None = None) -> str:
    value = value or _dt.datetime.now(_dt.timezone.utc)
    if value.tzinfo is None:
        raise EvidenceError("UTC timestamp must be timezone-aware")
    value = value.astimezone(_dt.timezone.utc)
    return value.strftime("%Y-%m-%dT%H:%M:%S.") + f"{value.microsecond:06d}Z"


def utc_to_ms(value: str) -> int:
    if not isinstance(value, str) or len(value) != 27 or not value.endswith("Z"):
        raise EvidenceError("timestamp must be canonical UTC microseconds")
    try:
        parsed = _dt.datetime.strptime(value, "%Y-%m-%dT%H:%M:%S.%fZ")
    except ValueError as exc:
        raise EvidenceError("timestamp must be canonical UTC microseconds") from exc
    if canonical_utc(parsed.replace(tzinfo=_dt.timezone.utc)) != value:
        raise EvidenceError("timestamp is not canonical UTC")
    return int(parsed.replace(tzinfo=_dt.timezone.utc).timestamp() * 1000)


def validate_control_plane_mapping(mapping: Mapping[str, Any]) -> dict[str, Any]:
    """Validate the whole frozen mapping; unknown fields are never tolerated."""
    keys = {"schema_version", "logical_cluster", "kubeconfig_sha256", "k8s_context",
            "k8s_namespace", "head_target", "ray", "remote_dashboard_port",
            "local_dashboard_port", "port_forward_pid", "process_start_identity",
            "socket_identity", "invocation_sha256", "observed_utc"}
    _exact_keys(mapping, keys, "control-plane mapping")
    if mapping["schema_version"] != CONTROL_MAPPING_SCHEMA_VERSION:
        raise EvidenceError("unsupported control-plane schema version")
    for key in ("logical_cluster", "k8s_context", "k8s_namespace",
                "process_start_identity", "socket_identity"):
        _string(mapping[key], key)
    _hash(mapping["kubeconfig_sha256"], "kubeconfig_sha256")
    _hash(mapping["invocation_sha256"], "invocation_sha256")
    _exact_keys(mapping["head_target"], {"kind", "name", "uid"}, "head_target")
    for key in ("kind", "name", "uid"):
        _string(mapping["head_target"][key], "head_target." + key)
    _exact_keys(mapping["ray"], {"version", "git_commit", "session_start_ms"}, "ray")
    _string(mapping["ray"]["version"], "ray.version")
    _string(mapping["ray"]["git_commit"], "ray.git_commit")
    _integer(mapping["ray"]["session_start_ms"], "ray.session_start_ms", low=0,
             high=MAX_EPOCH_MS)
    for key in ("remote_dashboard_port", "local_dashboard_port"):
        _integer(mapping[key], key, low=1, high=65535)
    _integer(mapping["port_forward_pid"], "port_forward_pid", low=1)
    utc_to_ms(mapping["observed_utc"])
    return dict(mapping)


@contextlib.contextmanager
def submission_lock(root: str | Path, mapping_hash: str, submission_id: str):
    _hash(mapping_hash, "mapping_hash")
    _string(submission_id, "submission_id")
    lock_dir = Path(root) / "locks"
    lock_dir.mkdir(parents=True, exist_ok=True)
    # Hash the submission ID so it cannot become a path component.
    name = mapping_hash + "." + sha256_hex(submission_id.encode()) + ".lock"
    with (lock_dir / name).open("a+b") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def create_if_absent(path: str | Path, data: bytes) -> bool:
    """Atomically bind *path* to bytes.  False means an equal prior binding."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".evidence-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.link(temporary, path)
            return True
        except FileExistsError:
            if path.read_bytes() == data:
                return False
            raise ConflictError("immutable path already has different bytes: %s" % path)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass


def verify_content_addressed_file(path: str | Path, expected_hash: str | None = None) -> bytes:
    path = Path(path)
    data = path.read_bytes()
    digest = sha256_hex(data)
    if expected_hash is not None:
        _hash(expected_hash, "expected_hash")
        if digest != expected_hash:
            raise EvidenceError("content-addressed file hash mismatch")
    stem = path.name.split(".", 1)[0]
    if len(stem) == 64 and stem != digest:
        raise EvidenceError("content-addressed file path/hash mismatch")
    return data


def write_pointer_certificate(path: str | Path, target_hash: str,
                              certificate: Mapping[str, Any]) -> bool:
    _hash(target_hash, "target_hash")
    if not isinstance(certificate, dict):
        raise EvidenceError("pointer certificate must be an object")
    value = {"schema_version": "immutable-pointer/v1", "target_sha256": target_hash,
             "certificate": certificate}
    return create_if_absent(path, canonical_json_bytes(value))


def _observe(observer: Callable[..., Mapping[str, Any]], mapping: Mapping[str, Any],
             endpoint: str) -> dict[str, Any]:
    try:
        observed = observer(mapping, endpoint)
    except TypeError:
        observed = observer()
    observed = validate_control_plane_mapping(observed)
    if canonical_json_bytes(observed) != canonical_json_bytes(mapping):
        raise EvidenceError("runtime identity differs from frozen mapping")
    return observed


def _http_result(result: Any) -> tuple[int, Mapping[str, str], bytes]:
    if isinstance(result, tuple) and len(result) == 3:
        status, headers, body = result
    else:
        status, headers, body = result.status, result.headers, result.body
    if type(status) is not int or not isinstance(headers, Mapping) or not isinstance(body, bytes):
        raise EvidenceError("HTTP adapter returned invalid response")
    return status, headers, body


def _content_type(headers: Mapping[str, str]) -> str:
    for key, value in headers.items():
        if key.lower() == "content-type" and isinstance(value, str):
            return value.split(";", 1)[0].strip().lower()
    return ""


def projected_terminal(raw: Mapping[str, Any], submission_id: str,
                       selected_metadata: Mapping[str, Any]) -> dict[str, Any]:
    """Project an actual Ray Job response while retaining the original bytes elsewhere."""
    if not isinstance(raw, dict) or not isinstance(selected_metadata, dict):
        raise EvidenceError("raw and selected metadata must be objects")
    _string(submission_id, "submission_id")
    if raw.get("submission_id") != submission_id:
        raise EvidenceError("raw submission_id does not exactly match requested submission")
    metadata = raw.get("metadata")
    if not isinstance(metadata, dict):
        raise EvidenceError("raw terminal response metadata must be an object")
    # selected_metadata is both a whitelist and expected values. This prevents a
    # collector from silently substituting mutable metadata after capture.  Use
    # JSON encodings for equality so JSON's distinct bool and integer types are
    # not conflated by Python's ordinary equality rules.
    for key, expected in selected_metadata.items():
        _string(key, "selected metadata key")
        if key not in metadata or canonical_json_bytes(metadata[key]) != canonical_json_bytes(expected):
            raise EvidenceError("selected metadata does not exactly match raw response")
    required = {"status", "driver_exit_code", "start_time", "end_time", "submission_id", "metadata"}
    if not required.issubset(raw):
        raise EvidenceError("raw terminal response lacks required fields")
    if raw["status"] != "SUCCEEDED" or type(raw["driver_exit_code"]) is not int or \
            raw["driver_exit_code"] != 0:
        raise EvidenceError("response is not a successful zero-exit terminal state")
    _integer(raw["start_time"], "start_time", low=MIN_EPOCH_MS, high=MAX_EPOCH_MS)
    _integer(raw["end_time"], "end_time", low=MIN_EPOCH_MS, high=MAX_EPOCH_MS)
    if raw["start_time"] > raw["end_time"]:
        raise EvidenceError("terminal timestamps are reversed")
    return {"schema_version": TERMINAL_SCHEMA_VERSION, "submission_id": submission_id,
            "selected_metadata": dict(selected_metadata), "status": "SUCCEEDED",
            # Keep normalized field names for downstream consumers, although
            # Ray's native response uses driver_exit_code/start_time/end_time.
            "native_driver_exit": 0, "start_time_ms": raw["start_time"],
            "end_time_ms": raw["end_time"]}


def validate_projected_terminal(value: Mapping[str, Any], capture_utc: str | None = None) -> dict[str, Any]:
    keys = {"schema_version", "submission_id", "selected_metadata", "status",
            "native_driver_exit", "start_time_ms", "end_time_ms"}
    _exact_keys(value, keys, "projected terminal")
    if value["schema_version"] != TERMINAL_SCHEMA_VERSION or value["status"] != "SUCCEEDED":
        raise EvidenceError("invalid terminal schema/version/status")
    _string(value["submission_id"], "submission_id")
    if not isinstance(value["selected_metadata"], dict):
        raise EvidenceError("selected_metadata must be an object")
    if type(value["native_driver_exit"]) is not int or value["native_driver_exit"] != 0:
        raise EvidenceError("native_driver_exit must be exact integer zero")
    _integer(value["start_time_ms"], "start_time_ms", low=MIN_EPOCH_MS, high=MAX_EPOCH_MS)
    _integer(value["end_time_ms"], "end_time_ms", low=MIN_EPOCH_MS, high=MAX_EPOCH_MS)
    if value["start_time_ms"] > value["end_time_ms"]:
        raise EvidenceError("terminal timestamps are reversed")
    if capture_utc is not None and value["end_time_ms"] > utc_to_ms(capture_utc) + 300_000:
        raise EvidenceError("terminal end time is too far beyond capture time")
    return dict(value)


def _conflict(root: Path, category: str, submission_id: str, body: Mapping[str, Any]) -> None:
    marker = root / "conflicts" / category / (sha256_hex(submission_id.encode()) + "." +
                                               canonical_hash(body) + ".json")
    create_if_absent(marker, canonical_json_bytes(body))


def capture_terminal(root: str | Path, frozen_mapping: Mapping[str, Any], submission_id: str,
                     endpoint: str, allowed_endpoints: set[str] | frozenset[str],
                     selected_metadata: Mapping[str, Any], identity_observer: Callable[..., Mapping[str, Any]],
                     http_get: Callable[[str], Any], *, now: _dt.datetime | None = None) -> dict[str, Any]:
    """Capture and first-success-admit a terminal response under one flock."""
    root = Path(root)
    mapping = validate_control_plane_mapping(frozen_mapping)
    mapping_hash = canonical_hash(mapping)
    _string(endpoint, "endpoint")
    if endpoint not in allowed_endpoints:
        raise EvidenceError("endpoint is not allowlisted")
    with submission_lock(root, mapping_hash, submission_id):
        pre = _observe(identity_observer, mapping, endpoint)
        status, headers, body = _http_result(http_get(endpoint))
        if status != 200 or _content_type(headers) != "application/json":
            raise EvidenceError("terminal HTTP response must be 200 application/json")
        raw = strict_json_loads(body, require_object=True)
        post = _observe(identity_observer, mapping, endpoint)
        capture_utc = canonical_utc(now)
        projection = projected_terminal(raw, submission_id, selected_metadata)
        validate_projected_terminal(projection, capture_utc)
        raw_hash = sha256_hex(body)
        raw_path = root / "raw" / (raw_hash + ".json")
        create_if_absent(raw_path, body)
        envelope = {"schema_version": CAPTURE_SCHEMA_VERSION, "mapping_sha256": mapping_hash,
                    "submission_id": submission_id, "endpoint": endpoint,
                    "capture_utc": capture_utc, "pre_observation_sha256": canonical_hash(pre),
                    "post_observation_sha256": canonical_hash(post), "response_sha256": raw_hash,
                    "response_length": len(body), "response_path": str(raw_path.relative_to(root)),
                    "projected_terminal": projection}
        envelope_bytes = canonical_json_bytes(envelope)
        envelope_hash = sha256_hex(envelope_bytes)
        create_if_absent(root / "captures" / (envelope_hash + ".json"), envelope_bytes)
        admission = {"schema_version": "terminal-admission/v1", "mapping_sha256": mapping_hash,
                     "submission_id": submission_id, "raw_sha256": raw_hash,
                     "projected_terminal": projection, "capture_sha256": envelope_hash}
        admission_path = root / "admissions" / (sha256_hex(submission_id.encode()) + ".json")
        try:
            create_if_absent(admission_path, canonical_json_bytes(admission))
        except ConflictError:
            existing = strict_json_load_path(admission_path, require_object=True)
            if existing.get("raw_sha256") == raw_hash and existing.get("projected_terminal") == projection and \
                    existing.get("mapping_sha256") == mapping_hash:
                return existing
            _conflict(root, "terminal", submission_id,
                      {"submission_id": submission_id, "existing_sha256": canonical_hash(existing),
                       "attempt_sha256": canonical_hash(admission)})
            raise ConflictError("first successful terminal admission is authoritative")
        return admission


def validate_tar_source(source: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(source, dict) or "kind" not in source:
        raise EvidenceError("tar source must be an object with kind")
    if source["kind"] == "kubectl":
        _exact_keys(source, {"kind", "pod_uid", "immutable_path", "command_identity"}, "kubectl source")
        for key in ("pod_uid", "immutable_path", "command_identity"):
            _string(source[key], key)
    elif source["kind"] == "s3":
        _exact_keys(source, {"kind", "prefix", "object", "final_receipt_sha256",
                             "artifact_manifest_sha256"}, "s3 source")
        for key in ("prefix", "object"):
            _string(source[key], key)
        _hash(source["final_receipt_sha256"], "final_receipt_sha256")
        _hash(source["artifact_manifest_sha256"], "artifact_manifest_sha256")
    else:
        raise EvidenceError("unsupported tar source kind")
    return dict(source)


def tar_member_manifest(raw_tar: bytes) -> tuple[list[dict[str, Any]], str]:
    try:
        archive = tarfile.open(fileobj=io.BytesIO(raw_tar), mode="r:*")
        with archive:
            members = archive.getmembers()
            manifest: list[dict[str, Any]] = []
            names: set[str] = set()
            for member in members:
                path = PurePosixPath(member.name)
                if path.is_absolute() or not member.name or any(p in ("", ".", "..") for p in path.parts):
                    raise EvidenceError("unsafe tar member path")
                if member.name in names:
                    raise EvidenceError("duplicate tar member path")
                names.add(member.name)
                # Directory headers are normal in tar archives and carry no
                # artifact bytes. They remain subject to safe-path and
                # duplicate-name checks; the content manifest is file-only so
                # it exactly matches a safely extracted plain-file tree.
                if member.isdir():
                    continue
                if not member.isfile() or member.issym() or member.islnk():
                    raise EvidenceError("tar contains nonregular/link member")
                stream = archive.extractfile(member)
                if stream is None:
                    raise EvidenceError("cannot read tar member")
                content = stream.read()
                if len(content) != member.size:
                    raise EvidenceError("truncated tar member")
                manifest.append({"path": member.name, "type": "file", "size": member.size,
                                 "sha256": sha256_hex(content)})
    except (tarfile.TarError, EOFError) as exc:
        raise EvidenceError("invalid or truncated tar") from exc
    manifest.sort(key=lambda item: item["path"])
    return manifest, canonical_hash(manifest)


def admit_tar(root: str | Path, frozen_mapping_hash: str, submission_id: str,
              admitted_terminal_hash: str, source: Mapping[str, Any], raw_tar: bytes,
              artifact_identity_validator: Callable[[str, str, Mapping[str, Any], list[dict[str, Any]]], bool]) -> dict[str, Any]:
    """CAS-bind a proven artifact tar to an already admitted terminal capture."""
    root = Path(root)
    _hash(frozen_mapping_hash, "frozen_mapping_hash")
    _hash(admitted_terminal_hash, "admitted_terminal_hash")
    source = validate_tar_source(source)
    manifest, manifest_root = tar_member_manifest(raw_tar)
    with submission_lock(root, frozen_mapping_hash, submission_id):
        terminal = strict_json_load_path(root / "admissions" / (sha256_hex(submission_id.encode()) + ".json"),
                                         require_object=True)
        if terminal.get("mapping_sha256") != frozen_mapping_hash or \
                terminal.get("capture_sha256") != admitted_terminal_hash or \
                terminal.get("submission_id") != submission_id:
            raise EvidenceError("tar does not bind to the admitted terminal evidence")
        if artifact_identity_validator(submission_id, admitted_terminal_hash, source, manifest) is not True:
            raise EvidenceError("artifact identity validator did not prove attribution")
        tar_hash = sha256_hex(raw_tar)
        create_if_absent(root / "raw_tar" / (tar_hash + ".tar"), raw_tar)
        admission = {"schema_version": TAR_SCHEMA_VERSION, "mapping_sha256": frozen_mapping_hash,
                     "submission_id": submission_id, "terminal_capture_sha256": admitted_terminal_hash,
                     "source": source, "tar_sha256": tar_hash, "manifest": manifest,
                     "manifest_root_sha256": manifest_root}
        path = root / "tar_admissions" / (sha256_hex(submission_id.encode()) + ".json")
        try:
            create_if_absent(path, canonical_json_bytes(admission))
        except ConflictError:
            existing = strict_json_load_path(path, require_object=True)
            comparable = ("mapping_sha256", "submission_id", "terminal_capture_sha256", "source",
                          "tar_sha256", "manifest_root_sha256")
            if all(existing.get(k) == admission[k] for k in comparable):
                return existing
            _conflict(root, "tar", submission_id,
                      {"submission_id": submission_id, "existing_sha256": canonical_hash(existing),
                       "attempt_sha256": canonical_hash(admission)})
            raise ConflictError("first proven tar admission is authoritative")
        return admission
