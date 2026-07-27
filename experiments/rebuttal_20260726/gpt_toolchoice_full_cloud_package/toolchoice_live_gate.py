"""在 full runner 前严格验证 ToolChoice qualification 工件。"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Mapping

from toolchoice_freeze import CONCURRENCY, MODELS, canonical_json_bytes, validate_calibration_items, verify_freeze
from toolchoice_qualification import (
    AUDIT_CONFIG_KEYS,
    CATEGORIES,
    PER_CATEGORY,
    QUALIFICATION_REQUESTS,
    RECORD_KEYS,
    _lock_sha256_valid,
    _requests,
    _runtime_dependencies_valid,
)
from toolchoice_runner import LIVE_BASE_URL_HOST, LIVE_HTTPX_SDK, LIVE_OPENAI_SDK


class LiveGateError(RuntimeError):
    pass


def _read(path: Path) -> Mapping[str, object]:
    try:
        raw = path.read_bytes()
        value = json.loads(raw)
    except (OSError, json.JSONDecodeError) as error:
        raise LiveGateError(f"stage=live_gate: 无法读取 {path}") from error
    try:
        canonical = canonical_json_bytes(value)
    except ValueError as error:
        raise LiveGateError("stage=live_gate: artifact 含 NaN") from error
    if not isinstance(value, Mapping) or raw != canonical:
        raise LiveGateError("stage=live_gate: artifact 非 canonical 或非对象")
    return value


def _finite_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


def _record_valid(record: Mapping[str, object], calibration_ids: set[str]) -> bool:
    if set(record) != RECORD_KEYS or record.get("audit_complete") is not True:
        return False
    category, calibration_id, logical, request_sha256 = record.get("category"), record.get("calibration_id"), record.get("logical_request_id"), record.get("request_sha256")
    if category not in CATEGORIES or not isinstance(calibration_id, str) or calibration_id not in calibration_ids or not isinstance(logical, str) or not logical or not isinstance(request_sha256, str) or len(request_sha256) != 64:
        return False
    timestamps, envelope = record.get("timestamps"), record.get("envelope")
    if not isinstance(timestamps, Mapping) or set(timestamps) != {"started_at", "ended_at"} or not all(_finite_number(timestamps.get(key)) for key in timestamps) or float(timestamps["ended_at"]) < float(timestamps["started_at"]):
        return False
    if not _finite_number(record.get("latency_ms")) or float(record["latency_ms"]) < 0:
        return False
    if not isinstance(envelope, Mapping) or set(envelope) != {"model", "status", "object", "response_id", "usage"}:
        return False
    response_id, usage = envelope.get("response_id"), envelope.get("usage")
    if not isinstance(response_id, str) or not response_id or (usage is not None and not isinstance(usage, Mapping)):
        return False
    if record.get("classification") == "success" and not isinstance(usage, Mapping):
        return False
    protocol_valid = record.get("task_protocol_valid")
    return protocol_valid is None or isinstance(protocol_valid, bool)


def _audit_config_valid(value: object) -> bool:
    if not isinstance(value, Mapping) or set(value) != AUDIT_CONFIG_KEYS:
        return False
    versions = (value.get("sdk_version"), value.get("httpx_version"))
    host, timeout = value.get("base_url_host"), value.get("timeout")
    pools = (value.get("max_connections"), value.get("max_keepalive_connections"))
    retries = value.get("retries")
    return (
        all(type(pool) is int for pool in pools)
        and type(retries) is int
        and pools == (CONCURRENCY, CONCURRENCY)
        and retries == 0
        and versions == (LIVE_OPENAI_SDK, LIVE_HTTPX_SDK)
        and host == LIVE_BASE_URL_HOST
        and _finite_number(timeout)
        and float(timeout) > 0
        and _lock_sha256_valid(value.get("lock_sha256"))
        and _runtime_dependencies_valid(value.get("runtime_dependencies"))
    )


def _expected_request_rows(calibration: object, endpoint_snapshot: str) -> set[tuple[str, str, str, str]]:
    if not isinstance(calibration, list):
        raise ValueError("calibration 必须为数组")
    requests = _requests(calibration, endpoint_snapshot)
    return {(category, calibration_id, logical_id, hashlib.sha256(canonical_json_bytes(request)).hexdigest()) for category, calibration_id, request, logical_id in requests}


def validate_live_gate(root: Path, freeze_path: Path, qualification_path: Path, endpoint_snapshot: str) -> str:
    freeze = verify_freeze(root, freeze_path, endpoint_snapshot)
    artifact = _read(qualification_path)
    expected = {"artifact_version", "ok", "endpoint_snapshot", "model", "concurrency", "ready_barrier", "adapter_in_flight_highwater", "audit_config", "counts", "failures", "records", "freeze_sha256"}
    if set(artifact) != expected or artifact.get("artifact_version") != 3 or artifact.get("ok") is not True or artifact.get("endpoint_snapshot") != endpoint_snapshot or artifact.get("model") != MODELS[0]:
        raise LiveGateError("stage=live_gate: qualification endpoint、模型或版本不匹配")
    if artifact.get("concurrency") != CONCURRENCY or artifact.get("ready_barrier") != CONCURRENCY or artifact.get("adapter_in_flight_highwater") != CONCURRENCY or not _audit_config_valid(artifact.get("audit_config")):
        raise LiveGateError(
            f"stage=live_gate: ready barrier、adapter 计量或 audit_config 不满足 {CONCURRENCY} 并发资格"
        )
    if artifact.get("freeze_sha256") != hashlib.sha256(freeze_path.read_bytes()).hexdigest():
        raise LiveGateError("stage=live_gate: qualification freeze SHA 不匹配")
    counts, failures, records = artifact.get("counts"), artifact.get("failures"), artifact.get("records")
    if counts != {category: PER_CATEGORY for category in CATEGORIES} or not isinstance(failures, Mapping) or set(failures) != {"transport", "http", "model", "completion", "unknown"} or any(not isinstance(value, int) or isinstance(value, bool) or value != 0 for value in failures.values()):
        raise LiveGateError("stage=live_gate: qualification 计数不完整")
    try:
        calibration = json.loads((root / "manifests/qualification_64.json").read_text(encoding="utf-8"))
        expected_ids = {row["id"] for row in validate_calibration_items(calibration, tuple(freeze["ids"]))}
        expected_rows = _expected_request_rows(calibration, endpoint_snapshot)
    except (OSError, json.JSONDecodeError, KeyError, ValueError) as error:
        raise LiveGateError("stage=live_gate: package calibration 无效") from error
    if not isinstance(records, list) or len(records) != QUALIFICATION_REQUESTS or not all(isinstance(record, Mapping) and _record_valid(record, expected_ids) for record in records):
        raise LiveGateError("stage=live_gate: record schema、NaN 或 audit_complete 非法")
    typed = tuple(record for record in records if isinstance(record, Mapping))
    actual_rows = {(record["category"], record["calibration_id"], record["logical_request_id"], record["request_sha256"]) for record in typed}
    if actual_rows != expected_rows:
        raise LiveGateError("stage=live_gate: record 未逐条绑定冻结 calibration、logical ID 与 request SHA")
    for category in CATEGORIES:
        subset = [record for record in typed if record["category"] == category]
        if len(subset) != PER_CATEGORY or {record["calibration_id"] for record in subset} != expected_ids:
            raise LiveGateError("stage=live_gate: 每类 calibration ID 必须是冻结64项各一次")
        if any(record["classification"] != "success" or record["envelope"].get("model") != MODELS[0] or record["envelope"].get("status") != "completed" or record["envelope"].get("object") != "response" or record["error"] is not None for record in subset):
            raise LiveGateError("stage=live_gate: terminal classification 与失败计数不一致")
    return hashlib.sha256(qualification_path.read_bytes()).hexdigest()
