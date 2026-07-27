#!/usr/bin/env python3
"""Outcome-blind graph-only shard-0 cross-cluster liveness protocol v4."""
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
H100_ID = "raysubmit_GraphOnlyNPH100UAT0V1"
A100_ID = "raysubmit_GraphOnlyNP0A100V3"
BLCR_MAPPING_SHA256 = "f0df1875e5012fc81d34c51c5d28791d3cd91c7bcc6c54622166bad3f11b9037"
UAT_MAPPING_SHA256 = "a9979120f0c11ba0b64905965afa9a0eef68f1dfcfc0d7142d2e2068e7f97c34"
H100_CAPTURE_SHA256 = "43923236a3b49077e3dab19884ed9e125e178008fcca64cca04ef61103923f96"
V3_REVOCATION_SHA256 = "adc7c97f7dc97493711cf59feee00585e558503f4a6d748ddc6be9aa036afb8b"
SOURCE_PROOF_SHA256 = "be4eb4360c827cfda79d41d73c5039207e775e4569db24277bdb14e6b39f860c"
AMENDMENT = EVIDENCE_ROOT / "GRAPH_ONLY_CROSS_CLUSTER_LIVENESS_V4_AMENDMENT_20260727.md"
POLICY = EVIDENCE_ROOT / "graph_only_cross_cluster_liveness_v4_policy.json"
V3_REVOCATION = EVIDENCE_ROOT / "GRAPH_ONLY_LIVENESS_V3_MAPPING_REVOCATION_20260727.md"
VALIDATOR = ROOT / "scripts/validate_graph_only_cross_cluster_liveness_v4_20260727.py"
EVIDENCE_CORE = ROOT / "scripts/rebuttal_terminal_evidence_20260727.py"
COLLECTOR = ROOT / "scripts/collect_graph_only_validity_no_premise_race_20260727.py"
FINALIZER = ROOT / "scripts/finalize_graph_only_no_premise_race_20260727.py"
RUNBOOK = EVIDENCE_ROOT / "GRAPH_ONLY_CROSS_CLUSTER_LIVENESS_V4_RUNBOOK_20260727.md"
CAPTURE_ERRATUM = EVIDENCE_ROOT / "GRAPH_ONLY_CROSS_CLUSTER_LIVENESS_V4_CAPTURE_ERRATUM_20260727.md"
PROJECTED_FIELDS = ("submission_id", "status", "start_time", "end_time", "driver_exit_code", "metadata")
NO_CACHE_HEADERS = {
    "Cache-Control": "no-cache, no-store, max-age=0",
    "Pragma": "no-cache",
    "Accept": "application/json",
}
KNOWN_STATUSES = {"PENDING", "RUNNING", "SUCCEEDED", "FAILED", "STOPPED"}
SHA_RE = re.compile(r"^[0-9a-f]{64}$")


