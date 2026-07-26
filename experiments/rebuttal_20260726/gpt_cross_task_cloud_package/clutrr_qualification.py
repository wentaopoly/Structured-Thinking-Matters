#!/usr/bin/env python3
"""Live mixed-shape 256→128→64 client-concurrency qualification."""
from __future__ import annotations

import argparse
import concurrent.futures
from dataclasses import dataclass
import json
import math
from pathlib import Path
from threading import Barrier, BrokenBarrierError, Lock
import time
from typing import Mapping, Sequence

from clutrr_campaign import (
    GlobalHardStop,
    MODELS,
    PROTOCOL,
    TURN1_MAX_OUTPUT_TOKENS,
    TURN2_MAX_OUTPUT_TOKENS,
    _environment,
    _error_kind,
    _code_hashes,
    _output_text,
    _request_outcome_may_be_unknown,
    _response_dump,
    _tool_graph,
)
from clutrr_common import ErrorClass, canonical_sha256, durable_json, sha256_file, stabilize_run_tree
from clutrr_concurrency import HalfOpenTickTracker
from clutrr_manifest import build_qualification_manifest
from clutrr_protocol import (
    KINSHIP_GRAPH_TOOL,
    ProtocolFormatError,
    build_direct_prompt,
    build_gold_prompt,
    build_graph_turn1_prompt,
    build_prose_turn1_prompt,
    build_turn2_prompt,
    materialize_prose,
    parse_ontology_answer,
    parse_prose_inventory,
    validate_visible_graph,
)
from clutrr_source import validate_frozen_artifacts


QUALIFICATION_CANDIDATES = (256, 128, 64)
CALL_TYPES = (
    "Direct1",
    "Gold1",
    "Prose2_T1",
    "Prose2_T2",
    "Structured2_T1",
    "Structured2_T2",
)
QUALIFICATION_TIMEOUT_SECONDS = 480


@dataclass(frozen=True)
class QualificationResult:
    candidate: int
    passed: bool
    reason: str
    event_ids: tuple[int, ...]


def assess_candidate(
    candidate: int,
    *,
    tracker_highwater: int,
    max_overlap: int,
    known_retry_rate: float,
    rate_error_rate: float,
    p99_seconds: float,
    event_ids: Sequence[int],
    unknown_count: int = 0,
) -> QualificationResult:
    if candidate not in QUALIFICATION_CANDIDATES:
        raise ValueError("candidate must be 256, 128, or 64")
    if unknown_count:
        return QualificationResult(candidate, False, "unknown_request_hard_stop", tuple(event_ids))
    passed = (
        tracker_highwater == candidate
        and max_overlap == candidate
        and known_retry_rate <= 0.02
        and rate_error_rate <= 0.02
        and p99_seconds <= 90
    )
    return QualificationResult(
        candidate,
        passed,
        "passed" if passed else "qualification_gate_failed",
        tuple(event_ids),
    )


def next_candidate(
    history: Sequence[int],
    error_class: ErrorClass,
    event_ids: Sequence[int],
) -> tuple[int, tuple[int, ...]]:
    if error_class is not ErrorClass.FALLBACK_ELIGIBLE:
        raise RuntimeError("only durable fallback-eligible errors permit downgrade")
    current = list(history)
    if current == [256]:
        return 128, tuple(event_ids)
    if current == [256, 128]:
        return 64, tuple(event_ids)
    raise ValueError("no permitted concurrency downgrade remains")


def select_qualification_records(
    base: Sequence[Mapping[str, object]],
    *,
    models: Sequence[str],
    candidate: int,
) -> list[dict[str, object]]:
    if candidate not in QUALIFICATION_CANDIDATES:
        raise ValueError("candidate must be 256, 128, or 64")
    records = build_qualification_manifest(base, models=models)
    grouped: dict[tuple[str, str], list[dict[str, object]]] = {}
    for raw_record in records:
        record = dict(raw_record)
        key = (str(record["model"]), str(record["call_type"]))
        grouped.setdefault(key, []).append(record)
    expected = {(model, call_type) for model in models for call_type in CALL_TYPES}
    if set(grouped) != expected:
        raise ValueError("qualification records do not cover every model/call shape")
    selected: list[dict[str, object]] = []
    round_index = 0
    keys = sorted(grouped)
    while len(selected) < candidate:
        advanced = False
        for key in keys:
            values = grouped[key]
            if round_index < len(values) and len(selected) < candidate:
                selected.append(values[round_index])
                advanced = True
        if not advanced:
            raise ValueError("base manifest is too small for nonrepeating qualification")
        round_index += 1
    return selected


