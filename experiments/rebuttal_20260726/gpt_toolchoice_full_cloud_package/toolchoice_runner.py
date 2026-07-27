"""可恢复的 ToolChoice 全量 runner；此模块不读取或记录 API 密钥。"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from types import MappingProxyType
from typing import Mapping, Protocol
from urllib.parse import urlparse

from toolchoice_artifacts import atomic_json as _atomic_json
from toolchoice_artifacts import hashable_request as _hashable_request
from toolchoice_artifacts import safe_archive as _safe
from toolchoice_artifacts import stable_idempotency_key
from toolchoice_errors import GlobalHardStop, RunnerError, UnknownOutcome
from toolchoice_freeze import CONCURRENCY, FROZEN_IDS, MANIFEST_SHA256, MODELS, PAIR_SLOTS, FreezeError, canonical_json_bytes, verify_freeze
from toolchoice_locking import RunLockError, exclusive_run_lock
from toolchoice_protocol import TOOL_NAME, build_turn1_request, build_turn2_request, parse_turn2, tool_result_v2, validate_turn1_call
from toolchoice_runtime import HTTP_TIMEOUT_SECONDS, LIVE_BASE_URL_HOST, LIVE_BASE_URL_PATH, LIVE_HTTPX_SDK, LIVE_LOCK_SHA256, LIVE_OPENAI_SDK, LIVE_RUNTIME_DEPENDENCIES
from toolchoice_runtime import expected_transport_audit as _expected_transport_audit
from toolchoice_unknown_policy import MAX_UNKNOWN_CONSECUTIVE, MAX_UNKNOWN_TOTAL

ARMS = ("Auto", "Forced")
MAX_EXTRA_ATTEMPT_RATE = 0.15
MAX_ATTEMPTS = 3
KEYCHAIN_SERVICE = "stm-llm-proxy-ftai-chat"
KEYCHAIN_ACCOUNT = "wentaopoly"
RESULT_BASE_KEYS = frozenset({
    "identity", "snapshot", "smoke", "records", "actual_logical_submissions",
    "extra_attempts", "unknown_logical_submissions", "planned_max_logical_requests", "configured_http_cap",
    "adapter_in_flight_highwater",
})
class Transport(Protocol):
    endpoint_snapshot: str
    audit_config: Mapping[str, object]

    def request(self, request: Mapping[str, object], idempotency_key: str) -> Mapping[str, object]:
        ...
class ResponsesTransport:
    """唯一的受控 live adapter；环境变量优先，Keychain stdout 仅传 SDK。"""

    def __init__(self, base_url: str, api_key: str, endpoint_snapshot: str) -> None:
        parsed = urlparse(base_url)
        if (parsed.scheme != "https" or parsed.hostname != LIVE_BASE_URL_HOST or parsed.port is not None or parsed.path.rstrip("/") != LIVE_BASE_URL_PATH or parsed.username or parsed.password or parsed.query or parsed.fragment):
            raise RunnerError("stage=credentials: LLM_PROXY_BASE_URL 必须精确为冻结 HTTPS endpoint")
        from importlib.metadata import version
        import httpx
        from openai import OpenAI
        installed_dependencies = {package: version(package) for package in LIVE_RUNTIME_DEPENDENCIES}
        installed_openai = installed_dependencies["openai"]
        installed_httpx = installed_dependencies["httpx"]
        if installed_dependencies != dict(LIVE_RUNTIME_DEPENDENCIES):
            raise RunnerError("stage=dependencies: runtime dependency versions 与 frozen lock 不一致")
        limits = httpx.Limits(max_connections=CONCURRENCY, max_keepalive_connections=CONCURRENCY)
        http_client = httpx.Client(limits=limits, timeout=HTTP_TIMEOUT_SECONDS)
        self.client = OpenAI(base_url=base_url.rstrip("/"), api_key=api_key, max_retries=0, timeout=HTTP_TIMEOUT_SECONDS, http_client=http_client)
        self.endpoint_snapshot = endpoint_snapshot
        self.audit_config = MappingProxyType({"sdk_version": installed_openai, "httpx_version": installed_httpx, "max_connections": CONCURRENCY, "max_keepalive_connections": CONCURRENCY, "retries": 0, "timeout": HTTP_TIMEOUT_SECONDS, "base_url_host": parsed.hostname, "lock_sha256": LIVE_LOCK_SHA256, "runtime_dependencies": installed_dependencies})

    @classmethod
    def from_environment(cls) -> "ResponsesTransport":
        base = os.environ.get("LLM_PROXY_BASE_URL", "https://llm-proxy.ftai.chat/v1")
        key = os.environ.get("LLM_PROXY_API_KEY") or os.environ.get("OPENAI_API_KEY")
        if not key:
            try:
                result = subprocess.run(["security", "find-generic-password", "-s", KEYCHAIN_SERVICE, "-a", KEYCHAIN_ACCOUNT, "-w"], check=False, capture_output=True, text=True)
            except OSError as error:
                raise RunnerError("stage=credentials: 未配置 API key，且无法访问 macOS Keychain") from error
            if result.returncode == 0:
                key = result.stdout.rstrip("\r\n")
        snapshot = os.environ.get("TOOLCHOICE_ENDPOINT_SNAPSHOT")
        if not key or not snapshot:
            raise RunnerError("stage=credentials: 缺少 API key 或 endpoint snapshot")
        return cls(base, key, snapshot)

    def request(self, request: Mapping[str, object], idempotency_key: str) -> Mapping[str, object]:
        response = self.client.responses.create(**dict(request), extra_headers={"Idempotency-Key": idempotency_key})
        value = response.model_dump()
        if not isinstance(value, Mapping):
            raise RunnerError("stage=transport: Responses API 返回非对象")
        # 物化 SDK convenience property，避免在 SDK 对象失效后读取。
        text = getattr(response, "output_text", None)
        return {**value, **({"output_text": text} if isinstance(text, str) else {})}
def _is_retryable(error: BaseException) -> bool:
    status = getattr(error, "status_code", None)
    return status == 429
class _HttpTracker:
    def __init__(self, retry_budget: int = 0, retries_reserved: int = 0) -> None:
        if retry_budget < 0 or retries_reserved < 0 or retries_reserved > retry_budget:
            raise RunnerError("stage=retry: retry budget/reserved 非法")
        self.lock, self.active, self.highwater = threading.Lock(), 0, 0
        self.retry_budget, self.retries_reserved, self.stop_reason = retry_budget, retries_reserved, None
        self.next_ordinal, self.unknown_total, self.unknown_consecutive = 0, 0, 0
        self.fingerprint_available: bool | None = None
        self.fingerprint: str | None = None

    def hard_stop(self, reason: str) -> None:
        with self.lock:
            if self.stop_reason is None:
                self.stop_reason = reason

    def raise_if_stopped(self) -> None:
        with self.lock:
            reason = self.stop_reason
        if reason is not None:
            raise GlobalHardStop(reason)

    def reason(self) -> str | None:
        with self.lock:
            return self.stop_reason

    def reserve_retry(self) -> None:
        with self.lock:
            if self.retries_reserved >= self.retry_budget:
                self.stop_reason = self.stop_reason or "stage=retry: extra-attempt budget exhausted"
                reason = self.stop_reason
            else:
                self.retries_reserved += 1
                return
        raise GlobalHardStop(reason)

    def record_terminal(self, outcome: str) -> tuple[dict[str, object], str | None]:
        if outcome not in {"success", "unknown", "known_failure"}:
            raise RunnerError("stage=transport: terminal outcome 非法")
        with self.lock:
            self.next_ordinal += 1
            if outcome == "unknown":
                self.unknown_total += 1
                self.unknown_consecutive += 1
                if self.unknown_total >= MAX_UNKNOWN_TOTAL or self.unknown_consecutive >= MAX_UNKNOWN_CONSECUTIVE:
                    self.stop_reason = self.stop_reason or "stage=transport: unknown 阈值达到"
            else:
                self.unknown_consecutive = 0
            return {"ordinal": self.next_ordinal, "outcome": outcome}, self.stop_reason

    def restore_terminals(self, terminals: list[Mapping[str, object]]) -> None:
        ordered = sorted(terminals, key=lambda value: value["ordinal"])
        if [value["ordinal"] for value in ordered] != list(range(1, len(ordered) + 1)):
            raise RunnerError("stage=resume: transport terminal ordinal 必须连续且唯一")
        with self.lock:
            self.next_ordinal = len(ordered)
            self.unknown_total = sum(value["outcome"] == "unknown" for value in ordered)
            self.unknown_consecutive = next((index for index, value in enumerate(reversed(ordered)) if value["outcome"] != "unknown"), len(ordered))
            if self.unknown_total >= MAX_UNKNOWN_TOTAL or self.unknown_consecutive >= MAX_UNKNOWN_CONSECUTIVE:
                self.stop_reason = "stage=transport: restored unknown 阈值已达到"

    def request(self, transport: Transport, request: Mapping[str, object], key: str) -> Mapping[str, object]:
        with self.lock:
            if self.stop_reason is not None:
                raise GlobalHardStop(self.stop_reason)
            self.active += 1
            self.highwater = max(self.highwater, self.active)
            if self.active > CONCURRENCY:
                self.active -= 1
                raise GlobalHardStop(f"stage=schedule: real HTTP in-flight 超过 {CONCURRENCY}")
        try:
            return transport.request(request, key)
        finally:
            with self.lock:
                self.active -= 1

    def observe_fingerprint(self, value: str) -> None:
        available = bool(value)
        with self.lock:
            if self.fingerprint_available is None:
                self.fingerprint_available = available
                self.fingerprint = value if available else None
                return
            if available != self.fingerprint_available:
                raise GlobalHardStop("stage=envelope: response fingerprint 可用性变化")
            if available and value != self.fingerprint:
                raise GlobalHardStop("stage=envelope: response fingerprint 变化")
class _Checkpoints:
    """每个逻辑请求一个原子状态机；started 永不自动重放。"""

    def __init__(self, directory: Path, identity: Mapping[str, object]) -> None:
        self.directory, self.identity, self.lock = directory, dict(identity), threading.Lock()
        self.directory.mkdir(parents=True, exist_ok=True)
        self.states: dict[str, dict[str, object]] = {}
        for path in self.directory.glob("*.json"):
            try:
                state = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as error:
                raise RunnerError("stage=resume: checkpoint 无法解析") from error
            logical = state.get("logical_request_id") if isinstance(state, dict) else None
            if not isinstance(state, dict) or state.get("identity") != self.identity or not isinstance(logical, str) or not logical or logical in self.states:
                raise RunnerError("stage=resume: foreign、duplicate 或 identity drift checkpoint")
            if state.get("status") != "terminal":
                raise RunnerError("stage=resume: 检测到 request_started 无 terminal，禁止自动重放")
            self.states[logical] = state

    def _path(self, logical: str) -> Path:
        return self.directory / (hashlib.sha256(logical.encode()).hexdigest() + ".json")

    def terminal(self, logical: str) -> Mapping[str, object] | None:
        with self.lock:
            state = self.states.get(logical)
            return dict(state) if state is not None else None

    def has_blocking_terminal(self) -> bool:
        with self.lock:
            return any(
                isinstance(state.get("result"), Mapping)
                and state["result"].get("global_hard_stop") is True
                for state in self.states.values()
            )

    def start(self, logical: str, item_id: str, arm: str, turn: int, request_hash: str) -> None:
        with self.lock:
            if logical in self.states:
                raise RunnerError("stage=resume: logical request 已存在")
            state = {"identity": self.identity, "status": "request_started", "logical_request_id": logical, "item_id": item_id, "arm": arm, "turn": turn, "request_hash": request_hash, "started_at": time.time()}
            _atomic_json(self._path(logical), state)
            self.states[logical] = state

    def finish(self, logical: str, result: Mapping[str, object]) -> Mapping[str, object]:
        with self.lock:
            previous = self.states.get(logical)
            if previous is None or previous.get("status") != "request_started":
                raise RunnerError("stage=checkpoint: 缺少 request_started")
            state = {**previous, "status": "terminal", "terminal_at": time.time(), "result": dict(result)}
            _atomic_json(self._path(logical), state)
            self.states[logical] = state
            return dict(state)
def _restore_transport_sequence(checkpoints: _Checkpoints, tracker: _HttpTracker) -> None:
    terminals: list[Mapping[str, object]] = []
    for state in checkpoints.states.values():
        result = state.get("result")
        terminal = result.get("transport_terminal") if isinstance(result, Mapping) else None
        attempts = result.get("attempts") if isinstance(result, Mapping) else None
        if terminal is None:
            if isinstance(result, Mapping) and attempts == [] and result.get("global_hard_stop") is True and result.get("response") is None:
                continue
            raise RunnerError("stage=resume: 真实 attempt 缺少 transport terminal")
        if (
            not isinstance(terminal, Mapping)
            or set(terminal) != {"ordinal", "outcome"}
            or type(terminal.get("ordinal")) is not int
            or terminal["ordinal"] < 1
            or terminal.get("outcome") not in {"success", "unknown", "known_failure"}
            or not isinstance(attempts, list)
            or not attempts
            or not isinstance(attempts[-1], Mapping)
            or attempts[-1].get("transport_terminal") != terminal
        ):
            raise RunnerError("stage=resume: transport terminal ordinal/outcome 非法")
        terminals.append(terminal)
    tracker.restore_terminals(terminals)
    if tracker.reason() is not None:
        raise RunnerError("stage=resume: restored unknown 阈值已达到")
def _response_model(response: Mapping[str, object]) -> str:
    model = response.get("model")
    if not isinstance(model, str) or model != MODELS[0]:
        raise GlobalHardStop("stage=envelope: response model 不匹配")
    return model


def _fingerprint(response: Mapping[str, object]) -> str:
    value = response.get("system_fingerprint", response.get("fingerprint"))
    if value is None:
        return ""
    if not isinstance(value, str) or not value:
        raise GlobalHardStop("stage=envelope: fingerprint 非法")
    return value


def _request_with_retries(transport: Transport, tracker: _HttpTracker, request: Mapping[str, object], key: str, attempts: list[dict[str, object]]) -> Mapping[str, object]:
    for attempt in range(1, MAX_ATTEMPTS + 1):
        started = time.monotonic()
        try:
            response = tracker.request(transport, request, key)
            attempts.append({"attempt": attempt, "status": "complete", "started_at": started, "latency_ms": (time.monotonic() - started) * 1000, "idempotency_key": key})
            if not isinstance(response, Mapping):
                raise RunnerError("stage=envelope: response 必须为对象")
            return response
        except GlobalHardStop:
            raise
        except RunnerError:
            raise
        except BaseException as error:
            retryable = _is_retryable(error)
            attempts.append({"attempt": attempt, "status": "retryable_http" if retryable else "unknown", "started_at": started, "latency_ms": (time.monotonic() - started) * 1000, "idempotency_key": key, "error": type(error).__name__})
            if not retryable:
                raise UnknownOutcome("stage=transport: unknown outcome") from error
            if attempt == MAX_ATTEMPTS:
                raise _KnownTransportFailure("stage=transport: qualifying 429 retry exhausted") from error
            tracker.reserve_retry()
    raise AssertionError("unreachable")


def _item_id(item: Mapping[str, object]) -> str:
    value = item.get("example_id")
    if not isinstance(value, str) or not value:
        raise RunnerError("stage=manifest: item id 非法")
    return value


class _KnownTransportFailure(RunnerError):
    """已知且不重试的 HTTP 逻辑提交失败。"""


def _terminal_attempts(tracker: _HttpTracker, attempts: list[dict[str, object]], outcome: str) -> tuple[list[dict[str, object]], dict[str, object], str | None]:
    if not attempts:
        raise RunnerError("stage=transport: 真实 transport terminal 缺少 attempt")
    terminal, stop_reason = tracker.record_terminal(outcome)
    last = {**attempts[-1], "transport_terminal": terminal}
    return [*attempts[:-1], last], terminal, stop_reason


def _finish_terminal(checkpoints: _Checkpoints, logical: str, base: Mapping[str, object], tracker: _HttpTracker, attempts: list[dict[str, object]], outcome: str, global_reason: str | None = None) -> dict[str, object]:
    bound, terminal, threshold_reason = _terminal_attempts(tracker, attempts, outcome)
    reason = global_reason or threshold_reason
    result = {**base, "attempts": bound, "transport_terminal": terminal, **({"global_hard_stop": True} if reason else {})}
    state = dict(checkpoints.finish(logical, result))
    if reason:
        tracker.hard_stop(reason)
        raise GlobalHardStop(reason)
    return state


def _execute_turn(transport: Transport, tracker: _HttpTracker, checkpoints: _Checkpoints, item: Mapping[str, object], arm: str, turn: int, snapshot: str, request: Mapping[str, object], validate) -> dict[str, object]:
    item_id = _item_id(item)
    logical = f"{item_id}:{arm}:T{turn}"
    existing = checkpoints.terminal(logical)
    if existing is not None:
        result = existing.get("result")
        if not isinstance(result, Mapping):
            raise RunnerError("stage=resume: terminal checkpoint result 非法")
        return dict(existing)
    key = stable_idempotency_key(snapshot, item_id, arm, turn, request)
    checkpoints.start(logical, item_id, arm, turn, key)
    attempts: list[dict[str, object]] = []
    request_audit = _hashable_request(request)
    response: Mapping[str, object] | None = None
    base = {"logical_request_id": logical, "request_hash": key, "request": request_audit}
    try:
        tracker.raise_if_stopped()
        response = _request_with_retries(transport, tracker, request, key, attempts)
        value = validate(response)
        return _finish_terminal(checkpoints, logical, {**base, "response": _safe(response), "protocol_error": None, "validation": value}, tracker, attempts, "success")
    except UnknownOutcome as error:
        return _finish_terminal(checkpoints, logical, {**base, "response": None, "protocol_error": str(error), "unknown": True}, tracker, attempts, "unknown")
    except _KnownTransportFailure as error:
        return _finish_terminal(checkpoints, logical, {**base, "response": None, "protocol_error": str(error)}, tracker, attempts, "known_failure")
    except GlobalHardStop as error:
        if attempts:
            outcome = "success" if attempts[-1].get("status") == "complete" else "known_failure"
            return _finish_terminal(checkpoints, logical, {**base, "response": _safe(response) if response is not None else None, "protocol_error": str(error)}, tracker, attempts, outcome, str(error))
        tracker.hard_stop(str(error))
        checkpoints.finish(logical, {**base, "attempts": attempts, "response": None, "protocol_error": str(error), "global_hard_stop": True})
        raise
    except (RunnerError, ValueError, json.JSONDecodeError) as error:
        outcome = "success" if attempts and attempts[-1].get("status") == "complete" else "known_failure"
        return _finish_terminal(checkpoints, logical, {**base, "response": _safe(response) if response is not None else None, "protocol_error": str(error)}, tracker, attempts, outcome)


def _turn1(transport: Transport, tracker: _HttpTracker, checkpoints: _Checkpoints, item: Mapping[str, object], arm: str, snapshot: str) -> tuple[dict[str, object], Mapping[str, object] | None, str | None]:
    request = build_turn1_request(item, arm, MODELS[0])
    def validate(response: Mapping[str, object]) -> dict[str, object]:
        fingerprint = _fingerprint(response)
        _response_model(response)
        tracker.observe_fingerprint(fingerprint)
        call = validate_turn1_call(response, MODELS[0])
        if call.get("name") != TOOL_NAME:
            raise RunnerError("stage=turn1: 非法 function_call")
        return {"call": call, "fingerprint": fingerprint}
    state = _execute_turn(transport, tracker, checkpoints, item, arm, 1, snapshot, request, validate)
    result = state.get("result")
    if not isinstance(result, Mapping):
        raise RunnerError("stage=checkpoint: T1 terminal 无 result")
    validation = result.get("validation")
    if isinstance(validation, Mapping) and isinstance(validation.get("call"), Mapping) and isinstance(validation.get("fingerprint"), str):
        return dict(result), dict(validation["call"]), validation["fingerprint"]
    return dict(result), None, None


def _turn2(transport: Transport, tracker: _HttpTracker, checkpoints: _Checkpoints, item: Mapping[str, object], arm: str, snapshot: str, call: Mapping[str, object], fingerprint: str) -> dict[str, object]:
    output = tool_result_v2(call)
    request = build_turn2_request(item, arm, MODELS[0], call, output)
    def validate(response: Mapping[str, object]) -> bool:
        observed = _fingerprint(response)
        _response_model(response)
        tracker.observe_fingerprint(observed)
        if (fingerprint or observed) and observed != fingerprint:
            raise GlobalHardStop("stage=envelope: arm 内 response fingerprint 变化")
        return parse_turn2(response, MODELS[0])
    state = _execute_turn(transport, tracker, checkpoints, item, arm, 2, snapshot, request, validate)
    result = state.get("result")
    if not isinstance(result, Mapping):
        raise RunnerError("stage=checkpoint: T2 terminal 无 result")
    return dict(result)


def _run_pair(transport: Transport, tracker: _HttpTracker, checkpoints: _Checkpoints, item: Mapping[str, object], snapshot: str) -> dict[str, object]:
    order = item.get("interleaving_order")
    arms = ("Auto", "Forced") if order == "SB" else ("Forced", "Auto") if order == "BS" else ()
    if not arms:
        raise RunnerError("stage=manifest: interleaving_order 必须为 SB 或 BS")
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = {arm: pool.submit(_turn1, transport, tracker, checkpoints, item, arm, snapshot) for arm in arms}
        first = {arm: futures[arm].result() for arm in arms}
    starts = [float(record["attempts"][0]["started_at"]) for record, _, _ in first.values() if isinstance(record.get("attempts"), list) and record["attempts"]]
    delta = max(starts) - min(starts) if len(starts) == 2 else 0.0
    if delta > 5:
        reason = "stage=schedule: item Auto/Forced Turn1 开始间隔超过五秒"
        tracker.hard_stop(reason)
        raise GlobalHardStop(reason)
    valid = {arm: (call, fingerprint) for arm, (_, call, fingerprint) in first.items() if call is not None and fingerprint is not None}
    with ThreadPoolExecutor(max_workers=2) as pool:
        seconds = {arm: future.result() for arm, future in {arm: pool.submit(_turn2, transport, tracker, checkpoints, item, arm, snapshot, call, fingerprint) for arm, (call, fingerprint) in valid.items()}.items()}
    return {"item_id": _item_id(item), "submission_order": list(arms), "arms": {arm: {"turn1": record, "turn2": seconds.get(arm), "pair_start_delta_seconds": delta} for arm, (record, _, _) in first.items()}}


def _load_manifest(path: Path) -> tuple[Mapping[str, object], ...]:
    try:
        result = tuple(json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line)
    except (OSError, json.JSONDecodeError) as error:
        raise RunnerError(f"stage=manifest: 无法读取 {path}") from error
    if not all(isinstance(item, Mapping) for item in result):
        raise RunnerError("stage=manifest: item 必须为对象")
    typed = tuple(item for item in result if isinstance(item, Mapping))
    if len(typed) != FROZEN_IDS or len({_item_id(item) for item in typed}) != FROZEN_IDS or sum(item.get("interleaving_order") == "SB" for item in typed) != 581 or sum(item.get("interleaving_order") == "BS" for item in typed) != 581:
        raise RunnerError("stage=manifest: 必须为 1162 个唯一 item 且 SB/BS=581/581")
    return typed


def _validate_runtime_manifest(path: Path, root: Path) -> None:
    frozen = root / "manifests/corr2cause_full.jsonl"
    if path.resolve() != frozen.resolve():
        raise RunnerError("stage=manifest: production 只允许 package frozen manifest")
    try:
        observed = hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError as error:
        raise RunnerError("stage=manifest: frozen manifest 无法读取") from error
    if observed != MANIFEST_SHA256:
        raise RunnerError("stage=manifest: frozen manifest SHA-256 漂移")


def _validate_prior_results(output: Path) -> Mapping[str, object] | None:
    path = output / "results.json"
    if not path.exists():
        return None
    try:
        raw = path.read_bytes()
        artifact = json.loads(raw)
    except (OSError, json.JSONDecodeError) as error:
        raise RunnerError("stage=resume: results.json 无法解析") from error
    if not isinstance(artifact, Mapping) or raw != canonical_json_bytes(artifact):
        raise RunnerError("stage=resume: results.json 必须是 canonical 对象")
    if artifact.get("ok") is True:
        if set(artifact) != RESULT_BASE_KEYS | {"ok"}:
            raise RunnerError("stage=resume: success results schema drift")
        return artifact
    if artifact.get("reason") == "smoke_complete_not_full_result":
        if set(artifact) != RESULT_BASE_KEYS | {"ok", "reason"}:
            raise RunnerError("stage=resume: smoke results schema drift")
        return artifact
    raise RunnerError("stage=resume: failed/incomplete campaign 禁止自动继续")


def _records_from_checkpoints(items: tuple[Mapping[str, object], ...], checkpoints: _Checkpoints) -> list[dict[str, object]]:
    records: list[dict[str, object]] = []
    for item in items:
        item_id = _item_id(item)
        arms: dict[str, object] = {}
        complete = True
        for arm in ARMS:
            t1 = checkpoints.terminal(f"{item_id}:{arm}:T1")
            if t1 is None or not isinstance(t1.get("result"), Mapping):
                complete = False
                break
            first = dict(t1["result"])
            needs_t2 = isinstance(first.get("validation"), Mapping)
            t2 = checkpoints.terminal(f"{item_id}:{arm}:T2") if needs_t2 else None
            if needs_t2 and (t2 is None or not isinstance(t2.get("result"), Mapping)):
                complete = False
                break
            arms[arm] = {"turn1": first, "turn2": dict(t2["result"]) if t2 is not None else None}
        if complete:
            order = ("Auto", "Forced") if item.get("interleaving_order") == "SB" else ("Forced", "Auto")
            starts = [
                float(arms[arm]["turn1"]["attempts"][0]["started_at"])
                for arm in ARMS
                if isinstance(arms[arm], Mapping)
                and isinstance(arms[arm]["turn1"], Mapping)
                and isinstance(arms[arm]["turn1"].get("attempts"), list)
                and arms[arm]["turn1"]["attempts"]
            ]
            delta = max(starts) - min(starts) if len(starts) == 2 else 0.0
            arms = {arm: {**value, "pair_start_delta_seconds": delta} for arm, value in arms.items()}
            records.append({"item_id": item_id, "submission_order": list(order), "arms": arms})
    return records


def _validate_item_artifacts(directory: Path, identity: Mapping[str, object], expected_ids: set[str]) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for path in directory.glob("*.json"):
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise RunnerError("stage=resume: derived item artifact 无法解析") from error
        item_id = value.get("item_id") if isinstance(value, Mapping) else None
        if (not isinstance(value, Mapping) or set(value) != {"identity", "status", "item_id", "submission_order", "arms"} or value.get("identity") != identity or value.get("status") != "complete" or not isinstance(item_id, str) or item_id not in expected_ids or path.name != f"{item_id}.json"):
            raise RunnerError("stage=resume: derived item artifact foreign 或 identity drift")


def _write_item_artifacts(directory: Path, identity: Mapping[str, object], records: list[dict[str, object]]) -> None:
    for record in records:
        item_id = record.get("item_id")
        if not isinstance(item_id, str):
            raise RunnerError("stage=checkpoint: derived item_id 非法")
        _atomic_json(directory / f"{item_id}.json", {"identity": dict(identity), "status": "complete", **record})


def _pair_complete(item: Mapping[str, object], checkpoints: _Checkpoints) -> bool:
    item_id = _item_id(item)
    for arm in ARMS:
        t1 = checkpoints.terminal(f"{item_id}:{arm}:T1")
        if t1 is None or not isinstance(t1.get("result"), Mapping):
            return False
        if isinstance(t1["result"].get("validation"), Mapping) and checkpoints.terminal(f"{item_id}:{arm}:T2") is None:
            return False
    return True


def _transport_audit(transport: Transport) -> dict[str, object]:
    try:
        observed = transport.audit_config
    except AttributeError as error:
        raise RunnerError("stage=transport: 缺少 frozen audit_config") from error
    expected = _expected_transport_audit()
    if not isinstance(observed, Mapping) or dict(observed) != expected:
        raise RunnerError("stage=transport: 当前 transport 与 qualification 配置漂移")
    return expected


def _qualification_audit(path: Path) -> Mapping[str, object]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise RunnerError("stage=live_gate: qualification 无法读取") from error
    audit = value.get("audit_config") if isinstance(value, Mapping) else None
    if not isinstance(audit, Mapping):
        raise RunnerError("stage=live_gate: qualification audit_config 缺失")
    return audit


def _validated_inputs(manifest: Path, output: Path, transport: Transport, freeze_path: Path, qualification_path: Path) -> tuple[Path, str, Mapping[str, object], tuple[Mapping[str, object], ...], str, dict[str, object]]:
    root, snapshot = Path(__file__).parent, transport.endpoint_snapshot
    if not manifest.is_absolute() or not output.is_absolute() or not freeze_path.is_absolute() or not qualification_path.is_absolute():
        raise RunnerError("stage=runner: manifest、output、freeze、qualification 必须为绝对路径")
    _validate_runtime_manifest(manifest, root)
    try:
        freeze = verify_freeze(root, freeze_path, snapshot)
    except FreezeError as error:
        raise RunnerError("stage=freeze: freeze 校验失败") from error
    from toolchoice_live_gate import LiveGateError, validate_live_gate
    try:
        qualification = validate_live_gate(root, freeze_path, qualification_path, snapshot)
    except (LiveGateError, OSError) as error:
        raise RunnerError("stage=live_gate: qualification 校验失败") from error
    items = _load_manifest(manifest)
    if tuple(_item_id(item) for item in items) != tuple(freeze["ids"]):
        raise RunnerError("stage=manifest: manifest 顺序或 frozen IDs 不匹配")
    transport_audit = _transport_audit(transport)
    if dict(_qualification_audit(qualification_path)) != transport_audit:
        raise RunnerError("stage=live_gate: qualification 与 full transport 配置漂移")
    return root, snapshot, freeze, items, qualification, transport_audit


def _run_identity(snapshot: str, freeze_path: Path, qualification: str, audit: Mapping[str, object]) -> dict[str, object]:
    return {
        "snapshot": snapshot,
        "freeze_sha256": hashlib.sha256(freeze_path.read_bytes()).hexdigest(),
        "qualification_sha256": qualification,
        "manifest_sha256": MANIFEST_SHA256,
        "model": MODELS[0],
        "openai_sdk": LIVE_OPENAI_SDK,
        "httpx": LIVE_HTTPX_SDK,
        "audit_config": dict(audit),
        "concurrency": CONCURRENCY,
        "pair_slots": PAIR_SLOTS,
        "max_attempts": MAX_ATTEMPTS,
        "max_unknown_total": MAX_UNKNOWN_TOTAL,
        "max_unknown_consecutive": MAX_UNKNOWN_CONSECUTIVE,
    }


def _prepare_state(output: Path, identity: Mapping[str, object], items: tuple[Mapping[str, object], ...]) -> tuple[_Checkpoints, Mapping[str, object] | None]:
    output.mkdir(parents=True, exist_ok=True)
    prior = _validate_prior_results(output)
    identity_path = output / "run_identity.json"
    if identity_path.exists():
        try:
            if json.loads(identity_path.read_text(encoding="utf-8")) != identity:
                raise RunnerError("stage=resume: snapshot/freeze/config/manifest/model/concurrency drift")
        except (OSError, json.JSONDecodeError) as error:
            raise RunnerError("stage=resume: run identity 非法") from error
    else:
        _atomic_json(identity_path, identity)
    checkpoints = _Checkpoints(output / "checkpoints", identity)
    if checkpoints.has_blocking_terminal():
        raise RunnerError("stage=resume: global hard-stop terminal 禁止继续运行")
    _validate_item_artifacts(output / "items", identity, set(_item_id(item) for item in items))
    return checkpoints, prior


def _terminal_metrics(checkpoints: _Checkpoints) -> tuple[int, int]:
    terminals = [state for state in checkpoints.states.values() if state.get("status") == "terminal"]
    extra = sum(
        max(len(state["result"].get("attempts", [])) - 1, 0)
        for state in terminals
        if isinstance(state.get("result"), Mapping)
    )
    return len(terminals), extra


def _validate_prior_item_contents(output: Path, identity: Mapping[str, object], records: list[dict[str, object]]) -> None:
    for record in records:
        item_id = record["item_id"]
        path = output / "items" / f"{item_id}.json"
        try:
            observed = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise RunnerError("stage=resume: item artifact 无法读取") from error
        expected = {"identity": dict(identity), "status": "complete", **record}
        if observed != expected:
            raise RunnerError("stage=resume: item artifact 与 checkpoint 不一致")


def _validate_prior_success(prior: Mapping[str, object] | None, output: Path, identity: Mapping[str, object], items: tuple[Mapping[str, object], ...], checkpoints: _Checkpoints) -> Mapping[str, object] | None:
    if prior is None or prior.get("ok") is not True:
        return None
    records = _records_from_checkpoints(items, checkpoints)
    logical, extra = _terminal_metrics(checkpoints)
    expected = {
        "identity": dict(identity), "snapshot": identity["snapshot"], "smoke": False,
        "records": records, "actual_logical_submissions": logical,
        "extra_attempts": extra, "unknown_logical_submissions": _unknown_terminal_count(checkpoints), "planned_max_logical_requests": FROZEN_IDS * 4,
        "configured_http_cap": CONCURRENCY,
    }
    highwater = prior.get("adapter_in_flight_highwater")
    if any(prior.get(key) != value for key, value in expected.items()):
        raise RunnerError("stage=resume: success results 与 identity/checkpoints 不一致")
    if len(records) != FROZEN_IDS or type(highwater) is not int or not 0 <= highwater <= CONCURRENCY:
        raise RunnerError("stage=resume: success results 数量或 highwater 非法")
    _validate_prior_item_contents(output, identity, records)
    return prior


def _prior_extra_attempts(checkpoints: _Checkpoints) -> int:
    return sum(
        max(len(state["result"].get("attempts", [])) - 1, 0)
        for state in checkpoints.states.values()
        if isinstance(state.get("result"), Mapping)
    )


def _unknown_terminal_count(checkpoints: _Checkpoints) -> int:
    return sum(
        state.get("result", {}).get("transport_terminal", {}).get("outcome") == "unknown"
        for state in checkpoints.states.values()
        if isinstance(state.get("result"), Mapping)
    )


def _restore_fingerprints(checkpoints: _Checkpoints, tracker: _HttpTracker) -> None:
    for state in checkpoints.states.values():
        result = state.get("result")
        response = result.get("response") if isinstance(result, Mapping) else None
        if not isinstance(response, Mapping):
            continue
        _response_model(response)
        tracker.observe_fingerprint(_fingerprint(response))


def _schedule_pairs(items: tuple[Mapping[str, object], ...], transport: Transport, checkpoints: _Checkpoints, snapshot: str) -> tuple[_HttpTracker, str | None]:
    planned_max = FROZEN_IDS * len(ARMS) * 2
    tracker = _HttpTracker(int(planned_max * MAX_EXTRA_ATTEMPT_RATE), _prior_extra_attempts(checkpoints))
    _restore_transport_sequence(checkpoints, tracker)
    _restore_fingerprints(checkpoints, tracker)
    pending_items = tuple(item for item in items if not _pair_complete(item, checkpoints))
    stop_reason: str | None = None
    with ThreadPoolExecutor(max_workers=PAIR_SLOTS) as pool:
        pending = {pool.submit(_run_pair, transport, tracker, checkpoints, item, snapshot): item for item in pending_items[:PAIR_SLOTS]}
        next_index = PAIR_SLOTS
        while pending:
            future = next(as_completed(pending))
            pending.pop(future)
            try:
                future.result()
            except UnknownOutcome:
                stop_reason = "unknown_outcome"
            except GlobalHardStop:
                stop_reason = "global_hard_stop"
            if stop_reason is None and tracker.reason() is not None:
                stop_reason = "global_hard_stop"
            if stop_reason is None and next_index < len(pending_items):
                item = pending_items[next_index]
                pending[pool.submit(_run_pair, transport, tracker, checkpoints, item, snapshot)] = item
                next_index += 1
    return tracker, stop_reason


def _finalize(output: Path, identity: Mapping[str, object], items: tuple[Mapping[str, object], ...], checkpoints: _Checkpoints, tracker: _HttpTracker, stop_reason: str | None, smoke: bool) -> Mapping[str, object]:
    records = _records_from_checkpoints(items, checkpoints)
    _write_item_artifacts(output / "items", identity, records)
    terminals = [state for state in checkpoints.states.values() if state.get("status") == "terminal"]
    actual_logical_submissions = len(terminals)
    unknown_logical_submissions = _unknown_terminal_count(checkpoints)
    extra_attempts = sum(max(len(state.get("result", {}).get("attempts", [])) - 1, 0) for state in terminals if isinstance(state.get("result"), Mapping))
    planned_max = FROZEN_IDS * len(ARMS) * 2
    base = {"identity": dict(identity), "snapshot": identity["snapshot"], "smoke": smoke, "records": records, "actual_logical_submissions": actual_logical_submissions, "extra_attempts": extra_attempts, "unknown_logical_submissions": unknown_logical_submissions, "planned_max_logical_requests": planned_max, "configured_http_cap": CONCURRENCY, "adapter_in_flight_highwater": tracker.highwater}
    if stop_reason is not None:
        artifact = {"ok": False, "reason": stop_reason, **base}
        _atomic_json(output / "results.json", artifact)
        raise RunnerError("stage=archive: unknown 或 global drift，禁止自动继续")
    if tracker.highwater > CONCURRENCY or extra_attempts > planned_max * MAX_EXTRA_ATTEMPT_RATE:
        artifact = {"ok": False, "reason": "schedule_or_retry_limit", **base}
        _atomic_json(output / "results.json", artifact)
        raise RunnerError("stage=retry: 并发或额外 attempts 超过 hard stop")
    if smoke:
        artifact = {"ok": False, "reason": "smoke_complete_not_full_result", **base}
        _atomic_json(output / "results.json", artifact)
        return artifact
    if len(records) != FROZEN_IDS:
        artifact = {"ok": False, "reason": "incomplete", **base}
        _atomic_json(output / "results.json", artifact)
        raise RunnerError("stage=runner: 只有 1162 complete item records 才可写 ok=true")
    artifact = {"ok": True, **base}
    _atomic_json(output / "results.json", artifact)
    return artifact


def run_full(
    manifest: Path,
    output: Path,
    transport: Transport,
    freeze_path: Path,
    qualification_path: Path,
    *,
    smoke: bool = False,
) -> Mapping[str, object]:
    if not output.is_absolute():
        raise RunnerError("stage=lock: output 必须为绝对路径")
    lock_path = output.parent / ".toolchoice-full.lock"
    try:
        with exclusive_run_lock(lock_path):
            _, snapshot, _, frozen_items, qualification, audit = _validated_inputs(
                manifest, output, transport, freeze_path, qualification_path
            )
            identity = _run_identity(snapshot, freeze_path, qualification, audit)
            checkpoints, prior = _prepare_state(output, identity, frozen_items)
            selected = frozen_items[:50] if smoke else frozen_items
            completed = _validate_prior_success(
                prior, output, identity, frozen_items, checkpoints
            )
            if completed is not None:
                return completed
            tracker, stop_reason = _schedule_pairs(
                selected, transport, checkpoints, snapshot
            )
            return _finalize(
                output, identity, selected, checkpoints, tracker, stop_reason, smoke
            )
    except RunLockError as error:
        raise RunnerError(str(error)) from error


def main() -> None:
    parser = argparse.ArgumentParser(description="运行 ToolChoice 全量实验；凭证优先环境变量，缺失时读取 macOS Keychain；输出和 freeze 必须为绝对路径。")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--freeze", type=Path, required=True)
    parser.add_argument("--qualification", type=Path, required=True)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    if not args.manifest.is_absolute() or not args.output.is_absolute() or not args.freeze.is_absolute() or not args.qualification.is_absolute():
        parser.error("stage=runner: --manifest、--output、--freeze 和 --qualification 必须为绝对路径")
    run_full(
        args.manifest,
        args.output,
        ResponsesTransport.from_environment(),
        args.freeze,
        args.qualification,
        smoke=args.smoke,
    )


if __name__ == "__main__":
    main()