class ProtocolError(ValueError):
    pass


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def canonical(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def canonical_hash(value: Any) -> str:
    return sha256_bytes(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode())


def strict_load(raw: bytes) -> dict[str, Any]:
    def bad(value: str) -> None:
        raise ProtocolError("nonstandard_json:" + value)
    def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ProtocolError("duplicate_json_key:" + key)
            result[key] = value
        return result
    value = json.loads(raw, parse_constant=bad, object_pairs_hook=unique)
    if not isinstance(value, dict):
        raise ProtocolError("json_not_object")
    return value


def _sha(value: Any, label: str) -> str:
    if not isinstance(value, str) or not SHA_RE.fullmatch(value):
        raise ProtocolError(label + "_not_sha256")
    return value


def _fsync_dir(path: Path) -> None:
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def atomic_json(path: Path, value: dict[str, Any], *, require_absent: bool = False) -> str:
    payload = canonical(value)
    digest = sha256_bytes(payload)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if require_absent:
            raise ProtocolError("publication_target_already_exists:" + str(path))
        if not path.is_file() or path.is_symlink() or path.read_bytes() != payload:
            raise ProtocolError("refusing_nonidentical_overwrite:" + str(path))
        return digest
    fd, raw_temp = tempfile.mkstemp(prefix="." + path.name + ".", suffix=".tmp", dir=path.parent)
    temp = Path(raw_temp)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
        _fsync_dir(path.parent)
        if not path.is_file() or path.is_symlink() or path.read_bytes() != payload or sha256_file(path) != digest:
            raise ProtocolError("atomic_readback_failure:" + str(path))
        return digest
    finally:
        temp.unlink(missing_ok=True)


def _plain(path: Path, label: str) -> bytes:
    if not path.is_file() or path.is_symlink():
        raise ProtocolError(label + "_not_plain_file")
    return path.read_bytes()


def _object(path: Path, label: str) -> tuple[bytes, dict[str, Any]]:
    raw = _plain(path, label)
    return raw, strict_load(raw)


def _mapping(path: Path, expected_hash: str) -> dict[str, Any]:
    raw, value = _object(path, "mapping")
    if sha256_bytes(raw) != expected_hash or path.stem != expected_hash:
        raise ProtocolError("mapping_content_address_mismatch")
    head = value.get("head_target")
    if not isinstance(head, dict) or not isinstance(head.get("uid"), str) or not head["uid"]:
        raise ProtocolError("mapping_head_identity")
    if type(value.get("local_dashboard_port")) is not int:
        raise ProtocolError("mapping_local_port")
    return value


def _validator_module() -> Any:
    spec = importlib.util.spec_from_file_location("graph_v4_integrity_validator", VALIDATOR)
    if spec is None or spec.loader is None:
        raise ProtocolError("validator_load_failure")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _source_hashes() -> dict[str, str]:
    return {
        "protocol_sha256": sha256_file(Path(__file__)),
        "validator_sha256": sha256_file(VALIDATOR),
        "evidence_core_sha256": sha256_file(EVIDENCE_CORE),
        "collector_sha256": sha256_file(COLLECTOR),
        "finalizer_sha256": sha256_file(FINALIZER),
    }


def _fixed_hashes() -> dict[str, str]:
    if sha256_file(V3_REVOCATION) != V3_REVOCATION_SHA256:
        raise ProtocolError("v3_revocation_hash_mismatch")
    return {
        "policy_sha256": sha256_file(POLICY),
        "amendment_sha256": sha256_file(AMENDMENT),
        "v3_revocation_sha256": V3_REVOCATION_SHA256,
        "projection_allowlist_sha256": sha256_bytes(canonical(list(PROJECTED_FIELDS))),
        "runbook_sha256": sha256_file(RUNBOOK),
        "capture_erratum_sha256": sha256_file(CAPTURE_ERRATUM),
    }


def build_structural_attestation(evidence_root: Path = EVIDENCE_ROOT) -> dict[str, Any]:
    """Derive eligibility without decoding any candidate result value."""
    admission_name = sha256_bytes(H100_ID.encode()) + ".json"
    terminal_raw, terminal = _object(evidence_root / "admissions" / admission_name, "h100_terminal_admission")
    if (
        set(terminal) != {
            "schema_version", "mapping_sha256", "submission_id", "raw_sha256",
            "projected_terminal", "capture_sha256",
        }
        or terminal.get("schema_version") != "terminal-admission/v1"
        or terminal.get("mapping_sha256") != BLCR_MAPPING_SHA256
        or terminal.get("submission_id") != H100_ID
        or terminal.get("capture_sha256") != H100_CAPTURE_SHA256
    ):
        raise ProtocolError("h100_terminal_admission_binding")
    projected = terminal.get("projected_terminal")
    contract_raw, contract = _object(evidence_root / "contracts" / (H100_ID + ".metadata.json"), "h100_contract")
    if (
        not isinstance(projected, dict)
        or set(projected) != {
            "schema_version", "submission_id", "status", "native_driver_exit",
            "start_time_ms", "end_time_ms", "selected_metadata",
        }
        or projected.get("schema_version") != "terminal-projection/v1"
        or projected.get("submission_id") != H100_ID
        or projected.get("status") != "SUCCEEDED"
        or projected.get("native_driver_exit") != 0
        or projected.get("selected_metadata") != contract
        or type(projected.get("start_time_ms")) is not int
        or type(projected.get("end_time_ms")) is not int
        or projected["end_time_ms"] < projected["start_time_ms"]
    ):
        raise ProtocolError("h100_terminal_projection")
    capture_raw, capture = _object(evidence_root / "captures" / (H100_CAPTURE_SHA256 + ".json"), "h100_capture")
    if sha256_bytes(capture_raw) != H100_CAPTURE_SHA256:
        raise ProtocolError("h100_capture_content_address")
    if (
        capture.get("schema_version") != "terminal-capture/v1"
        or capture.get("mapping_sha256") != BLCR_MAPPING_SHA256
        or capture.get("submission_id") != H100_ID
        or capture.get("projected_terminal") != projected
        or capture.get("response_sha256") != terminal.get("raw_sha256")
        or capture.get("capture_utc") != "2026-07-27T05:44:58.607698Z"
    ):
        raise ProtocolError("h100_capture_binding")
    raw_terminal = _plain(evidence_root / "raw" / (terminal["raw_sha256"] + ".json"), "h100_raw_terminal")
    if sha256_bytes(raw_terminal) != terminal["raw_sha256"] or capture.get("response_length") != len(raw_terminal):
        raise ProtocolError("h100_raw_terminal_content_address")
    tar_raw, tar = _object(evidence_root / "tar_admissions" / admission_name, "h100_tar_admission")
    if (
        set(tar) != {
            "schema_version", "mapping_sha256", "submission_id",
            "terminal_capture_sha256", "source", "tar_sha256", "manifest",
            "manifest_root_sha256",
        }
        or tar.get("schema_version") != "terminal-tar-admission/v1"
        or tar.get("mapping_sha256") != BLCR_MAPPING_SHA256
        or tar.get("submission_id") != H100_ID
        or tar.get("terminal_capture_sha256") != H100_CAPTURE_SHA256
    ):
        raise ProtocolError("h100_tar_admission_binding")
    source = tar.get("source")
    if not isinstance(source, dict) or source.get("command_identity") != "sha256:" + SOURCE_PROOF_SHA256:
        raise ProtocolError("h100_source_identity")
    proof_raw, proof = _object(evidence_root / "source_proofs" / (SOURCE_PROOF_SHA256 + ".json"), "h100_source_proof")
    if sha256_bytes(proof_raw) != SOURCE_PROOF_SHA256:
        raise ProtocolError("h100_source_proof_content_address")
    if (
        proof.get("submission_id") != H100_ID
        or proof.get("mapping_sha256") != BLCR_MAPPING_SHA256
        or proof.get("terminal_capture_sha256") != H100_CAPTURE_SHA256
        or proof.get("staged_tar_sha256") != tar.get("tar_sha256")
        or proof.get("manifest_root_sha256") != tar.get("manifest_root_sha256")
    ):
        raise ProtocolError("h100_source_proof_binding")
    raw_tar = _plain(evidence_root / "raw_tar" / (tar["tar_sha256"] + ".tar"), "h100_raw_tar")
    if sha256_bytes(raw_tar) != tar["tar_sha256"]:
        raise ProtocolError("h100_raw_tar_content_address")
    manifest = tar.get("manifest")
    if not isinstance(manifest, list) or not manifest or canonical_hash(manifest) != tar.get("manifest_root_sha256"):
        raise ProtocolError("h100_manifest_root")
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
            raise ProtocolError("h100_manifest_member")
        relative = member["path"][len("candidate/"):]
        if not relative or any(part in {"", ".", ".."} for part in relative.split("/")):
            raise ProtocolError("h100_manifest_path")
        if relative in artifacts:
            raise ProtocolError("h100_manifest_duplicate")
        artifacts[relative] = _sha(member.get("sha256"), "h100_member")
    if not {"frozen_manifest.json", "run_config.json", "outcomes.json", "summary.json"}.issubset(artifacts):
        raise ProtocolError("h100_manifest_required_files")
    attestation = {
        "schema_version": "graph-only-structural-eligibility/v4",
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
        "terminal_capture_sha256": H100_CAPTURE_SHA256,
        "raw_terminal_sha256": terminal["raw_sha256"],
        "tar_admission_sha256": sha256_bytes(tar_raw),
        "raw_tar_sha256": tar["tar_sha256"],
        "tar_manifest_root_sha256": tar["manifest_root_sha256"],
        "artifact_tree_sha256": canonical_hash(artifacts),
        "contract_sha256": sha256_bytes(contract_raw),
        "source_proof_sha256": SOURCE_PROOF_SHA256,
        "producer_sha256": sha256_file(Path(__file__)),
        "validator_sha256": sha256_file(VALIDATOR),
    }
    if _validator_module().validate_attestation(attestation, H100_ID) is not True:
        raise ProtocolError("h100_structural_validator_rejected")
    return attestation


def _publish_ca(root: Path, category: str, value: dict[str, Any]) -> tuple[str, Path]:
    digest = sha256_bytes(canonical(value))
    path = root / "liveness_v4" / category / (digest + ".json")
    atomic_json(path, value)
    if sha256_file(path) != digest:
        raise ProtocolError("content_address_readback_failure")
    return digest, path


def publish_observation_intent(
    *, evidence_root: Path = EVIDENCE_ROOT, uat_mapping_path: Path,
    alias_path: Path | None = None,
) -> dict[str, Any]:
    h100_mapping = _mapping(evidence_root / "mappings" / (BLCR_MAPPING_SHA256 + ".json"), BLCR_MAPPING_SHA256)
    uat_mapping = _mapping(uat_mapping_path, UAT_MAPPING_SHA256)
    if h100_mapping["head_target"]["uid"] == uat_mapping["head_target"]["uid"]:
        raise ProtocolError("dual_mapping_heads_not_distinct")
    attestation = build_structural_attestation(evidence_root)
    intent = {
        "schema_version": "graph-only-selection-observation-intent/v4",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "created_wall_ms": int(time.time() * 1000),
        "created_monotonic_ns": time.monotonic_ns(),
        "h100": {
            "submission_id": H100_ID,
            "mapping_sha256": BLCR_MAPPING_SHA256,
            "head_uid": h100_mapping["head_target"]["uid"],
            "terminal_capture_sha256": H100_CAPTURE_SHA256,
            "structural_attestation": attestation,
            "structural_attestation_sha256": sha256_bytes(canonical(attestation)),
        },
        "a100": {
            "submission_id": A100_ID,
            "mapping_sha256": UAT_MAPPING_SHA256,
            "head_uid": uat_mapping["head_target"]["uid"],
            "endpoint_path": "/api/jobs/" + A100_ID,
        },
        "fixed_hashes": _fixed_hashes(),
        "source_hashes": _source_hashes(),
        "outcome_values_read": False,
    }
    digest, path = _publish_ca(evidence_root, "intents", intent)
    if alias_path is not None:
        atomic_json(alias_path, intent, require_absent=True)
    return {"intent_sha256": digest, "intent_path": str(path)}


def validate_intent(path: Path, evidence_root: Path = EVIDENCE_ROOT) -> tuple[str, dict[str, Any]]:
    raw, intent = _object(path, "selection_intent")
    digest = sha256_bytes(raw)
    if path.name != digest + ".json":
        raise ProtocolError("intent_not_content_addressed")
    if (
        intent.get("schema_version") != "graph-only-selection-observation-intent/v4"
        or intent.get("fixed_hashes") != _fixed_hashes()
        or intent.get("source_hashes") != _source_hashes()
        or intent.get("outcome_values_read") is not False
    ):
        raise ProtocolError("intent_current_binding")
    h100, a100 = intent.get("h100"), intent.get("a100")
    derived = build_structural_attestation(evidence_root)
    h100_mapping = _mapping(
        evidence_root / "mappings" / (BLCR_MAPPING_SHA256 + ".json"),
        BLCR_MAPPING_SHA256,
    )
    a100_mapping = _mapping(
        evidence_root / "mappings" / (UAT_MAPPING_SHA256 + ".json"),
        UAT_MAPPING_SHA256,
    )
    if (
        not isinstance(h100, dict)
        or not isinstance(a100, dict)
        or h100.get("mapping_sha256") != BLCR_MAPPING_SHA256
        or h100.get("terminal_capture_sha256") != H100_CAPTURE_SHA256
        or h100.get("structural_attestation") != derived
        or h100.get("structural_attestation_sha256") != sha256_bytes(canonical(derived))
        or a100.get("mapping_sha256") != UAT_MAPPING_SHA256
        or a100.get("submission_id") != A100_ID
        or a100.get("endpoint_path") != "/api/jobs/" + A100_ID
        or h100.get("head_uid") == a100.get("head_uid")
        or h100.get("head_uid") != h100_mapping["head_target"]["uid"]
        or a100.get("head_uid") != a100_mapping["head_target"]["uid"]
    ):
        raise ProtocolError("intent_dual_mapping_or_structural_binding")
    return digest, intent


def detail_url(mapping: dict[str, Any], endpoint: str, nonce: str) -> str:
    parsed = urllib.parse.urlsplit(endpoint)
    if (
        parsed.scheme not in {"http", "https"}
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}
        or parsed.port != mapping["local_dashboard_port"]
        or parsed.path != "/api/jobs/" + A100_ID
        or not re.fullmatch(r"[A-Za-z0-9_-]{16,128}", nonce)
    ):
        raise ProtocolError("endpoint_not_exact_frozen_a100")
    return endpoint + "?nonce=" + urllib.parse.quote(nonce, safe="")