def _base_request(model: str, prompt: str, max_output_tokens: int) -> dict[str, object]:
    return {
        "model": model,
        "input": prompt,
        "reasoning": {"effort": "high"},
        "max_output_tokens": max_output_tokens,
    }


def _fixture_hash(record: Mapping[str, object], state: str) -> str:
    fixture = {
        "fixture_id": record["fixture_id"],
        "base_item_id": record["base_item_id"],
        "model": record["model"],
        "call_type": record["call_type"],
        "offline_turn1_state": state,
    }
    return canonical_sha256(fixture)


def qualification_request(
    record: Mapping[str, object],
    items_by_id: Mapping[str, Mapping[str, object]],
) -> dict[str, object]:
    model = record.get("model")
    call_type = record.get("call_type")
    item = items_by_id.get(str(record.get("base_item_id")))
    if model not in MODELS or call_type not in CALL_TYPES or item is None:
        raise ValueError("qualification record has invalid model/call type/base item")
    story, query, edges = item.get("story"), item.get("query"), item.get("selected_edges")
    if not isinstance(story, str) or not isinstance(query, Mapping) or not isinstance(edges, list):
        raise ValueError("qualification base item lacks story/query/selected_edges")
    if call_type == "Direct1":
        return _base_request(model, build_direct_prompt(story, query), TURN2_MAX_OUTPUT_TOKENS)
    if call_type == "Gold1":
        return _base_request(model, build_gold_prompt(edges, query), TURN2_MAX_OUTPUT_TOKENS)
    if call_type == "Prose2_T1":
        return _base_request(model, build_prose_turn1_prompt(story), TURN1_MAX_OUTPUT_TOKENS)
    if call_type == "Structured2_T1":
        request = _base_request(
            model,
            build_graph_turn1_prompt(story),
            TURN1_MAX_OUTPUT_TOKENS,
        )
        return {
            **request,
            "tools": [KINSHIP_GRAPH_TOOL],
            "tool_choice": {"type": "function", "name": "KinshipGraph"},
        }
    state = record.get("offline_turn1_state")
    if not isinstance(state, str) or _fixture_hash(record, state) != record.get(
        "offline_t2_fixture_sha256"
    ):
        raise ValueError("offline Turn-2 fixture hash drift")
    prompt = build_turn2_prompt(query) + f"\n\nTurn 1 state:\n{state}"
    return _base_request(model, prompt, TURN2_MAX_OUTPUT_TOKENS)


def _protocol_status(
    call_type: str,
    raw: Mapping[str, object],
    item: Mapping[str, object],
) -> str:
    try:
        if call_type == "Structured2_T1":
            validate_visible_graph(_tool_graph(raw), item["selected_edges"])
        elif call_type == "Prose2_T1":
            validate_visible_graph(
                parse_prose_inventory(_output_text(raw)),
                item["selected_edges"],
            )
        else:
            parse_ontology_answer(_output_text(raw))
    except ProtocolFormatError:
        return "item_protocol_incorrect"
    return "valid"


def _percentile_99(seconds: Sequence[float]) -> float:
    if not seconds:
        return float(QUALIFICATION_TIMEOUT_SECONDS)
    ordered = sorted(seconds)
    return ordered[max(0, math.ceil(0.99 * len(ordered)) - 1)]


def _max_overlap(intervals: Sequence[tuple[int, int]]) -> int:
    events = [(start, 1) for start, _ in intervals] + [(end, -1) for _, end in intervals]
    active = 0
    highwater = 0
    for _, delta in sorted(events, key=lambda event: (event[0], -event[1])):
        active += delta
        highwater = max(highwater, active)
    return highwater


def _prepare_candidate(
    directory: Path,
    *,
    manifest_hash: str,
    endpoint: str,
    endpoint_snapshot: str,
    candidate: int,
    records: Sequence[Mapping[str, object]],
) -> None:
    directory.mkdir(parents=True, exist_ok=False)
    durable_json(
        directory / "run.json",
        {
            "candidate": candidate,
            "client_concurrency_only": True,
            "manifest_sha256": manifest_hash,
            "endpoint": endpoint,
            "endpoint_snapshot": endpoint_snapshot,
            "protocol_sha256": canonical_sha256(PROTOCOL),
            "code_sha256": _code_hashes(),
            "n_calls": len(records),
            "created_at": time.time(),
        },
    )
    durable_json(directory / "qualification_plan.json", [dict(record) for record in records])
    for event_id, record in enumerate(records, start=1):
        durable_json(
            directory / "calls" / f"{event_id:04d}.json",
            {
                "event_id": event_id,
                "status": "prepared",
                "record": dict(record),
            },
        )


