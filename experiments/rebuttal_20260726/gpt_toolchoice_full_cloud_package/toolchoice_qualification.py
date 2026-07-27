"""ToolChoice 资格验证：固定 256 个探针，以 64 并发执行。"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Mapping, Protocol, Sequence

from toolchoice_freeze import CONCURRENCY, MODELS, canonical_json_bytes, validate_calibration_items, verify_freeze
from toolchoice_locking import RunLockError, exclusive_run_lock
from toolchoice_no_clobber import NoClobberError, write_new_files
from toolchoice_protocol import build_turn1_request, build_turn2_request, parse_turn2, validate_turn1_call
from toolchoice_runner import LIVE_BASE_URL_HOST, LIVE_HTTPX_SDK, LIVE_OPENAI_SDK, ResponsesTransport, _safe
from toolchoice_runtime import LIVE_LOCK_SHA256, LIVE_RUNTIME_DEPENDENCIES

CATEGORIES = ("Auto-T1", "Forced-T1", "Auto-T2", "Forced-T2")
PER_CATEGORY = 64
QUALIFICATION_REQUESTS = len(CATEGORIES) * PER_CATEGORY
RECORD_KEYS = frozenset({"category", "calibration_id", "logical_request_id", "request_sha256", "audit_complete", "timestamps", "latency_ms", "envelope", "task_protocol_valid", "error", "classification"})
REQUIRED_RUNTIME_DEPENDENCIES = LIVE_RUNTIME_DEPENDENCIES
AUDIT_CONFIG_KEYS = frozenset({"sdk_version", "httpx_version", "max_connections", "max_keepalive_connections", "retries", "timeout", "base_url_host", "lock_sha256", "runtime_dependencies"})
QUALIFICATION_SHA256 = "3d97d96a1381740ad487e236f4c08012aca93467431ef4a4f55d47d49ca5f684"


class QualificationError(RuntimeError):
    pass


class QualificationTransport(Protocol):
    endpoint_snapshot: str
    audit_config: Mapping[str, object]

    def request(self, request: Mapping[str, object], idempotency_key: str) -> Mapping[str, object]:
        ...


def _key(snapshot: str, category: str, item: Mapping[str, object], request: Mapping[str, object]) -> str:
    identifier = item.get("id")
    if not isinstance(identifier, str):
        raise QualificationError("stage=qualification: item id 非法")
    return "qualification-" + hashlib.sha256(canonical_json_bytes({"snapshot": snapshot, "category": category, "id": identifier, "request": request})).hexdigest()


def _predecessor(item: Mapping[str, object]) -> tuple[Mapping[str, object], Mapping[str, object]]:
    value = item.get("qualification_predecessor")
    if not isinstance(value, Mapping):
        raise QualificationError("stage=qualification: 缺少独立 prerecorded predecessor")
    call, output = value.get("function_call"), value.get("function_call_output")
    if not isinstance(call, Mapping) or not isinstance(output, Mapping):
        raise QualificationError("stage=qualification: predecessor 不合法")
    call_id = call.get("call_id")
    if output.get("type") != "function_call_output" or not isinstance(call_id, str) or output.get("call_id") != call_id:
        raise QualificationError("stage=qualification: predecessor function_call_output 不匹配")
    return call, output


def _turn2_request(item: Mapping[str, object], arm: str, call: Mapping[str, object], output: Mapping[str, object]) -> Mapping[str, object]:
    output_text = output.get("output")
    if not isinstance(output_text, str):
        raise QualificationError("stage=qualification: predecessor output 非法")
    request = build_turn2_request(item, arm, MODELS[0], call, output_text)
    input_items = request["input"]
    if not isinstance(input_items, list) or len(input_items) != 4:
        raise QualificationError("stage=qualification: turn2 request 结构异常")
    return {**request, "input": [*input_items[:3], dict(output)]}


def _requests(items: Sequence[Mapping[str, object]], snapshot: str) -> tuple[tuple[str, str, Mapping[str, object], str], ...]:
    try:
        valid = validate_calibration_items(list(items), ())
    except ValueError as error:
        raise QualificationError("stage=qualification: calibration 非法") from error
    requests: list[tuple[str, str, Mapping[str, object], str]] = []
    for arm in ("Auto", "Forced"):
        for item in valid:
            identifier = item["id"]
            request = build_turn1_request(item, arm, MODELS[0])
            category = f"{arm}-T1"
            requests.append((category, identifier, request, _key(snapshot, category, item, request)))
        for item in valid:
            identifier = item["id"]
            call, output = _predecessor(item)
            request = _turn2_request(item, arm, call, output)
            category = f"{arm}-T2"
            requests.append((category, identifier, request, _key(snapshot, category, item, request)))
    if len(requests) != QUALIFICATION_REQUESTS or len({entry[3] for entry in requests}) != QUALIFICATION_REQUESTS:
        raise QualificationError(
            "stage=qualification: 必须为 64×4 个唯一 logical requests"
        )
    return tuple(requests)


def _envelope(response: Mapping[str, object]) -> dict[str, object]:
    usage = response.get("usage")
    safe_usage = _safe(usage) if isinstance(usage, Mapping) else None
    return {"model": response.get("model"), "status": response.get("status"), "object": response.get("object", response.get("type")), "response_id": response.get("id"), "usage": safe_usage}


def _response_classification(response: Mapping[str, object]) -> str:
    if response.get("model") != MODELS[0]:
        return "model"
    if response.get("status") != "completed" or response.get("object", response.get("type")) != "response":
        return "completion"
    return "success"


def _exception_classification(error: BaseException) -> tuple[str, str]:
    status = getattr(error, "status_code", None)
    if isinstance(status, int):
        return "http", f"HTTP {status}"
    name = type(error).__name__
    if isinstance(error, TimeoutError) or "timeout" in name.lower():
        return "unknown", name
    return "transport", name


def _lock_sha256_valid(value: object) -> bool:
    return isinstance(value, str) and value == LIVE_LOCK_SHA256


def _runtime_dependencies_valid(value: object) -> bool:
    if not isinstance(value, Mapping) or not value:
        return False
    if any(not isinstance(name, str) or not name or not isinstance(version, str) or not version for name, version in value.items()):
        return False
    return all(value.get(name) == version for name, version in REQUIRED_RUNTIME_DEPENDENCIES.items())


def _audit_config(transport: QualificationTransport) -> dict[str, object]:
    try:
        value = transport.audit_config
    except AttributeError as error:
        raise QualificationError("stage=qualification: transport 缺少 audit_config") from error
    if not isinstance(value, Mapping) or set(value) != AUDIT_CONFIG_KEYS:
        raise QualificationError("stage=qualification: transport 缺少完整 audit_config")
    pool_values = (value["max_connections"], value["max_keepalive_connections"])
    versions = (value["sdk_version"], value["httpx_version"])
    host = value["base_url_host"]
    timeout = value["timeout"]
    retries = value["retries"]
    if any(type(pool) is not int for pool in pool_values) or type(retries) is not int:
        raise QualificationError("stage=qualification: httpx pool/retries 类型非法")
    if pool_values != (CONCURRENCY, CONCURRENCY) or retries != 0:
        raise QualificationError("stage=qualification: httpx pool/retries 不满足精确资格条件")
    if versions != (LIVE_OPENAI_SDK, LIVE_HTTPX_SDK) or host != LIVE_BASE_URL_HOST:
        raise QualificationError("stage=qualification: SDK 版本或 endpoint host 与 freeze 不一致")
    if any(not isinstance(version, str) or not version for version in versions) or not isinstance(host, str) or not host or any(mark in host for mark in ("://", "/", "@", "?", "#")):
        raise QualificationError("stage=qualification: audit_config 版本或 base_url_host 非法")
    if not isinstance(timeout, (int, float)) or isinstance(timeout, bool) or timeout <= 0:
        raise QualificationError("stage=qualification: audit_config timeout 非法")
    if not _lock_sha256_valid(value["lock_sha256"]):
        raise QualificationError("stage=qualification: requirements lock SHA-256 不匹配")
    if not _runtime_dependencies_valid(value["runtime_dependencies"]):
        raise QualificationError("stage=qualification: runtime dependencies 不满足 frozen lock")
    return dict(value)


def _request_sha256(request: Mapping[str, object]) -> str:
    return hashlib.sha256(canonical_json_bytes(request)).hexdigest()


def _record(category: str, calibration_id: str, logical_id: str, request: Mapping[str, object], started_wall: float, started: float, ended: float, response: Mapping[str, object] | None, error: BaseException | None) -> dict[str, object]:
    classification, message = ("success", None) if error is None else _exception_classification(error)
    protocol_valid: bool | None = None
    if response is not None:
        classification = _response_classification(response)
        if classification == "success":
            try:
                (validate_turn1_call if category.endswith("T1") else parse_turn2)(response, MODELS[0])
                protocol_valid = True
            except ValueError:
                protocol_valid = False
    envelope = _envelope(response) if response is not None else {"model": None, "status": None, "object": None, "response_id": None, "usage": None}
    return {"category": category, "calibration_id": calibration_id, "logical_request_id": logical_id, "request_sha256": _request_sha256(request), "audit_complete": True, "timestamps": {"started_at": started_wall, "ended_at": started_wall + (ended - started)}, "latency_ms": (ended - started) * 1000, "envelope": envelope, "task_protocol_valid": protocol_valid, "error": message, "classification": classification}


def _failure_counts(records: Sequence[Mapping[str, object]]) -> dict[str, int]:
    classes = ("transport", "http", "model", "completion", "unknown")
    return {classification: sum(record["classification"] == classification for record in records) for classification in classes}


def _finish_qualification(
    records: list[dict[str, object]],
    artifact_path: Path,
    snapshot: str,
    audit_config: Mapping[str, object],
    ready: int,
    highwater: int,
    freeze_path: Path,
) -> Mapping[str, object]:
    counts = {category: sum(record["category"] == category and record["classification"] == "success" for record in records) for category in CATEGORIES}
    failures = _failure_counts(records)
    ok = ready == CONCURRENCY and highwater == CONCURRENCY and counts == {category: PER_CATEGORY for category in CATEGORIES} and all(value == 0 for value in failures.values())
    artifact = {"artifact_version": 3, "ok": ok, "endpoint_snapshot": snapshot, "model": MODELS[0], "concurrency": CONCURRENCY, "ready_barrier": ready, "adapter_in_flight_highwater": highwater, "audit_config": dict(audit_config), "counts": counts, "failures": failures, "records": records, "freeze_sha256": hashlib.sha256(freeze_path.read_bytes()).hexdigest()}
    write_new_files({artifact_path: canonical_json_bytes(artifact)})
    if not ok:
        raise QualificationError(
            f"stage=qualification: {CONCURRENCY} 并发屏障验证失败，禁止 live"
        )
    return artifact


def _dispatch_qualification_requests(
    requests: Sequence[tuple[str, str, Mapping[str, object], str]],
    transport: QualificationTransport,
) -> tuple[list[dict[str, object]], int, int]:
    gate, all_ready, lock = threading.Event(), threading.Event(), threading.Lock()
    abort = threading.Event()
    barrier_ready = active = adapter_in_flight_highwater = 0

    def one(entry: tuple[str, str, Mapping[str, object], str]) -> dict[str, object]:
        nonlocal barrier_ready, active, adapter_in_flight_highwater
        category, calibration_id, request, logical_id = entry
        with lock:
            if not gate.is_set():
                barrier_ready += 1
                if barrier_ready == CONCURRENCY:
                    all_ready.set()
        gate.wait()
        if abort.is_set():
            raise QualificationError("stage=qualification: ready barrier 超时，已取消 dispatch")
        started_wall = time.time()
        started = time.monotonic()
        try:
            # 仅计数 adapter 入口，不将其误称为 real HTTP in-flight。
            with lock:
                active += 1
                adapter_in_flight_highwater = max(adapter_in_flight_highwater, active)
            response = transport.request(request, logical_id)
            ended = time.monotonic()
            if not isinstance(response, Mapping):
                raise QualificationError("transport 返回非对象")
            return _record(category, calibration_id, logical_id, request, started_wall, started, ended, response, None)
        except BaseException as error:
            ended = time.monotonic()
            return _record(category, calibration_id, logical_id, request, started_wall, started, ended, None, error)
        finally:
            with lock:
                active -= 1

    with ThreadPoolExecutor(max_workers=CONCURRENCY) as pool:
        futures = [pool.submit(one, entry) for entry in requests]
        if not all_ready.wait(timeout=30):
            abort.set()
            gate.set()
            for future in futures:
                future.cancel()
            raise QualificationError(f"stage=qualification: {CONCURRENCY} worker 未全部 ready，已取消 dispatch")
        gate.set()
        records = [future.result() for future in as_completed(futures)]
    return records, barrier_ready, adapter_in_flight_highwater


def _run_qualification_locked(items: Sequence[Mapping[str, object]], artifact_path: Path, transport: QualificationTransport, freeze_path: Path) -> Mapping[str, object]:
    root = Path(__file__).parent
    snapshot = transport.endpoint_snapshot
    verify_freeze(root, freeze_path, snapshot)
    requests = _requests(items, snapshot)
    audit_config = _audit_config(transport)
    records, ready, highwater = _dispatch_qualification_requests(requests, transport)
    return _finish_qualification(records, artifact_path, snapshot, audit_config, ready, highwater, freeze_path)


def run_qualification(items: Sequence[Mapping[str, object]], artifact_path: Path, transport: QualificationTransport, freeze_path: Path) -> Mapping[str, object]:
    if not artifact_path.is_absolute():
        raise QualificationError("stage=lock: qualification artifact 必须为绝对路径")
    lock_path = artifact_path.parent / ".toolchoice-qualification.lock"
    try:
        with exclusive_run_lock(lock_path):
            if os.path.lexists(artifact_path):
                raise QualificationError(
                    "stage=qualification: artifact 已存在，禁止覆盖或重跑"
                )
            return _run_qualification_locked(
                items, artifact_path, transport, freeze_path
            )
    except (NoClobberError, RunLockError) as error:
        raise QualificationError(str(error)) from error


def main() -> None:
    parser = argparse.ArgumentParser(description="执行 256 个固定探针、64 real-HTTP 并发的 ToolChoice qualification；凭证优先环境变量，缺失时读取 macOS Keychain。")
    parser.add_argument("--artifact", required=True, type=Path)
    parser.add_argument("--freeze", required=True, type=Path)
    parser.add_argument("--calibration", required=True, type=Path)
    args = parser.parse_args()
    root = Path(__file__).parent
    if not args.artifact.is_absolute() or not args.freeze.is_absolute():
        parser.error("stage=qualification: 输出与 freeze 必须为绝对路径")
    if args.calibration.resolve() != (root / "manifests/qualification_64.json").resolve():
        parser.error("stage=qualification: production 只允许 package 冻结 calibration")
    if hashlib.sha256(args.calibration.read_bytes()).hexdigest() != QUALIFICATION_SHA256:
        parser.error("stage=qualification: package calibration SHA-256 漂移")
    try:
        items = json.loads(args.calibration.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise SystemExit("stage=qualification: calibration 无法读取") from error
    if not isinstance(items, list) or not all(isinstance(item, Mapping) for item in items):
        raise SystemExit("stage=qualification: calibration 必须为对象数组")
    run_qualification(items, args.artifact, ResponsesTransport.from_environment(), args.freeze)


if __name__ == "__main__":
    main()
