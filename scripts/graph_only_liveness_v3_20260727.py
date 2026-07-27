#!/usr/bin/env python3
"""Fail-closed, outcome-blind shard-0 liveness selection and exact stop v3.

The module has no cluster client dependency.  ``capture`` and ``actuate`` use
only an explicitly supplied exact HTTP endpoint; callers must provide the
already-frozen mapping.  No result artifact is opened by this module.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import secrets
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE_ROOT = ROOT / "experiments/rebuttal_20260726/terminal_evidence_20260727"
GRAPH_ROOT = ROOT / "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727"
MAPPING_SHA256 = "a9979120f0c11ba0b64905965afa9a0eef68f1dfcfc0d7142d2e2068e7f97c34"
H100_ID = "raysubmit_GraphOnlyNPH100UAT0V1"
A100_ID = "raysubmit_GraphOnlyNP0A100V3"
AMENDMENT = EVIDENCE_ROOT / "GRAPH_ONLY_LIVENESS_V3_AMENDMENT_20260727.md"
POLICY = EVIDENCE_ROOT / "graph_only_liveness_v3_policy.json"
VALIDATOR = ROOT / "scripts/validate_graph_only_liveness_v3_20260727.py"
COLLECTOR = ROOT / "scripts/collect_graph_only_validity_no_premise_race_20260727.py"
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
LIVE = frozenset(("RUNNING", "PENDING"))
TERMINAL = frozenset(("SUCCEEDED", "FAILED", "STOPPED"))
CUTOFF_DELAY_MS = 2_000
PROJECTION_KEYS = frozenset(("submission_id", "status", "start_time", "end_time"))


class LivenessError(ValueError):
    pass


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def canonical(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def canonical_hash(value: Any) -> str:
    """The pre-existing evidence core hashes canonical JSON without a newline."""
    return sha256_bytes(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode())


def strict_load(raw: bytes) -> dict[str, Any]:
    def bad_constant(value: str) -> None:
        raise LivenessError("nonstandard_json:" + value)
    def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        answer: dict[str, Any] = {}
        for key, value in pairs:
            if key in answer:
                raise LivenessError("duplicate_json_key:" + key)
            answer[key] = value
        return answer
    value = json.loads(raw, parse_constant=bad_constant, object_pairs_hook=unique)
    if not isinstance(value, dict):
        raise LivenessError("response_not_object")
    return value


def _sha(value: Any, label: str) -> str:
    if not isinstance(value, str) or not SHA_RE.fullmatch(value):
        raise LivenessError(label + "_not_sha256")
    return value


def _fsync_dir(path: Path) -> None:
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def atomic_json(path: Path, value: dict[str, Any]) -> str:
    """Publish, fsync, rename, fsync parent, then prove byte-for-byte readback."""
    payload = canonical(value)
    digest = sha256_bytes(payload)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if not path.is_file() or path.is_symlink() or sha256_file(path) != digest:
            raise LivenessError("refusing_overwrite_nonidentical:" + str(path))
        return digest
    fd, tmp = tempfile.mkstemp(prefix="." + path.name + ".", suffix=".tmp", dir=path.parent)
    temp = Path(tmp)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload); handle.flush(); os.fsync(handle.fileno())
        os.replace(temp, path)
        _fsync_dir(path.parent)
        if not path.is_file() or path.is_symlink() or path.read_bytes() != payload or sha256_file(path) != digest:
            raise LivenessError("atomic_readback_sha_mismatch:" + str(path))
        return digest
    finally:
        temp.unlink(missing_ok=True)


def _mapping(path: Path) -> dict[str, Any]:
    raw = path.read_bytes()
    value = strict_load(raw)
    if canonical_hash(value) != MAPPING_SHA256 or path.stem != MAPPING_SHA256:
        raise LivenessError("mapping_hash_or_filename_mismatch")
    if not isinstance(value.get("head_target"), dict) or not value["head_target"].get("uid"):
        raise LivenessError("mapping_head_identity_missing")
    if type(value.get("local_dashboard_port")) is not int:
        raise LivenessError("mapping_port_missing")
    return value


def endpoint_for(mapping: dict[str, Any], submission_id: str, endpoint: str, nonce: str) -> str:
    parsed = urllib.parse.urlsplit(endpoint)
    if parsed.scheme not in {"http", "https"} or parsed.username or parsed.password or parsed.fragment or parsed.query:
        raise LivenessError("unsafe_endpoint")
    if parsed.hostname not in {"127.0.0.1", "localhost", "::1"} or parsed.port != mapping["local_dashboard_port"]:
        raise LivenessError("endpoint_not_bound_to_frozen_head")
    if parsed.path != "/api/jobs/" + submission_id:
        raise LivenessError("endpoint_not_exact_job")
    if not re.fullmatch(r"[A-Za-z0-9_-]{16,128}", nonce):
        raise LivenessError("unsafe_nonce")
    return endpoint + "?nonce=" + urllib.parse.quote(nonce, safe="")


def _date(headers: dict[str, str]) -> int:
    raw = next((value for key, value in headers.items() if key.lower() == "date"), None)
    if not raw:
        raise LivenessError("missing_http_date")
    try:
        stamp = parsedate_to_datetime(raw)
    except (TypeError, ValueError) as exc:
        raise LivenessError("invalid_http_date") from exc
    if stamp.tzinfo is None:
        raise LivenessError("http_date_not_timezone_aware")
    return int(stamp.timestamp() * 1000)


def project_response(raw: bytes, submission_id: str) -> dict[str, Any]:
    """Extract the fixed four-field projection from a Ray 2.39 job detail.

    Duplicate keys are rejected by ``strict_load``.  All non-projected fields
    are deliberately ignored and therefore cannot affect the selector.
    """
    value = strict_load(raw)
    if not PROJECTION_KEYS.issubset(value):
        raise LivenessError("missing_projected_response_field")
    if value.get("submission_id") != submission_id or value.get("status") not in LIVE | TERMINAL:
        raise LivenessError("response_identity_or_status")
    if type(value.get("start_time")) is not int or value["start_time"] < 1_000_000_000_000:
        raise LivenessError("invalid_start_time")
    end = value.get("end_time")
    if end is not None and (type(end) is not int or end < value["start_time"]):
        raise LivenessError("invalid_end_time")
    if value["status"] in TERMINAL and end is None:
        raise LivenessError("terminal_without_end_time")
    if value["status"] in LIVE and end is not None:
        raise LivenessError("live_with_end_time")
    return {key: value[key] for key in ("submission_id", "status", "start_time", "end_time")}


def _http(url: str, method: str = "GET") -> tuple[int, dict[str, str], bytes, dict[str, str]]:
    headers = {"Cache-Control": "no-cache, no-store, max-age=0", "Pragma": "no-cache", "Accept": "application/json"}
    request = urllib.request.Request(url, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.status, dict(response.headers.items()), response.read(), headers
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers.items()), exc.read(), headers


def capture_observation(*, evidence_root: Path, mapping_path: Path, endpoint: str, submission_id: str,
                        observed_after_ms: int | None = None, nonce: str | None = None) -> dict[str, Any]:
    """Make one fresh exact no-cache GET and atomically store opaque raw evidence."""
    if submission_id != A100_ID:
        raise LivenessError("capture_is_limited_to_exact_a100_id")
    mapping = _mapping(mapping_path)
    nonce = nonce or secrets.token_urlsafe(24).replace("-", "A").replace("_", "B")
    exact = endpoint_for(mapping, submission_id, endpoint, nonce)
    started = int(time.time() * 1000)
    code, headers, raw, request_headers = _http(exact)
    ended = int(time.time() * 1000)
    if code != 200:
        raise LivenessError("exact_job_http_status:" + str(code))
    date_ms = _date(headers)
    if abs(date_ms - ((started + ended) // 2)) > 300_000:
        raise LivenessError("http_date_clock_skew_unproved")
    projection = project_response(raw, submission_id)
    if projection["status"] not in LIVE:
        raise LivenessError("selection_observation_not_live")
    if observed_after_ms is not None and (started < observed_after_ms or date_ms < observed_after_ms):
        raise LivenessError("observation_not_later_than_terminal")
    record = {
        "schema_version": "graph-only-liveness-observation/v3", "mapping_sha256": MAPPING_SHA256,
        "head_uid": mapping["head_target"]["uid"], "submission_id": submission_id,
        "request_start_ms": started, "request_end_ms": ended, "http_date_ms": date_ms,
        "request_headers": request_headers, "response_headers": {k.lower(): v for k, v in headers.items()},
        "nonce": nonce, "endpoint_path": "/api/jobs/" + submission_id,
        "raw_sha256": sha256_bytes(raw), "raw_length": len(raw), "projection": projection,
    }
    raw_path = evidence_root / "liveness_v3" / "raw" / (record["raw_sha256"] + ".json")
    atomic_json(raw_path, {"raw_utf8": raw.decode("utf-8", "strict")})
    record["raw_record_sha256"] = sha256_file(raw_path)
    digest = sha256_bytes(canonical(record))
    atomic_json(evidence_root / "liveness_v3" / "observations" / (digest + ".json"), record)
    return dict(record, observation_sha256=digest)


def load_observation(path: Path, *, after_ms: int, evidence_root: Path | None = None) -> dict[str, Any]:
    value = strict_load(path.read_bytes())
    expected = {"schema_version", "mapping_sha256", "head_uid", "submission_id", "request_start_ms", "request_end_ms", "http_date_ms", "request_headers", "response_headers", "nonce", "endpoint_path", "raw_sha256", "raw_length", "projection", "raw_record_sha256"}
    if set(value) != expected or value.get("schema_version") != "graph-only-liveness-observation/v3":
        raise LivenessError("observation_schema")
    if value.get("mapping_sha256") != MAPPING_SHA256 or value.get("submission_id") != A100_ID:
        raise LivenessError("observation_mapping_or_id")
    if value.get("endpoint_path") != "/api/jobs/" + A100_ID:
        raise LivenessError("observation_endpoint_not_exact_job")
    for key in ("raw_sha256", "raw_record_sha256"):
        _sha(value.get(key), "observation_" + key)
    if value.get("request_headers") != {"Cache-Control": "no-cache, no-store, max-age=0", "Pragma": "no-cache", "Accept": "application/json"}:
        raise LivenessError("observation_no_cache_proof_missing")
    response_headers = value.get("response_headers")
    if not isinstance(response_headers, dict) or _date(response_headers) != value.get("http_date_ms"):
        raise LivenessError("observation_http_date_proof_missing")
    projection = value.get("projection")
    if not isinstance(projection, dict) or projection.get("status") not in LIVE or projection.get("submission_id") != A100_ID:
        raise LivenessError("observation_not_exact_live_projection")
    if any(type(value.get(key)) is not int for key in ("request_start_ms", "request_end_ms", "http_date_ms")) or value["request_end_ms"] < value["request_start_ms"]:
        raise LivenessError("observation_clock_shape")
    cutoff = after_ms + CUTOFF_DELAY_MS
    if value["request_start_ms"] < cutoff or value["http_date_ms"] < cutoff:
        raise LivenessError("observation_before_2000ms_cutoff")
    if evidence_root is not None:
        raw_path = evidence_root / "liveness_v3" / "raw" / (value["raw_sha256"] + ".json")
        if not raw_path.is_file() or raw_path.is_symlink() or sha256_file(raw_path) != value["raw_record_sha256"]:
            raise LivenessError("observation_raw_evidence_missing_or_changed")
        wrapped = strict_load(raw_path.read_bytes())
        if set(wrapped) != {"raw_utf8"} or not isinstance(wrapped["raw_utf8"], str):
            raise LivenessError("observation_raw_evidence_schema")
        raw = wrapped["raw_utf8"].encode("utf-8")
        if sha256_bytes(raw) != value["raw_sha256"] or len(raw) != value["raw_length"]:
            raise LivenessError("observation_raw_evidence_hash")
        if project_response(raw, A100_ID) != projection:
            raise LivenessError("observation_raw_projection_mismatch")
    return value


def validator_outcome_independent(path: Path) -> bool:
    """Conservative source gate: an eligibility checker cannot mention result semantics."""
    forbidden = re.compile(r"\b(outcome|metric|prediction|accuracy|score|summary|answer)\b", re.I)
    return path.is_file() and not path.is_symlink() and forbidden.search(path.read_text(encoding="utf-8")) is None


def _plain_file(path: Path, label: str) -> bytes:
    if not path.is_file() or path.is_symlink():
        raise LivenessError(label + "_not_plain_file")
    return path.read_bytes()


def _load_path(path: Path, label: str) -> tuple[bytes, dict[str, Any]]:
    raw = _plain_file(path, label)
    return raw, strict_load(raw)


def _validator_module() -> Any:
    spec = importlib.util.spec_from_file_location("graph_liveness_v3_validator_runtime", VALIDATOR)
    if spec is None or spec.loader is None:
        raise LivenessError("eligibility_validator_load_failure")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def build_structural_attestation(evidence_root: Path = EVIDENCE_ROOT) -> dict[str, Any]:
    """Derive H100 eligibility from immutable structural evidence only.

    Result-file values are never decoded.  Artifact bytes are represented by
    the already-admitted tar member hashes and the raw tar is checked only as
    an opaque content-addressed blob.
    """
    if not validator_outcome_independent(VALIDATOR):
        raise LivenessError("eligibility_validator_metric_dependency")
    key = sha256_bytes(H100_ID.encode())
    terminal_path = evidence_root / "admissions" / (key + ".json")
    terminal_raw, terminal = _load_path(terminal_path, "h100_terminal_admission")
    terminal_keys = {
        "schema_version", "mapping_sha256", "submission_id", "raw_sha256",
        "projected_terminal", "capture_sha256",
    }
    if (
        set(terminal) != terminal_keys
        or terminal.get("schema_version") != "terminal-admission/v1"
        or terminal.get("submission_id") != H100_ID
    ):
        raise LivenessError("h100_terminal_admission_schema")
    for key_name in ("mapping_sha256", "raw_sha256", "capture_sha256"):
        _sha(terminal.get(key_name), "h100_terminal_" + key_name)
    projected = terminal.get("projected_terminal")
    projected_keys = {
        "schema_version", "submission_id", "status", "native_driver_exit",
        "start_time_ms", "end_time_ms", "selected_metadata",
    }
    if not isinstance(projected, dict) or set(projected) != projected_keys:
        raise LivenessError("h100_terminal_projection_schema")
    contract_path = evidence_root / "contracts" / (H100_ID + ".metadata.json")
    contract_raw, contract = _load_path(contract_path, "h100_contract")
    if (
        projected.get("schema_version") != "terminal-projection/v1"
        or projected.get("submission_id") != H100_ID
        or projected.get("status") != "SUCCEEDED"
        or projected.get("native_driver_exit") != 0
        or projected.get("selected_metadata") != contract
        or type(projected.get("start_time_ms")) is not int
        or type(projected.get("end_time_ms")) is not int
        or projected["start_time_ms"] < 1_000_000_000_000
        or projected["end_time_ms"] < projected["start_time_ms"]
    ):
        raise LivenessError("h100_terminal_projection_not_structurally_valid")
    capture_hash = terminal["capture_sha256"]
    capture_path = evidence_root / "captures" / (capture_hash + ".json")
    capture_raw, capture = _load_path(capture_path, "h100_terminal_capture")
    if sha256_bytes(capture_raw) != capture_hash:
        raise LivenessError("h100_terminal_capture_content_address")
    if (
        capture.get("schema_version") != "terminal-capture/v1"
        or capture.get("submission_id") != H100_ID
        or capture.get("response_sha256") != terminal["raw_sha256"]
        or capture.get("projected_terminal") != projected
    ):
        raise LivenessError("h100_terminal_capture_binding")
    raw_terminal_path = evidence_root / "raw" / (terminal["raw_sha256"] + ".json")
    raw_terminal = _plain_file(raw_terminal_path, "h100_raw_terminal")
    if sha256_bytes(raw_terminal) != terminal["raw_sha256"] or capture.get("response_length") != len(raw_terminal):
        raise LivenessError("h100_raw_terminal_content_address")
    tar_path = evidence_root / "tar_admissions" / (key + ".json")
    tar_raw, tar = _load_path(tar_path, "h100_tar_admission")
    tar_keys = {
        "schema_version", "mapping_sha256", "submission_id",
        "terminal_capture_sha256", "source", "tar_sha256", "manifest",
        "manifest_root_sha256",
    }
    if (
        set(tar) != tar_keys
        or tar.get("schema_version") != "terminal-tar-admission/v1"
        or tar.get("submission_id") != H100_ID
        or tar.get("mapping_sha256") != terminal["mapping_sha256"]
        or tar.get("terminal_capture_sha256") != capture_hash
    ):
        raise LivenessError("h100_tar_admission_binding")
    for key_name in ("tar_sha256", "manifest_root_sha256"):
        _sha(tar.get(key_name), "h100_" + key_name)
    raw_tar = _plain_file(evidence_root / "raw_tar" / (tar["tar_sha256"] + ".tar"), "h100_raw_tar")
    if sha256_bytes(raw_tar) != tar["tar_sha256"]:
        raise LivenessError("h100_raw_tar_content_address")
    manifest = tar.get("manifest")
    if not isinstance(manifest, list) or not manifest or canonical_hash(manifest) != tar["manifest_root_sha256"]:
        raise LivenessError("h100_tar_manifest_root")
    artifacts: dict[str, str] = {}
    for member in manifest:
        if (
            not isinstance(member, dict)
            or set(member) != {"path", "type", "size", "sha256"}
            or member.get("type") != "file"
            or type(member.get("size")) is not int
            or member["size"] < 0
            or not isinstance(member.get("path"), str)
            or not member["path"].startswith("candidate/")
        ):
            raise LivenessError("h100_tar_manifest_member")
        relative = member["path"][len("candidate/"):]
        if not relative or relative.startswith("/") or any(part in {"", ".", ".."} for part in relative.split("/")):
            raise LivenessError("h100_tar_manifest_path")
        digest = _sha(member.get("sha256"), "h100_tar_member")
        if relative in artifacts:
            raise LivenessError("h100_tar_manifest_duplicate_path")
        artifacts[relative] = digest
    required_files = {"frozen_manifest.json", "run_config.json", "outcomes.json", "summary.json"}
    if not required_files.issubset(artifacts):
        raise LivenessError("h100_tar_manifest_required_structure")
    attestation = {
        "schema_version": "graph-only-structural-eligibility/v3",
        "submission_id": H100_ID,
        "structurally_eligible": True,
        "terminal_projection": {
            "submission_id": H100_ID,
            "status": "SUCCEEDED",
            "driver_exit_code": 0,
            "start_time": projected["start_time_ms"],
            "end_time": projected["end_time_ms"],
        },
        "terminal_admission_sha256": sha256_bytes(terminal_raw),
        "terminal_capture_sha256": capture_hash,
        "raw_terminal_sha256": terminal["raw_sha256"],
        "tar_admission_sha256": sha256_bytes(tar_raw),
        "raw_tar_sha256": tar["tar_sha256"],
        "tar_manifest_root_sha256": tar["manifest_root_sha256"],
        "artifact_tree_sha256": canonical_hash(artifacts),
        "contract_sha256": sha256_bytes(contract_raw),
        "producer_sha256": sha256_file(Path(__file__)),
        "validator_sha256": sha256_file(VALIDATOR),
    }
    validator = _validator_module()
    if validator.validate_attestation(attestation, H100_ID) is not True:
        raise LivenessError("structural_attestation_validator_rejected")
    return attestation


def select_pair(left: dict[str, Any], right: dict[str, Any], *, live_observations: list[dict[str, Any]] | None = None) -> str:
    """Small symmetric pure selector used by tests and certificate construction.

    Records are projections only: ``submission_id``, ``status``, and terminal
    ``end_time``.  A non-success terminal is a hard failure, never a winner.
    """
    for record in (left, right):
        if set(record) != {"submission_id", "status", "end_time"} or not isinstance(record["submission_id"], str):
            raise LivenessError("pair_projection_schema")
        if record["status"] == "SUCCEEDED":
            if type(record["end_time"]) is not int:
                raise LivenessError("pair_terminal_clock")
        elif record["status"] not in LIVE:
            raise LivenessError("pair_failure_or_invalidity")
    terminal = [record for record in (left, right) if record["status"] == "SUCCEEDED"]
    if len(terminal) == 2:
        return min(terminal, key=lambda item: (item["end_time"], item["submission_id"]))["submission_id"]
    if len(terminal) != 1 or live_observations is None or len(live_observations) != 2:
        raise LivenessError("pair_insufficient_liveness_evidence")
    winner = terminal[0]
    loser = right if winner is left else left
    if any(item.get("submission_id") != loser["submission_id"] or item.get("status") not in LIVE for item in live_observations):
        raise LivenessError("pair_live_identity_or_status")
    cutoff = winner["end_time"] + CUTOFF_DELAY_MS
    if any(
        type(item.get("request_start_ms")) is not int
        or type(item.get("http_date_ms")) is not int
        or item["request_start_ms"] < cutoff
        or item["http_date_ms"] < cutoff
        for item in live_observations
    ):
        raise LivenessError("pair_live_before_2000ms_cutoff")
    if live_observations[1]["request_start_ms"] <= live_observations[0]["request_start_ms"]:
        raise LivenessError("pair_live_nonmonotonic")
    return winner["submission_id"]


def revoked(evidence_root: Path, certificate_sha256: str | None = None) -> bool:
    path = evidence_root / "liveness_v3" / "revocations.jsonl"
    if not path.exists():
        return False
    if not path.is_file() or path.is_symlink():
        raise LivenessError("revocation_log_not_plain")
    for line in path.read_text(encoding="utf-8").splitlines():
        value = strict_load(line.encode())
        if value.get("kind") not in {"revocation", "quarantine"} or not isinstance(value.get("reason"), str):
            raise LivenessError("revocation_record_invalid")
        if certificate_sha256 is None or value.get("certificate_sha256") == certificate_sha256:
            return True
    return False


def append_revocation(evidence_root: Path, certificate_sha256: str, reason: str, kind: str = "revocation") -> None:
    _sha(certificate_sha256, "certificate")
    if kind not in {"revocation", "quarantine"} or not reason:
        raise LivenessError("invalid_revocation")
    path = evidence_root / "liveness_v3" / "revocations.jsonl"; path.parent.mkdir(parents=True, exist_ok=True)
    raw = canonical({"kind": kind, "certificate_sha256": certificate_sha256, "reason": reason, "utc": datetime.now(timezone.utc).isoformat()})
    with path.open("ab") as handle:
        handle.write(raw); handle.flush(); os.fsync(handle.fileno())
    _fsync_dir(path.parent)


def select_v3(*, observations: list[Path], h100_terminal: dict[str, Any] | None = None,
              h100_attestation: dict[str, Any] | None = None,
              evidence_root: Path = EVIDENCE_ROOT) -> dict[str, Any]:
    """Select solely from fixed status/time/identity projections and hashes."""
    derived_attestation = build_structural_attestation(evidence_root)
    if h100_attestation is not None and h100_attestation != derived_attestation:
        raise LivenessError("externally_supplied_attestation_not_derived")
    h100_attestation = derived_attestation
    validator = _validator_module()
    if validator.validate_attestation(h100_attestation, H100_ID) is not True:
        raise LivenessError("h100_eligibility_attestation")
    derived_terminal = dict(h100_attestation["terminal_projection"])
    derived_terminal["terminal_admission_sha256"] = h100_attestation["terminal_admission_sha256"]
    if h100_terminal is not None and h100_terminal != derived_terminal:
        raise LivenessError("externally_supplied_terminal_not_derived")
    h100_terminal = derived_terminal
    if len(observations) != 2:
        raise LivenessError("requires_exactly_two_fresh_observations")
    loaded = [load_observation(path, after_ms=h100_terminal["end_time"], evidence_root=evidence_root) for path in observations]
    if (
        loaded[1]["request_start_ms"] <= loaded[0]["request_end_ms"]
        or loaded[1]["http_date_ms"] < loaded[0]["http_date_ms"]
        or loaded[1]["head_uid"] != loaded[0]["head_uid"]
    ):
        raise LivenessError("nonmonotonic_liveness_observations")
    if loaded[0]["nonce"] == loaded[1]["nonce"]:
        raise LivenessError("observations_not_fresh")
    if select_pair(
        {"submission_id": H100_ID, "status": "SUCCEEDED", "end_time": h100_terminal["end_time"]},
        {"submission_id": A100_ID, "status": loaded[-1]["projection"]["status"], "end_time": None},
        live_observations=[{
            "submission_id": A100_ID,
            "status": item["projection"]["status"],
            "request_start_ms": item["request_start_ms"],
            "http_date_ms": item["http_date_ms"],
        } for item in loaded],
    ) != H100_ID:
        raise LivenessError("symmetric_selector_did_not_choose_h100")
    policy_hash = sha256_file(POLICY)
    amendment_hash = sha256_file(AMENDMENT)
    certificate = {
        "schema_version": 3, "complete": True, "revoked": False,
        "race": "graph_only_shard0_liveness_v3_20260727", "selection_rule": "symmetric terminal ordering; otherwise terminal-valid plus two later exact authoritative live observations",
        "selection_mode": "post_hoc_outcome_free_liveness_not_original_preregistration",
        "mapping_sha256": MAPPING_SHA256, "policy_sha256": policy_hash, "amendment_sha256": amendment_hash,
        "allowed_projection_sha256": sha256_bytes(canonical(sorted(PROJECTION_KEYS))),
        "source_hashes": {"selector_sha256": sha256_file(Path(__file__)), "collector_sha256": sha256_file(COLLECTOR), "eligibility_validator_sha256": sha256_file(VALIDATOR)},
        "selected": {"submission_id": H100_ID, "accelerator": "H100", "natural_terminal": True, "terminal_end_time": h100_terminal["end_time"], "evidence": h100_attestation},
        "censored": {"submission_id": A100_ID, "accelerator": "A100", "administratively_censored_if_stopped": True, "observation_sha256": [sha256_file(path) for path in observations]},
        "outcome_values_read": False, "automatic_stop": False,
    }
    if revoked(evidence_root):
        raise LivenessError("revocation_or_quarantine_present")
    return certificate


def publish_certificate(path: Path, certificate: dict[str, Any], evidence_root: Path = EVIDENCE_ROOT) -> str:
    if certificate.get("complete") is not True or certificate.get("schema_version") != 3 or certificate.get("revoked") is not False:
        raise LivenessError("incomplete_certificate")
    digest = sha256_bytes(canonical(certificate))
    if revoked(evidence_root, digest):
        raise LivenessError("certificate_revoked")
    atomic_json(path, certificate)
    return digest


def validate_v3_certificate(path: Path, evidence_root: Path = EVIDENCE_ROOT) -> dict[str, Any]:
    """Validate a published authorization without opening the censored run."""
    certificate = strict_load(path.read_bytes())
    digest = sha256_file(path)
    expected = {"schema_version", "complete", "revoked", "race", "selection_rule", "selection_mode", "mapping_sha256", "policy_sha256", "amendment_sha256", "allowed_projection_sha256", "source_hashes", "selected", "censored", "outcome_values_read", "automatic_stop"}
    if set(certificate) != expected or certificate.get("schema_version") != 3 or certificate.get("complete") is not True or certificate.get("revoked") is not False:
        raise LivenessError("v3_certificate_schema")
    if certificate.get("mapping_sha256") != MAPPING_SHA256 or certificate.get("policy_sha256") != sha256_file(POLICY) or certificate.get("amendment_sha256") != sha256_file(AMENDMENT):
        raise LivenessError("v3_certificate_policy_or_mapping_hash")
    if certificate.get("allowed_projection_sha256") != sha256_bytes(canonical(sorted(PROJECTION_KEYS))):
        raise LivenessError("v3_certificate_projection_hash")
    sources = certificate.get("source_hashes")
    if sources != {"selector_sha256": sha256_file(Path(__file__)), "collector_sha256": sha256_file(COLLECTOR), "eligibility_validator_sha256": sha256_file(VALIDATOR)}:
        raise LivenessError("v3_certificate_source_hash")
    selected, censored = certificate.get("selected"), certificate.get("censored")
    if not isinstance(selected, dict) or not isinstance(censored, dict) or selected.get("submission_id") != H100_ID or censored.get("submission_id") != A100_ID or selected.get("natural_terminal") is not True or censored.get("administratively_censored_if_stopped") is not True:
        raise LivenessError("v3_certificate_identity_or_censoring")
    evidence = selected.get("evidence")
    validator = _validator_module()
    if (
        not isinstance(evidence, dict)
        or validator.validate_attestation(evidence, H100_ID) is not True
        or evidence != build_structural_attestation(evidence_root)
    ):
        raise LivenessError("v3_certificate_selected_evidence")
    if certificate.get("outcome_values_read") is not False or certificate.get("automatic_stop") is not False or revoked(evidence_root, digest):
        raise LivenessError("v3_certificate_revoked_or_outcome_dependent")
    return certificate


def _preflight_live(*, mapping_path: Path, endpoint: str) -> dict[str, Any]:
    mapping = _mapping(mapping_path)
    exact = endpoint_for(mapping, A100_ID, endpoint, secrets.token_urlsafe(24).replace("-", "A").replace("_", "B"))
    code, headers, raw, req = _http(exact)
    if code != 200 or _date(headers) < 1:
        raise LivenessError("preflight_authority_or_http_failure")
    return {"projection": project_response(raw, A100_ID), "raw_sha256": sha256_bytes(raw), "raw": raw.decode("utf-8", "strict"), "request_headers": req}


def actuate_stop(*, certificate_path: Path, mapping_path: Path, endpoint: str, evidence_root: Path = EVIDENCE_ROOT,
                 execute: bool = False) -> dict[str, Any]:
    """Exact A100-only stop.  Default dry-run; no list or broad stop exists here."""
    certificate = strict_load(certificate_path.read_bytes()); digest = sha256_file(certificate_path)
    if certificate.get("schema_version") != 3 or certificate.get("complete") is not True or certificate.get("selected", {}).get("submission_id") != H100_ID or certificate.get("censored", {}).get("submission_id") != A100_ID:
        raise LivenessError("certificate_not_exact_v3_authorization")
    if revoked(evidence_root, digest):
        raise LivenessError("certificate_revoked_or_quarantined")
    try:
        preflight = _preflight_live(mapping_path=mapping_path, endpoint=endpoint)
    except LivenessError as exc:
        # A malformed/mismatched exact reply is not a harmless retry: record
        # a durable quarantine so crash recovery cannot later authorize stop.
        append_revocation(evidence_root, digest, str(exc), "quarantine")
        raise
    status = preflight["projection"]["status"]
    ledger = evidence_root / "liveness_v3" / "stop_intents" / (digest + ".json")
    if status == "FAILED":
        append_revocation(evidence_root, digest, "post_certificate_failed_state", "quarantine")
        raise LivenessError("post_certificate_failed_state")
    if status in TERMINAL:
        return {"acted": False, "reason": "already_terminal", "preflight": preflight["projection"]}
    if status not in LIVE:
        append_revocation(evidence_root, digest, "preflight_identity_or_status", "quarantine")
        raise LivenessError("preflight_not_exact_live")
    intent = {"schema_version": "graph-only-exact-stop/v3", "certificate_sha256": digest, "submission_id": A100_ID, "preflight_raw_sha256": preflight["raw_sha256"], "execute": execute}
    atomic_json(ledger, intent)
    if not execute:
        return {"acted": False, "reason": "dry_run", "intent": intent}
    mapping = _mapping(mapping_path)
    exact = endpoint_for(mapping, A100_ID, endpoint, secrets.token_urlsafe(24).replace("-", "A").replace("_", "B"))
    code, headers, raw, _ = _http(exact, method="DELETE")
    if code not in {200, 202}:
        raise LivenessError("exact_stop_http_failure:" + str(code))
    atomic_json(evidence_root / "liveness_v3" / "stop_responses" / (sha256_bytes(raw) + ".json"), {"raw_utf8": raw.decode("utf-8", "strict")})
    post = _preflight_live(mapping_path=mapping_path, endpoint=endpoint)
    return {"acted": True, "submission_id": A100_ID, "stop_raw_sha256": sha256_bytes(raw), "post_stop": post["projection"]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__); sub = parser.add_subparsers(dest="command", required=True)
    cap = sub.add_parser("capture"); cap.add_argument("--mapping", type=Path, required=True); cap.add_argument("--endpoint", required=True); cap.add_argument("--evidence-root", type=Path, default=EVIDENCE_ROOT); cap.add_argument("--after-ms", type=int)
    stop = sub.add_parser("actuate-stop"); stop.add_argument("--certificate", type=Path, required=True); stop.add_argument("--mapping", type=Path, required=True); stop.add_argument("--endpoint", required=True); stop.add_argument("--evidence-root", type=Path, default=EVIDENCE_ROOT); stop.add_argument("--execute", action="store_true")
    args = parser.parse_args(argv)
    result = capture_observation(evidence_root=args.evidence_root, mapping_path=args.mapping, endpoint=args.endpoint, submission_id=A100_ID, observed_after_ms=args.after_ms) if args.command == "capture" else actuate_stop(certificate_path=args.certificate, mapping_path=args.mapping, endpoint=args.endpoint, evidence_root=args.evidence_root, execute=args.execute)
    print(json.dumps(result, sort_keys=True)); return 0


if __name__ == "__main__":
    raise SystemExit(main())