def run_candidate(
    base: Sequence[Mapping[str, object]],
    *,
    manifest_hash: str,
    output: Path,
    candidate: int,
) -> dict[str, object]:
    from openai import DefaultHttpxClient, OpenAI
    import httpx

    environment = _environment()
    records = select_qualification_records(base, models=MODELS, candidate=candidate)
    items_by_id = {str(item["example_id"]): item for item in base}
    requests = [qualification_request(record, items_by_id) for record in records]
    _prepare_candidate(
        output,
        manifest_hash=manifest_hash,
        endpoint=environment.base_url,
        endpoint_snapshot=environment.endpoint_snapshot,
        candidate=candidate,
        records=records,
    )
    tracker = HalfOpenTickTracker(candidate)
    start_barrier = Barrier(candidate)
    progress_lock = Lock()
    completed = 0

    def execute(index: int) -> dict[str, object]:
        nonlocal completed
        event_id = index + 1
        record = records[index]
        request = requests[index]
        idempotency_key = canonical_sha256({
            "endpoint_snapshot": environment.endpoint_snapshot,
            "fixture_id": record["fixture_id"],
            "request": request,
        })
        wire_request = {
            **request,
            "extra_headers": {"Idempotency-Key": idempotency_key},
        }
        path = output / "calls" / f"{event_id:04d}.json"
        started = {
            "event_id": event_id,
            "status": "request_started",
            "record": dict(record),
            "request": wire_request,
            "request_started_at": time.time(),
        }
        durable_json(path, started)
        entered_ns: int | None = None
        try:
            start_barrier.wait(timeout=120)
            with tracker.tick():
                entered_ns = time.monotonic_ns()
                response = client.responses.create(
                    **wire_request,
                    timeout=QUALIFICATION_TIMEOUT_SECONDS,
                )
            exited_ns = time.monotonic_ns()
            raw = _response_dump(response)
            if raw["model"] != record["model"]:
                terminal = {
                    **started,
                    "status": "global_hard_stop",
                    "api_enter_ns": entered_ns,
                    "api_exit_ns": exited_ns,
                    "error": (
                        f"response model mismatch: expected {record['model']}, "
                        f"got {raw['model']}"
                    ),
                    "rejected_response": raw,
                }
            else:
                terminal = {
                    **started,
                    "status": "response",
                    "api_enter_ns": entered_ns,
                    "api_exit_ns": exited_ns,
                    "protocol_status": _protocol_status(
                        str(record["call_type"]),
                        raw,
                        items_by_id[str(record["base_item_id"])],
                    ),
                    "response": raw,
                }
        except BrokenBarrierError as error:
            exited_ns = time.monotonic_ns()
            terminal = {
                **started,
                "status": "fallback_eligible",
                "api_enter_ns": entered_ns,
                "api_exit_ns": exited_ns,
                "error_type": type(error).__name__,
                "error": str(error),
            }
        except BaseException as error:
            exited_ns = time.monotonic_ns()
            status = (
                "unknown_request_hard_stop"
                if _request_outcome_may_be_unknown(error)
                else _error_kind(error)
            )
            terminal = {
                **started,
                "status": status,
                "api_enter_ns": entered_ns,
                "api_exit_ns": exited_ns,
                "status_code": getattr(error, "status_code", None),
                "error_type": type(error).__name__,
                "error": str(error).replace(environment.api_key, "[REDACTED]"),
            }
        durable_json(path, terminal)
        with progress_lock:
            completed += 1
            if completed % 16 == 0 or completed == candidate:
                print(f"qualification c{candidate}: {completed}/{candidate}", flush=True)
        return terminal

    limits = httpx.Limits(
        max_connections=candidate,
        max_keepalive_connections=candidate,
    )
    http_client = DefaultHttpxClient(limits=limits)
    try:
        with OpenAI(
            base_url=environment.base_url,
            api_key=environment.api_key,
            timeout=QUALIFICATION_TIMEOUT_SECONDS,
            max_retries=0,
            http_client=http_client,
        ) as client:
            with concurrent.futures.ThreadPoolExecutor(max_workers=candidate) as pool:
                terminals = list(pool.map(execute, range(candidate)))
    finally:
        http_client.close()
    intervals = [
        (int(event["api_enter_ns"]), int(event["api_exit_ns"]))
        for event in terminals
        if isinstance(event.get("api_enter_ns"), int)
        and isinstance(event.get("api_exit_ns"), int)
    ]
    latencies = [(end - start) / 1_000_000_000 for start, end in intervals]
    fallback_count = sum(event["status"] == "fallback_eligible" for event in terminals)
    rate_count = sum(
        event.get("status_code") == 429 or event.get("error_type") == "RateLimitError"
        for event in terminals
    )
    global_count = sum(event["status"] == "global_hard_stop" for event in terminals)
    unknown_count = sum(
        event["status"] in {"request_started", "unknown_request_hard_stop"}
        for event in terminals
    )
    assessment = assess_candidate(
        candidate,
        tracker_highwater=tracker.highwater,
        max_overlap=_max_overlap(intervals),
        known_retry_rate=fallback_count / candidate,
        rate_error_rate=rate_count / candidate,
        p99_seconds=_percentile_99(latencies),
        event_ids=range(1, candidate + 1),
        unknown_count=unknown_count,
    )
    reason = (
        "global_hard_stop"
        if global_count
        else "unknown_request_hard_stop"
        if unknown_count
        else assessment.reason
    )
    report = {
        "candidate": candidate,
        "passed": assessment.passed and not global_count,
        "reason": reason,
        "endpoint": environment.base_url,
        "endpoint_snapshot": environment.endpoint_snapshot,
        "manifest_sha256": manifest_hash,
        "protocol_sha256": canonical_sha256(PROTOCOL),
        "code_sha256": _code_hashes(),
        "client_concurrency_only": True,
        "tracker_highwater": tracker.highwater,
        "tracker_replay": HalfOpenTickTracker.replay(tracker.trace()),
        "max_overlap": _max_overlap(intervals),
        "fallback_error_rate": fallback_count / candidate,
        "rate_error_rate": rate_count / candidate,
        "p99_seconds": _percentile_99(latencies),
        "global_hard_stop_count": global_count,
        "unknown_count": unknown_count,
        "protocol_incorrect_count": sum(
            event.get("protocol_status") == "item_protocol_incorrect" for event in terminals
        ),
        "status_counts": {
            status: sum(event["status"] == status for event in terminals)
            for status in sorted({str(event["status"]) for event in terminals})
        },
        "completed_at": time.time(),
    }
    durable_json(output / "qualification_report.json", report)
    return report


