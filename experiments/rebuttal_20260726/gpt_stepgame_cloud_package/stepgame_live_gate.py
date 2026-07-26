"""Strict evidence gate for a pinned StepGame live campaign."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Mapping, Sequence


class LiveGateError(RuntimeError):
    """Qualification evidence is absent, noncanonical, or inconsistent."""


def _error(message: str) -> LiveGateError:
    return LiveGateError(f"stage=qualification_gate: {message}")


def _object(path: Path) -> dict[str, object]:
    try:
        raw = path.read_bytes()
        value = json.loads(raw)
        canonical = (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
    except (OSError, json.JSONDecodeError, ValueError) as error:
        raise _error(f"path={path}: unreadable JSON") from error
    if not isinstance(value, dict):
        raise _error(f"path={path}: object required")
    if raw != canonical:
        raise _error(f"path={path}: noncanonical JSON")
    return value


def _number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


def _capacity_ok(candidate: object, highwater: object, attempts: object, transients: object, failures: object) -> bool:
    if not isinstance(candidate, int) or isinstance(candidate, bool):
        return False
    if not isinstance(highwater, int) or isinstance(highwater, bool):
        return False
    if not isinstance(attempts, int) or isinstance(attempts, bool) or attempts < 1:
        return False
    if not isinstance(transients, int) or isinstance(transients, bool):
        return False
    return isinstance(failures, list) and not failures and transients / attempts <= 0.15 and highwater == candidate


def _attempt_totals(audit_path: Path, attempts: object, key: object) -> tuple[int, int, str]:
    if not isinstance(attempts, list) or not 1 <= len(attempts) <= 3:
        raise _error(f"audit={audit_path.name}: retry count invalid")
    transients = 0
    for attempt_index, attempt in enumerate(attempts):
        required = {
            "latency_ms", "status", "error", "idempotency_key",
            "task_protocol_valid", "task_protocol_error",
        }
        if not isinstance(attempt, dict) or not required.issubset(attempt) or set(attempt) - (required | {"raw_response"}):
            raise _error(f"audit={audit_path.name}: attempt schema mismatch")
        expected_statuses = {"transient"} if attempt_index < len(attempts) - 1 else {"complete", "transient"}
        if not _number(attempt["latency_ms"]) or attempt["status"] not in expected_statuses or not isinstance(attempt["error"], (str, type(None))) or attempt["idempotency_key"] != key:
            raise _error(f"audit={audit_path.name}: attempt invalid")
        protocol_valid, protocol_error = attempt["task_protocol_valid"], attempt["task_protocol_error"]
        if attempt["status"] == "complete":
            if not isinstance(protocol_valid, bool) or protocol_error is not None and not isinstance(protocol_error, str):
                raise _error(f"audit={audit_path.name}: task protocol metadata invalid")
            if protocol_valid is (protocol_error is not None):
                raise _error(f"audit={audit_path.name}: task protocol validity/error mismatch")
        elif protocol_valid is not None or protocol_error is not None:
            raise _error(f"audit={audit_path.name}: noncomplete attempt has task protocol metadata")
        transients += int(attempt["status"] == "transient")
    return len(attempts), transients, attempts[-1]["status"]


def _audit_record(audit_path: Path, candidate: int, count: int, selected: Sequence[Mapping[str, object]], endpoint_snapshot: str, models: Sequence[str], stages: Sequence[str]) -> tuple[int, str, int, int, str, int]:
    from stepgame_campaign import stable_idempotency_key
    from stepgame_qualification import _stage_request, _task_protocol_outcome, _validate_response

    audit = _object(audit_path)
    expected_keys = {"candidate", "logical_index", "item_id", "model", "stage", "endpoint_snapshot", "request", "idempotency_key", "attempts"}
    if set(audit) != expected_keys:
        raise _error(f"candidate={candidate} audit={audit_path.name}: schema mismatch")
    index, request, key = audit["logical_index"], audit["request"], audit["idempotency_key"]
    if audit["candidate"] != candidate or not isinstance(index, int) or isinstance(index, bool) or index < 0 or index >= count:
        raise _error(f"candidate={candidate} audit={audit_path.name}: candidate/index mismatch")
    if audit_path.name != f"{index:04d}.json":
        raise _error(f"candidate={candidate} audit={audit_path.name}: filename/index mismatch")
    expected_model = models[(index // len(stages)) % len(models)]
    expected_stage = stages[index % len(stages)]
    item = selected[index]
    expected_request = _stage_request(item, expected_model, expected_stage)
    expected_key = stable_idempotency_key(f"{item['id']}:candidate:{candidate}:logical:{index}", expected_model, "qualification", expected_stage, endpoint_snapshot, expected_request)
    if audit["item_id"] != item["id"] or audit["model"] != expected_model or audit["stage"] != expected_stage or audit["endpoint_snapshot"] != endpoint_snapshot or request != expected_request or key != expected_key:
        raise _error(f"candidate={candidate} audit={audit_path.name}: item/model/stage/request mismatch")
    attempt_count, transient_count, final_status = _attempt_totals(audit_path, audit["attempts"], key)
    task_failure = 0
    if final_status == "complete":
        final = audit["attempts"][-1]
        raw_response = final.get("raw_response")
        if final["status"] != "complete" or not isinstance(raw_response, dict) or (raw_response.get("object") != "response" and raw_response.get("type") != "response") or raw_response.get("model") != expected_model or raw_response.get("status") != "completed":
            raise _error(f"candidate={candidate} audit={audit_path.name}: completed response invalid")
        try:
            _validate_response(raw_response, item, expected_model, expected_stage)
            computed_valid, computed_error = _task_protocol_outcome(raw_response, item, expected_stage)
        except Exception as error:
            raise _error(f"candidate={candidate} audit={audit_path.name}: completed response invalid") from error
        if final["task_protocol_valid"] is not computed_valid or final["task_protocol_error"] != computed_error:
            raise _error(f"candidate={candidate} audit={audit_path.name}: task protocol evidence mismatch")
        task_failure = int(not computed_valid)
    return index, str(key), attempt_count, transient_count, final_status, task_failure


def _audits(path: Path, rounds: Sequence[Mapping[str, object]], endpoint_snapshot: str, models: Sequence[str], stages: Sequence[str], manifest_path: Path, source_dir: Path) -> None:
    from stepgame_campaign import load_and_gate_manifest
    from stepgame_qualification import _selected

    items = load_and_gate_manifest(manifest_path, source_dir)
    seen_keys = frozenset()
    for round_value in rounds:
        candidate = round_value["candidate"]
        count = round_value["logical_requests"]
        files = sorted((path.parent / "qualification_requests" / f"c{candidate}").glob("*.json"))
        if not isinstance(candidate, int) or isinstance(candidate, bool) or not isinstance(count, int) or isinstance(count, bool) or len(files) != count:
            raise _error(f"candidate={candidate}: audit file count mismatch")
        indices = frozenset()
        attempts_total = transient_total = 0
        task_failures = 0
        final_statuses: tuple[str, ...] = ()
        selected = _selected(items, candidate)
        for audit_path in files:
            index, key, attempt_count, transient_count, final_status, task_failure = _audit_record(audit_path, candidate, count, selected, endpoint_snapshot, models, stages)
            if index in indices:
                raise _error(f"candidate={candidate} audit={audit_path.name}: duplicate index")
            if key in seen_keys:
                raise _error(f"candidate={candidate} audit={audit_path.name}: duplicate idempotency key")
            indices, seen_keys = indices | {index}, seen_keys | {key}
            attempts_total, transient_total = attempts_total + attempt_count, transient_total + transient_count
            task_failures += task_failure
            final_statuses += (final_status,)
        if indices != set(range(count)) or round_value["attempts"] != attempts_total or round_value["transient_attempts"] != transient_total or round_value["task_protocol_failures"] != task_failures:
            raise _error(f"candidate={candidate}: audit totals mismatch")
        if round_value["ok"] and any(status != "complete" for status in final_statuses):
            raise _error(f"candidate={candidate}: successful round contains noncomplete final attempt")
        failures = round_value["final_failures"]
        if not isinstance(failures, list) or not all(isinstance(value, str) for value in failures) or len(failures) != sum(status == "transient" for status in final_statuses):
            raise _error(f"candidate={candidate}: final failure evidence mismatch")


def validate_qualification(path: Path, endpoint_snapshot: str, concurrency: int, models: Sequence[str], candidates: Sequence[int], stages: Sequence[str], pinned_manifest: Path, source_dir: Path, freeze_path: Path, qualification_code_path: Path) -> str:
    artifact = _object(path)
    round_keys = {"candidate", "logical_requests", "attempts", "transient_attempts", "transient_rate", "task_protocol_failures", "task_protocol_failure_rate", "p99_ms", "highwater", "stage_model_coverage", "final_failures", "ok"}
    top_keys = round_keys | {"rounds", "models", "protocol", "code", "endpoint_snapshot", "manifest_sha256", "qualification_ladder", "freeze_sha256", "qualification_code_sha256"}
    if set(artifact) != top_keys or artifact.get("ok") is not True or artifact.get("endpoint_snapshot") != endpoint_snapshot or artifact.get("models") != list(models) or artifact.get("protocol") != "stepgame-v2" or artifact.get("code") != "stepgame_qualification":
        raise _error("artifact schema, ok flag, endpoint, or models invalid")
    if artifact.get("manifest_sha256") != hashlib.sha256(pinned_manifest.read_bytes()).hexdigest() or artifact.get("qualification_ladder") != list(candidates) or artifact.get("freeze_sha256") != hashlib.sha256(freeze_path.read_bytes()).hexdigest() or artifact.get("qualification_code_sha256") != hashlib.sha256(qualification_code_path.read_bytes()).hexdigest():
        raise _error("pinned manifest, ladder, freeze, or qualification code mismatch")
    candidate = artifact.get("candidate")
    if not isinstance(candidate, int) or isinstance(candidate, bool) or candidate not in candidates or candidate != concurrency:
        raise _error("candidate must be approved and equal concurrency")
    if artifact.get("logical_requests") != candidate or artifact.get("highwater") != candidate or artifact.get("final_failures") != [] or not _number(artifact.get("transient_rate")) or artifact["transient_rate"] > 0.15 or not _number(artifact.get("task_protocol_failure_rate")):
        raise _error("capacity, failures, or transient rate invalid")
    coverage = artifact.get("stage_model_coverage")
    expected_coverage = {f"{model}:{stage}" for model in models for stage in stages}
    if not isinstance(coverage, dict) or set(coverage) != expected_coverage or any(not isinstance(value, int) or isinstance(value, bool) or value <= 0 for value in coverage.values()):
        raise _error("stage/model coverage invalid")
    rounds = artifact.get("rounds")
    if not isinstance(rounds, list) or not rounds or not all(isinstance(value, dict) and set(value) == round_keys for value in rounds):
        raise _error("rounds schema invalid")
    if tuple(value["candidate"] for value in rounds) != tuple(candidates[:len(rounds)]) or rounds[-1] != {key: artifact[key] for key in round_keys}:
        raise _error("round tier sequence or final round mismatch")
    for round_value in rounds:
        round_candidate = round_value["candidate"]
        expected_coverage = {
            f"{model}:{stage}": sum(
                1
                for index in range(round_candidate)
                if models[(index // len(stages)) % len(models)] == model and stages[index % len(stages)] == stage
            )
            for model in models for stage in stages
        }
        rate = round_value["transient_rate"]
        attempts, transients = round_value["attempts"], round_value["transient_attempts"]
        task_failures, task_rate = round_value["task_protocol_failures"], round_value["task_protocol_failure_rate"]
        failures = round_value["final_failures"]
        capacity_ok = _capacity_ok(round_candidate, round_value["highwater"], attempts, transients, failures)
        if not isinstance(round_candidate, int) or isinstance(round_candidate, bool) or round_value["logical_requests"] != round_candidate or not isinstance(round_value["highwater"], int) or isinstance(round_value["highwater"], bool) or not 0 <= round_value["highwater"] <= round_candidate or not isinstance(round_value["ok"], bool) or round_value["ok"] is not capacity_ok or not _number(round_value["p99_ms"]) or round_value["p99_ms"] < 0 or not isinstance(attempts, int) or isinstance(attempts, bool) or attempts < round_candidate or not isinstance(transients, int) or isinstance(transients, bool) or transients < 0 or transients > attempts or not _number(rate) or abs(rate - transients / attempts) > 1e-12 or not isinstance(task_failures, int) or isinstance(task_failures, bool) or task_failures < 0 or task_failures > round_candidate or not _number(task_rate) or abs(task_rate - task_failures / round_candidate) > 1e-12 or round_value["stage_model_coverage"] != expected_coverage or sum(expected_coverage.values()) != round_candidate or not isinstance(failures, list):
            raise _error("round capacity, rate, coverage, or failure fields invalid")
    _audits(path, rounds, endpoint_snapshot, models, stages, pinned_manifest, source_dir)
    return hashlib.sha256(path.read_bytes()).hexdigest()
