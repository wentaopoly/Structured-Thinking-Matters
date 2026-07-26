"""Preflight qualification for the frozen StepGame live endpoint."""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from pathlib import Path
from typing import Mapping, Sequence

from stepgame_campaign import (
    CampaignError, CampaignHardStop, CampaignTransientError, CampaignTransport, LIVE_MODELS, _atomic_json,
    _edge_dicts, _query, _request, _response_text, _story_text, _tool_calls, load_and_gate_manifest,
    ResponsesTransport, stable_idempotency_key,
)
from stepgame_protocol import (
    ProtocolFormatError, build_direct_prompt, build_gold_prompt,
    build_prose_turn1_prompt, build_structured_turn1_prompt, build_turn2_prompt,
    materialize_graph, parse_spatial_answer, parse_structured_turn1_calls,
    validate_prose_turn1,
)
from stepgame_freeze import FreezeError, verify_freeze


STAGES = ("Direct", "ProseT1", "ProseT2", "StructuredT1", "StructuredT2", "Gold")
QUALIFICATION_LADDER = (256, 128, 64)
PACKAGE_ROOT = Path(__file__).resolve().parent
DEFAULT_MANIFEST = PACKAGE_ROOT / "data" / "manifests" / "stepgame_test.json"
DEFAULT_ARTIFACT = PACKAGE_ROOT / "results" / "qualification.json"
DEFAULT_SOURCE_DIR = PACKAGE_ROOT / "data" / "source"
DEFAULT_FREEZE_PATH = PACKAGE_ROOT / "data" / "manifests" / "stepgame_freeze.json"


class _WideHelpFormatter(argparse.ArgumentDefaultsHelpFormatter):
    def __init__(self, prog: str) -> None:
        super().__init__(prog, max_help_position=32, width=300)


def _selected(items: Sequence[dict[str, object]], count: int) -> tuple[dict[str, object], ...]:
    k10 = tuple(item for item in items if item["hop"] == 10)
    selected: list[dict[str, object]] = []
    for index in range(count):
        pool = k10 if k10 and index % 4 == 0 else items
        selected.append(pool[index % len(pool)])
    return tuple(selected)


def _stage_request(item: Mapping[str, object], model: str, stage: str) -> dict[str, object]:
    query, graph = _query(item), materialize_graph(_edge_dicts(item))
    if stage == "Direct":
        return _request(model, build_direct_prompt(_story_text(item), query))
    if stage == "ProseT1":
        return _request(model, build_prose_turn1_prompt(_story_text(item)))
    if stage == "ProseT2":
        return _request(model, build_turn2_prompt(graph, query))
    if stage == "StructuredT1":
        return _request(model, build_structured_turn1_prompt(_story_text(item)), True)
    if stage == "StructuredT2":
        return _request(model, build_turn2_prompt(graph, query))
    return _request(model, build_gold_prompt(_edge_dicts(item), query))


def _validate_response(response: object, item: Mapping[str, object], model: str, stage: str) -> None:
    """Validate only the transport response envelope needed for capacity evidence."""
    if not isinstance(response, dict):
        raise CampaignError(f"stage=qualification item={item['id']} response object required")
    response_kind, compatible_kind = response.get("object"), response.get("type")
    if (response_kind != "response" and compatible_kind != "response") or response.get("model") != model:
        raise CampaignError(f"stage=qualification item={item['id']} response type/model mismatch")
    if response.get("status") != "completed":
        raise CampaignError(f"stage=qualification item={item['id']} response not completed")


def _validate_task_protocol(response: Mapping[str, object], item: Mapping[str, object], stage: str) -> None:
    """Validate task content separately from qualification transport capacity."""
    if stage == "ProseT1":
        validate_prose_turn1(_response_text(response, str(item["id"]), stage), _edge_dicts(item))
    elif stage == "StructuredT1":
        parse_structured_turn1_calls(_tool_calls(response, str(item["id"])), _edge_dicts(item))
    else:
        parse_spatial_answer(_response_text(response, str(item["id"]), stage))