def run_ladder(manifest: Path, output: Path) -> int:
    provenance = validate_frozen_artifacts(manifest)
    raw = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(raw, list) or not raw or any(not isinstance(item, Mapping) for item in raw):
        raise GlobalHardStop("qualification manifest must be a nonempty object list")
    base = [dict(item) for item in raw]
    if provenance["mode"] != "dev":
        raise GlobalHardStop("qualification requires the frozen dev manifest")
    if output.exists():
        stabilized = stabilize_run_tree(output)
        if not stabilized["stable"] or any(output.iterdir()):
            raise GlobalHardStop(f"qualification output must be a new stable directory: {output}")
    output.mkdir(parents=True, exist_ok=True)
    reports: list[dict[str, object]] = []
    for candidate in QUALIFICATION_CANDIDATES:
        report = run_candidate(
            base,
            manifest_hash=sha256_file(manifest),
            output=output / f"c{candidate}",
            candidate=candidate,
        )
        reports.append(report)
        if report["reason"] == "global_hard_stop" or report["reason"] == "unknown_request_hard_stop":
            durable_json(output / "ladder.json", {"selected_concurrency": None, "reports": reports})
            raise GlobalHardStop(f"qualification stopped at c{candidate}: {report['reason']}")
        if report["passed"]:
            durable_json(
                output / "ladder.json",
                {"selected_concurrency": candidate, "reports": reports},
            )
            print(f"QUALIFIED_CONCURRENCY={candidate}", flush=True)
            return candidate
    durable_json(output / "ladder.json", {"selected_concurrency": None, "reports": reports})
    raise GlobalHardStop("no concurrency candidate passed 256→128→64 qualification")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    run_ladder(Path(args.manifest).resolve(), Path(args.output).resolve())


if __name__ == "__main__":
    main()