def stop_url(mapping: dict[str, Any], endpoint: str) -> str:
    parsed = urllib.parse.urlsplit(endpoint)
    detail_url(mapping, endpoint, "A" * 16)
    return urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, "/api/jobs/" + A100_ID + "/stop", "", ""))


def _http(url: str, method: str = "GET") -> tuple[int, dict[str, str], bytes, dict[str, str]]:
    request = urllib.request.Request(url, method=method, headers=NO_CACHE_HEADERS)
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.status, dict(response.headers.items()), response.read(), dict(NO_CACHE_HEADERS)
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers.items()), exc.read(), dict(NO_CACHE_HEADERS)


def _server_date(headers: dict[str, str]) -> int:
    raw = next((value for key, value in headers.items() if key.lower() == "date"), None)
    if not raw:
        raise ProtocolError("http_date_missing")
    try:
        value = parsedate_to_datetime(raw)
    except (TypeError, ValueError) as exc:
        raise ProtocolError("http_date_invalid") from exc
    if value.tzinfo is None:
        raise ProtocolError("http_date_timezone_missing")
    return int(value.timestamp() * 1000)


def project_job(raw: bytes, expected_metadata: dict[str, Any]) -> dict[str, Any]:
    value = strict_load(raw)
    required = {"submission_id", "status", "start_time", "end_time", "metadata"}
    if not required.issubset(value):
        raise ProtocolError("ray_projection_field_missing")
    if value.get("submission_id") != A100_ID or value.get("status") not in KNOWN_STATUSES:
        raise ProtocolError("ray_identity_or_status")
    if type(value.get("start_time")) is not int or value["start_time"] < 1_000_000_000_000:
        raise ProtocolError("ray_start_time")
    end = value.get("end_time")
    if end is not None and (type(end) is not int or end < value["start_time"]):
        raise ProtocolError("ray_end_time")
    driver_exit = value.get("driver_exit_code")
    if driver_exit is not None and type(driver_exit) is not int:
        raise ProtocolError("ray_driver_exit")
    metadata = value.get("metadata")
    if (
        not isinstance(metadata, dict)
        or any(metadata.get(key) != expected for key, expected in expected_metadata.items())
    ):
        raise ProtocolError("ray_metadata_identity")
    return {
        "submission_id": A100_ID,
        "status": value["status"],
        "start_time": value["start_time"],
        "end_time": end,
        "driver_exit_code": driver_exit,
        "metadata": expected_metadata,
    }