def _task_protocol_outcome(response: Mapping[str, object], item: Mapping[str, object], stage: str) -> tuple[bool, str | None]:
    try:
        _validate_task_protocol(response, item, stage)
    except (CampaignError, ProtocolFormatError, ValueError, TypeError, KeyError) as error:
        return False, f"stage=qualification_task_protocol item={item['id']}: {type(error).__name__}: {error}"
    return True, None


def _attempt_record(
    latency_ms: float, status: str, error: str | None, key: str,
    raw_response: object | None = None, task_protocol_valid: bool | None = None,
    task_protocol_error: str | None = None,
) -> dict[str, object]:
    record: dict[str, object] = {
        "latency_ms": latency_ms, "status": status, "error": error,
        "idempotency_key": key, "task_protocol_valid": task_protocol_valid,
        "task_protocol_error": task_protocol_error,
    }
    return record if raw_response is None else {**record, "raw_response": raw_response}


def _write_attempt_audit(
    audit_dir: Path, candidate: int, logical_index: int,
    item_id: str, model: str, stage: str, endpoint_snapshot: str,
    request: Mapping[str, object], key: str,
    attempts: Sequence[Mapping[str, object]],
) -> None:
    _atomic_json(
        audit_dir / f"c{candidate}" / f"{logical_index:04d}.json",
        {
            "candidate": candidate, "logical_index": logical_index,
            "item_id": item_id, "model": model, "stage": stage,
            "endpoint_snapshot": endpoint_snapshot,
            "request": dict(request), "idempotency_key": key,
            "attempts": [dict(attempt) for attempt in attempts],
        },
    )


def _attempt(
    transport: CampaignTransport, item: Mapping[str, object], model: str,
    stage: str, endpoint_snapshot: str, candidate: int, logical_index: int,
    audit_dir: Path, prior_attempts: Sequence[Mapping[str, object]],
) -> tuple[bool, float, str | None, dict[str, object]]:
    request = _stage_request(item, model, stage)
    identity = f"{item['id']}:candidate:{candidate}:logical:{logical_index}"
    key = stable_idempotency_key(identity, model, "qualification", stage, endpoint_snapshot, request)
    started = time.monotonic()
    try:
        response = transport.request(request, key)
        _validate_response(response, item, model, stage)
        task_protocol_valid, task_protocol_error = _task_protocol_outcome(response, item, stage)
        latency = (time.monotonic() - started) * 1000
        record = _attempt_record(
            latency, "complete", None, key, response, task_protocol_valid,
            task_protocol_error,
        )
        _write_attempt_audit(audit_dir, candidate, logical_index, str(item["id"]), model, stage, endpoint_snapshot, request, key, (*prior_attempts, record))
        return True, latency, None, record
    except CampaignHardStop as error:
        latency = (time.monotonic() - started) * 1000
        record = _attempt_record(latency, "unknown", str(error), key)
        _write_attempt_audit(audit_dir, candidate, logical_index, str(item["id"]), model, stage, endpoint_snapshot, request, key, (*prior_attempts, record))
        raise
    except CampaignTransientError as error:
        latency = (time.monotonic() - started) * 1000
        record = _attempt_record(latency, "transient", str(error), key)
        _write_attempt_audit(audit_dir, candidate, logical_index, str(item["id"]), model, stage, endpoint_snapshot, request, key, (*prior_attempts, record))
        return False, latency, f"transient:{type(error).__name__}", record
    except (TimeoutError, ConnectionError) as error:
        latency = (time.monotonic() - started) * 1000
        record = _attempt_record(latency, "unknown", str(error), key)
        _write_attempt_audit(audit_dir, candidate, logical_index, str(item["id"]), model, stage, endpoint_snapshot, request, key, (*prior_attempts, record))
        raise CampaignHardStop(f"stage=qualification item={item['id']}: unknown transport outcome") from error
    except (CampaignError, ProtocolFormatError, ValueError) as error:
        latency = (time.monotonic() - started) * 1000
        record = _attempt_record(latency, "final", str(error), key)
        _write_attempt_audit(audit_dir, candidate, logical_index, str(item["id"]), model, stage, endpoint_snapshot, request, key, (*prior_attempts, record))
        return False, latency, f"final:{type(error).__name__}", record


def _p99(values: Sequence[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(len(ordered) * 0.99))]


def _run_candidate(items: Sequence[dict[str, object]], count: int, transport: CampaignTransport, endpoint_snapshot: str, audit_dir: Path) -> dict[str, object]:
    class Meter:
        def __init__(self) -> None:
            self.lock = Lock(); self.active = self.highwater = 0
        def request(self, request: dict[str, object], key: str) -> dict[str, object]:
            with self.lock: self.active += 1; self.highwater = max(self.highwater, self.active)
            try: return transport.request(request, key)
            finally:
                with self.lock: self.active -= 1
    meter = Meter()
    def one(index_item: tuple[int, dict[str, object]]) -> tuple[int, int, list[float], int, str | None]:
        index, item = index_item
        model = LIVE_MODELS[(index // len(STAGES)) % len(LIVE_MODELS)]
        stage = STAGES[index % len(STAGES)]
        attempts = transient = task_protocol_failures = 0; latencies: list[float] = []
        audit_attempts: tuple[dict[str, object], ...] = ()
        for retry in range(3):
            attempts += 1
            ok, latency, error, record = _attempt(
                meter, item, model, stage, endpoint_snapshot, count, index,
                audit_dir, audit_attempts,
            )
            audit_attempts = (*audit_attempts, record)
            latencies.append(latency)
            task_protocol_failures += int(record["task_protocol_valid"] is False)
            if ok: return attempts, transient, latencies, task_protocol_failures, None
            if error is not None and error.startswith("transient:"):
                transient += 1
                if retry < 2:
                    continue
            return attempts, transient, latencies, task_protocol_failures, f"item={item['id']} model={model} stage={stage} error={error}"
        return attempts, transient, latencies, task_protocol_failures, f"item={item['id']} model={model} stage={stage} error=retry_exhausted"
    with ThreadPoolExecutor(max_workers=count) as executor:
        outcomes = tuple(executor.map(one, enumerate(_selected(items, count))))
    attempts = sum(value[0] for value in outcomes); transient = sum(value[1] for value in outcomes)
    latencies = [latency for value in outcomes for latency in value[2]]
    task_protocol_failures = sum(value[3] for value in outcomes)
    failures = [value[4] for value in outcomes if value[4] is not None]
    coverage = {
        f"{model}:{stage}": sum(
            1 for index in range(count)
            if LIVE_MODELS[(index // len(STAGES)) % len(LIVE_MODELS)] == model
            and STAGES[index % len(STAGES)] == stage
        )
        for model in LIVE_MODELS for stage in STAGES
    }
    return {"candidate": count, "logical_requests": count, "attempts": attempts, "transient_attempts": transient, "transient_rate": transient / attempts if attempts else 0.0, "p99_ms": _p99(latencies), "highwater": meter.highwater, "stage_model_coverage": coverage, "final_failures": failures, "task_protocol_failures": task_protocol_failures, "task_protocol_failure_rate": task_protocol_failures / count, "ok": not failures and transient / attempts <= 0.15 and meter.highwater == count}


def _completed_highwater(rounds: Sequence[Mapping[str, object]]) -> int:
    values = tuple(value["highwater"] for value in rounds if isinstance(value.get("highwater"), int))
    return max(values, default=0)


def _run_qualification_unchecked(manifest_path: Path, artifact_path: Path, transport: CampaignTransport, *, candidates: Sequence[int] = QUALIFICATION_LADDER, source_dir: Path | None = None, endpoint_snapshot: str = "", freeze_path: Path | None = None) -> dict[str, object]:
    """Run 256→128→64 barriers; each smaller run is explicit, never a clamp."""
    if not candidates or any(not isinstance(count, int) or count < 1 for count in candidates) or source_dir is None:
        raise CampaignError("stage=qualification: candidates must be positive integers")
    if getattr(transport, "endpoint_snapshot", endpoint_snapshot) != endpoint_snapshot:
        raise CampaignError("stage=qualification: transport endpoint snapshot mismatch")
    package_root = Path(__file__).parent
    frozen = freeze_path or package_root / "data" / "manifests" / "stepgame_freeze.json"
    try:
        verify_freeze(package_root, frozen, endpoint_snapshot, LIVE_MODELS, QUALIFICATION_LADDER)
    except FreezeError as error:
        raise CampaignError("stage=freeze: qualification verification failed") from error
    items = load_and_gate_manifest(manifest_path, source_dir)
    rounds: list[dict[str, object]] = []
    try:
        for count in candidates:
            result = _run_candidate(items, count, transport, endpoint_snapshot, artifact_path.parent / "qualification_requests")
            rounds.append(result)
            if any("error=final:" in failure for failure in result["final_failures"]):
                _atomic_json(artifact_path, {"ok": False, "reason": "global_final_failure", "rounds": rounds, "endpoint_snapshot": endpoint_snapshot, "highwater": _completed_highwater(rounds)})
                raise CampaignError("stage=qualification: global transport/envelope/model failure")
            if result["ok"]:
                artifact = {
                    **result, "rounds": rounds, "models": list(LIVE_MODELS),
                    "protocol": "stepgame-v2", "code": "stepgame_qualification",
                    "endpoint_snapshot": endpoint_snapshot,
                    "manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
                    "qualification_ladder": list(candidates),
                    "freeze_sha256": hashlib.sha256(frozen.read_bytes()).hexdigest(),
                    "qualification_code_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                }
                _atomic_json(artifact_path, artifact)
                return artifact
    except CampaignHardStop as error:
        artifact = {"ok": False, "reason": "unknown_transport", "rounds": rounds, "models": list(LIVE_MODELS), "endpoint_snapshot": endpoint_snapshot, "highwater": _completed_highwater(rounds)}
        _atomic_json(artifact_path, artifact)
        raise CampaignHardStop("stage=qualification: durable hard stop") from error
    artifact = {"ok": False, "reason": "qualification_failed", "rounds": rounds, "models": list(LIVE_MODELS), "endpoint_snapshot": endpoint_snapshot, "highwater": _completed_highwater(rounds)}
    _atomic_json(artifact_path, artifact)
    raise CampaignError("stage=qualification: all barriers failed")


def _content_sha256(path: Path, label: str) -> str:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError as error:
        raise CampaignError(f"stage=qualification: cannot read {label}: {path}") from error


def run_qualification(manifest_path: Path, artifact_path: Path, transport: CampaignTransport, *, candidates: Sequence[int] = QUALIFICATION_LADDER, source_dir: Path | None = None, endpoint_snapshot: str = "", freeze_path: Path | None = None) -> dict[str, object]:
    """Run only the frozen public qualification ladder on the package test manifest."""
    if tuple(candidates) != QUALIFICATION_LADDER:
        raise CampaignError("stage=qualification: public ladder must be exactly 256, 128, 64")
    expected_sha = _content_sha256(DEFAULT_MANIFEST, "package stepgame_test.json")
    if _content_sha256(manifest_path, "manifest") != expected_sha:
        raise CampaignError("stage=qualification: manifest must match package stepgame_test.json")
    return _run_qualification_unchecked(
        manifest_path, artifact_path, transport, candidates=QUALIFICATION_LADDER,
        source_dir=source_dir, endpoint_snapshot=endpoint_snapshot,
        freeze_path=freeze_path,
    )


def _cli_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run live StepGame qualification; default paths are resolved relative to package root.",
        formatter_class=_WideHelpFormatter,
    )
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST, help="input manifest; default relative to package root")
    parser.add_argument("--artifact", type=Path, default=DEFAULT_ARTIFACT, help=f"atomic qualification output; absolute location: {DEFAULT_ARTIFACT}")
    parser.add_argument("--source-dir", type=Path, default=DEFAULT_SOURCE_DIR, help="frozen source directory; default relative to package root")
    parser.add_argument("--freeze-path", type=Path, default=DEFAULT_FREEZE_PATH, help="freeze binding; default relative to package root")
    return parser


def main() -> None:
    args = _cli_parser().parse_args()
    transport = ResponsesTransport.from_environment()
    artifact = run_qualification(
        args.manifest, args.artifact, transport,
        source_dir=args.source_dir, endpoint_snapshot=transport.endpoint_snapshot,
        freeze_path=args.freeze_path,
    )
    print(json.dumps(artifact, ensure_ascii=False, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