def _raw_record(evidence_root: Path, category: str, raw: bytes) -> tuple[str, Path]:
    value = {"raw_utf8": raw.decode("utf-8", "strict"), "raw_sha256": sha256_bytes(raw), "raw_length": len(raw)}
    return _publish_ca(evidence_root, category, value)


def capture_live_observation(
    *, evidence_root: Path = EVIDENCE_ROOT, intent_path: Path,
    uat_mapping_path: Path, endpoint: str, ordinal: int,
    parent_path: Path | None = None, nonce: str | None = None,
    alias_path: Path | None = None,
) -> dict[str, Any]:
    intent_sha, intent = validate_intent(intent_path, evidence_root)
    if ordinal not in {1, 2} or (ordinal == 1) != (parent_path is None):
        raise ProtocolError("capture_ordinal_parent_contract")
    parent_sha: str | None = None
    if parent_path is not None:
        parent_sha, parent = validate_observation(parent_path, evidence_root)
        if parent.get("ordinal") != 1 or parent.get("intent_sha256") != intent_sha or parent.get("parent_sha256") is not None:
            raise ProtocolError("get2_parent_not_get1")
    mapping = _mapping(uat_mapping_path, UAT_MAPPING_SHA256)
    if mapping["head_target"]["uid"] != intent["a100"]["head_uid"]:
        raise ProtocolError("capture_uat_head_drift")
    nonce = nonce or secrets.token_urlsafe(24).replace("-", "A").replace("_", "B")
    exact = detail_url(mapping, endpoint, nonce)
    start_wall = int(time.time() * 1000)
    start_mono = time.monotonic_ns()
    code, headers, raw, request_headers = _http(exact, "GET")
    end_mono = time.monotonic_ns()
    end_wall = int(time.time() * 1000)
    raw_record_sha, _ = _raw_record(evidence_root, "raw_live", raw)
    if code != 200:
        raise ProtocolError("exact_live_http_status:" + str(code))
    date_ms = _server_date(headers)
    if abs(date_ms - ((start_wall + end_wall) // 2)) > 300_000:
        raise ProtocolError("http_date_outside_five_minutes")
    contract = strict_load(_plain(evidence_root / "contracts" / (A100_ID + ".metadata.json"), "a100_contract"))
    projection = project_job(raw, contract)
    if projection["status"] != "RUNNING" or projection["end_time"] is not None or projection["driver_exit_code"] is not None:
        raise ProtocolError("a100_not_exactly_running")
    observation = {
        "schema_version": "graph-only-live-observation/v4",
        "ordinal": ordinal,
        "intent_sha256": intent_sha,
        "parent_sha256": parent_sha,
        "parent_durable_readback": parent_sha,
        "mapping_sha256": UAT_MAPPING_SHA256,
        "head_uid": mapping["head_target"]["uid"],
        "endpoint_path": "/api/jobs/" + A100_ID,
        "nonce": nonce,
        "request_headers": request_headers,
        "response_headers": {key.lower(): value for key, value in headers.items()},
        "server_date_ms": date_ms,
        "request_start_wall_ms": start_wall,
        "request_end_wall_ms": end_wall,
        "request_start_monotonic_ns": start_mono,
        "request_end_monotonic_ns": end_mono,
        "raw_sha256": sha256_bytes(raw),
        "raw_record_sha256": raw_record_sha,
        "projection": projection,
        "clocks_used_for_ordering": False,
    }
    digest, path = _publish_ca(evidence_root, "observations", observation)
    if alias_path is not None:
        atomic_json(alias_path, observation, require_absent=True)
    return {"observation_sha256": digest, "observation_path": str(path)}


def validate_observation(path: Path, evidence_root: Path = EVIDENCE_ROOT) -> tuple[str, dict[str, Any]]:
    raw, value = _object(path, "live_observation")
    digest = sha256_bytes(raw)
    if path.name != digest + ".json" or value.get("schema_version") != "graph-only-live-observation/v4":
        raise ProtocolError("observation_not_content_addressed_v4")
    if (
        value.get("mapping_sha256") != UAT_MAPPING_SHA256
        or value.get("endpoint_path") != "/api/jobs/" + A100_ID
        or value.get("request_headers") != NO_CACHE_HEADERS
        or value.get("clocks_used_for_ordering") is not False
        or value.get("projection", {}).get("status") != "RUNNING"
        or value.get("projection", {}).get("submission_id") != A100_ID
        or value.get("projection", {}).get("end_time") is not None
        or value.get("projection", {}).get("driver_exit_code") is not None
    ):
        raise ProtocolError("observation_fixed_projection")
    for key in ("request_start_wall_ms", "request_end_wall_ms", "request_start_monotonic_ns", "request_end_monotonic_ns", "server_date_ms"):
        if type(value.get(key)) is not int:
            raise ProtocolError("observation_clock_shape")
    if value["request_end_wall_ms"] < value["request_start_wall_ms"] or value["request_end_monotonic_ns"] < value["request_start_monotonic_ns"]:
        raise ProtocolError("observation_interval")
    if abs(value["server_date_ms"] - ((value["request_start_wall_ms"] + value["request_end_wall_ms"]) // 2)) > 300_000:
        raise ProtocolError("observation_date_corroboration")
    if _server_date(value.get("response_headers", {})) != value["server_date_ms"]:
        raise ProtocolError("observation_date_header")
    raw_record_path = evidence_root / "liveness_v4" / "raw_live" / (value["raw_record_sha256"] + ".json")
    raw_record_raw, raw_record = _object(raw_record_path, "raw_live_record")
    if sha256_bytes(raw_record_raw) != value["raw_record_sha256"]:
        raise ProtocolError("raw_live_record_content_address")
    raw_job = raw_record.get("raw_utf8")
    if not isinstance(raw_job, str) or sha256_bytes(raw_job.encode()) != value.get("raw_sha256"):
        raise ProtocolError("raw_live_hash")
    contract = strict_load(_plain(evidence_root / "contracts" / (A100_ID + ".metadata.json"), "a100_contract"))
    if project_job(raw_job.encode(), contract) != value["projection"]:
        raise ProtocolError("raw_live_projection")
    return digest, value


def publish_certificate(
    *, evidence_root: Path = EVIDENCE_ROOT, intent_path: Path,
    get1_path: Path, get2_path: Path, certificate_path: Path,
) -> dict[str, Any]:
    intent_sha, intent = validate_intent(intent_path, evidence_root)
    get1_sha, get1 = validate_observation(get1_path, evidence_root)
    get2_sha, get2 = validate_observation(get2_path, evidence_root)
    if (
        get1.get("ordinal") != 1
        or get1.get("intent_sha256") != intent_sha
        or get1.get("parent_sha256") is not None
        or get2.get("ordinal") != 2
        or get2.get("intent_sha256") != intent_sha
        or get2.get("parent_sha256") != get1_sha
        or get2.get("parent_durable_readback") != get1_sha
        or get1.get("nonce") == get2.get("nonce")
        or get1.get("head_uid") != get2.get("head_uid")
    ):
        raise ProtocolError("broken_or_replayed_observation_chain")
    certificate = {
        "schema_version": 4,
        "complete": True,
        "revoked": False,
        "race": "graph_only_shard0_cross_cluster_liveness_v4_20260727",
        "selection_rule": "durable H100 capture before intent before exact RUNNING GET1 before durable GET1 before exact RUNNING GET2",
        "cross_cluster_clock_comparison": False,
        "outcome_values_read": False,
        "fallback_candidate": False,
        "selected": {
            "submission_id": H100_ID,
            "accelerator": "H100",
            "mapping_sha256": BLCR_MAPPING_SHA256,
            "terminal_capture_sha256": H100_CAPTURE_SHA256,
            "natural_terminal": True,
            "evidence": intent["h100"]["structural_attestation"],
        },
        "censored": {
            "submission_id": A100_ID,
            "accelerator": "A100",
            "mapping_sha256": UAT_MAPPING_SHA256,
            "administratively_censored_if_stopped": True,
        },
        "chain": {
            "intent_sha256": intent_sha,
            "get1_sha256": get1_sha,
            "get2_sha256": get2_sha,
        },
        "fixed_hashes": _fixed_hashes(),
        "source_hashes": _source_hashes(),
        "automatic_stop": False,
    }
    digest = atomic_json(certificate_path, certificate, require_absent=True)
    ca_digest, ca_path = _publish_ca(evidence_root, "certificates", certificate)
    if digest != ca_digest or sha256_file(certificate_path) != digest:
        raise ProtocolError("certificate_atomic_readback")
    return {"certificate_sha256": digest, "certificate_path": str(certificate_path), "content_addressed_path": str(ca_path)}


def _revoked(evidence_root: Path, digest: str) -> bool:
    path = evidence_root / "liveness_v4" / "revocations.jsonl"
    if not path.exists():
        return False
    for line in _plain(path, "v4_revocations").splitlines():
        value = strict_load(line)
        if value.get("certificate_sha256") == digest:
            return True
    return False


def validate_certificate(path: Path, evidence_root: Path = EVIDENCE_ROOT) -> tuple[str, dict[str, Any]]:
    raw, value = _object(path, "v4_certificate")
    digest = sha256_bytes(raw)
    if (
        value.get("schema_version") != 4
        or value.get("complete") is not True
        or value.get("revoked") is not False
        or value.get("fixed_hashes") != _fixed_hashes()
        or value.get("source_hashes") != _source_hashes()
        or value.get("cross_cluster_clock_comparison") is not False
        or value.get("outcome_values_read") is not False
        or value.get("fallback_candidate") is not False
        or value.get("automatic_stop") is not False
        or value.get("selected", {}).get("submission_id") != H100_ID
        or value.get("selected", {}).get("mapping_sha256") != BLCR_MAPPING_SHA256
        or value.get("censored", {}).get("submission_id") != A100_ID
        or value.get("censored", {}).get("mapping_sha256") != UAT_MAPPING_SHA256
        or _revoked(evidence_root, digest)
    ):
        raise ProtocolError("certificate_not_current_complete_unrevoked_v4")
    attestation = build_structural_attestation(evidence_root)
    if value["selected"].get("evidence") != attestation:
        raise ProtocolError("certificate_structural_evidence_drift")
    chain = value.get("chain")
    if not isinstance(chain, dict) or set(chain) != {"intent_sha256", "get1_sha256", "get2_sha256"}:
        raise ProtocolError("certificate_chain_shape")
    intent_path = evidence_root / "liveness_v4" / "intents" / (chain["intent_sha256"] + ".json")
    get1_path = evidence_root / "liveness_v4" / "observations" / (chain["get1_sha256"] + ".json")
    get2_path = evidence_root / "liveness_v4" / "observations" / (chain["get2_sha256"] + ".json")
    intent_sha, _ = validate_intent(intent_path, evidence_root)
    get1_sha, get1 = validate_observation(get1_path, evidence_root)
    get2_sha, get2 = validate_observation(get2_path, evidence_root)
    if (
        intent_sha != chain["intent_sha256"]
        or get1_sha != chain["get1_sha256"]
        or get2_sha != chain["get2_sha256"]
        or get1.get("ordinal") != 1
        or get2.get("ordinal") != 2
        or get1.get("intent_sha256") != intent_sha
        or get2.get("intent_sha256") != intent_sha
        or get2.get("parent_sha256") != get1_sha
        or get2.get("parent_durable_readback") != get1_sha
    ):
        raise ProtocolError("certificate_chain_invalid")
    return digest, value


def _persist_http_raw(evidence_root: Path, category: str, raw: bytes) -> tuple[str, Path]:
    return _raw_record(evidence_root, category, raw)


def _preflight(
    *, evidence_root: Path, mapping: dict[str, Any], endpoint: str,
    category: str,
) -> dict[str, Any]:
    nonce = secrets.token_urlsafe(24).replace("-", "A").replace("_", "B")
    exact = detail_url(mapping, endpoint, nonce)
    code, headers, raw, request_headers = _http(exact, "GET")
    raw_record_sha, raw_path = _persist_http_raw(evidence_root, category, raw)
    if code != 200 or _server_date(headers) < 1:
        raise ProtocolError("exact_preflight_http_failure")
    contract = strict_load(_plain(evidence_root / "contracts" / (A100_ID + ".metadata.json"), "a100_contract"))
    projection = project_job(raw, contract)
    record = {
        "schema_version": "graph-only-exact-preflight/v4",
        "mapping_sha256": UAT_MAPPING_SHA256,
        "submission_id": A100_ID,
        "endpoint_path": "/api/jobs/" + A100_ID,
        "nonce": nonce,
        "request_headers": request_headers,
        "response_headers": {key.lower(): value for key, value in headers.items()},
        "raw_sha256": sha256_bytes(raw),
        "raw_record_sha256": raw_record_sha,
        "raw_record_path": str(raw_path),
        "projection": projection,
    }
    record_sha, record_path = _publish_ca(evidence_root, category + "_records", record)
    return {"record_sha256": record_sha, "record_path": str(record_path), "projection": projection}


def actuate_stop(
    *, certificate_path: Path, uat_mapping_path: Path, endpoint: str,
    evidence_root: Path = EVIDENCE_ROOT, execute: bool = False,
) -> dict[str, Any]:
    certificate_sha, _ = validate_certificate(certificate_path, evidence_root)
    mapping = _mapping(uat_mapping_path, UAT_MAPPING_SHA256)
    preflight = _preflight(evidence_root=evidence_root, mapping=mapping, endpoint=endpoint, category="preflight")
    if preflight["projection"]["status"] != "RUNNING" or preflight["projection"]["end_time"] is not None or preflight["projection"]["driver_exit_code"] is not None:
        return {"acted": False, "reason": "exact_preflight_not_running", "preflight": preflight}
    if not execute:
        return {"acted": False, "reason": "dry_run", "preflight": preflight}
    intent = {
        "schema_version": "graph-only-exact-stop-intent/v4",
        "certificate_sha256": certificate_sha,
        "mapping_sha256": UAT_MAPPING_SHA256,
        "submission_id": A100_ID,
        "method": "POST",
        "path": "/api/jobs/" + A100_ID + "/stop",
    }
    intent_path = evidence_root / "liveness_v4" / "stop_intents" / (certificate_sha + ".json")
    atomic_json(intent_path, intent)
    exact_stop = stop_url(mapping, endpoint)
    code, headers, raw, request_headers = _http(exact_stop, "POST")
    stop_raw_sha, stop_raw_path = _persist_http_raw(evidence_root, "stop_raw", raw)
    stop_record = {
        "schema_version": "graph-only-exact-stop-response/v4",
        "certificate_sha256": certificate_sha,
        "mapping_sha256": UAT_MAPPING_SHA256,
        "submission_id": A100_ID,
        "method": "POST",
        "path": "/api/jobs/" + A100_ID + "/stop",
        "http_status": code,
        "request_headers": request_headers,
        "response_headers": {key.lower(): value for key, value in headers.items()},
        "raw_record_sha256": stop_raw_sha,
        "raw_record_path": str(stop_raw_path),
    }
    stop_record_sha, stop_record_path = _publish_ca(evidence_root, "stop_responses", stop_record)
    if code not in {200, 202}:
        raise ProtocolError("exact_stop_http_failure:" + str(code))
    post = _preflight(evidence_root=evidence_root, mapping=mapping, endpoint=endpoint, category="post_stop")
    return {
        "acted": True,
        "submission_id": A100_ID,
        "stop_response_sha256": stop_record_sha,
        "stop_response_path": str(stop_record_path),
        "preflight": preflight,
        "post_stop": post,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    intent = sub.add_parser("publish-intent")
    intent.add_argument("--evidence-root", type=Path, default=EVIDENCE_ROOT)
    intent.add_argument("--uat-mapping", type=Path, required=True)
    intent.add_argument("--alias", type=Path)
    capture = sub.add_parser("capture-live")
    capture.add_argument("--evidence-root", type=Path, default=EVIDENCE_ROOT)
    capture.add_argument("--intent", type=Path, required=True)
    capture.add_argument("--uat-mapping", type=Path, required=True)
    capture.add_argument("--endpoint", required=True)
    capture.add_argument("--ordinal", type=int, choices=(1, 2), required=True)
    capture.add_argument("--parent", type=Path)
    capture.add_argument("--alias", type=Path)
    select = sub.add_parser("publish-certificate")
    select.add_argument("--evidence-root", type=Path, default=EVIDENCE_ROOT)
    select.add_argument("--intent", type=Path, required=True)
    select.add_argument("--get1", type=Path, required=True)
    select.add_argument("--get2", type=Path, required=True)
    select.add_argument("--certificate", type=Path, required=True)
    validate = sub.add_parser("validate-certificate")
    validate.add_argument("--evidence-root", type=Path, default=EVIDENCE_ROOT)
    validate.add_argument("--certificate", type=Path, required=True)
    stop = sub.add_parser("actuate-stop")
    stop.add_argument("--evidence-root", type=Path, default=EVIDENCE_ROOT)
    stop.add_argument("--certificate", type=Path, required=True)
    stop.add_argument("--uat-mapping", type=Path, required=True)
    stop.add_argument("--endpoint", required=True)
    stop.add_argument("--execute", action="store_true")
    args = parser.parse_args(argv)
    if args.command == "publish-intent":
        result = publish_observation_intent(evidence_root=args.evidence_root, uat_mapping_path=args.uat_mapping, alias_path=args.alias)
    elif args.command == "capture-live":
        result = capture_live_observation(evidence_root=args.evidence_root, intent_path=args.intent, uat_mapping_path=args.uat_mapping, endpoint=args.endpoint, ordinal=args.ordinal, parent_path=args.parent, alias_path=args.alias)
    elif args.command == "publish-certificate":
        result = publish_certificate(evidence_root=args.evidence_root, intent_path=args.intent, get1_path=args.get1, get2_path=args.get2, certificate_path=args.certificate)
    elif args.command == "validate-certificate":
        digest, _ = validate_certificate(args.certificate, args.evidence_root)
        result = {"valid": True, "certificate_sha256": digest}
    else:
        result = actuate_stop(certificate_path=args.certificate, uat_mapping_path=args.uat_mapping, endpoint=args.endpoint, evidence_root=args.evidence_root, execute=args.execute)
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
