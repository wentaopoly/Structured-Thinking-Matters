"""Durable, protocol-bound live campaign runner for frozen StepGame manifests."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import socket
import tempfile
import time
import urllib.error
import urllib.request
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from threading import Event, Lock
from typing import Mapping, Protocol, Sequence

from stepgame_protocol import (
    SPATIAL_CONSTRAINT_GRAPH_TOOL, SPATIAL_ONTOLOGY, ProtocolFormatError, build_direct_prompt,
    build_gold_prompt, build_prose_turn1_prompt, build_structured_turn1_prompt,
    build_turn2_prompt, parse_spatial_answer, parse_structured_turn1_calls, validate_visible_graph,
    validate_prose_turn1,
)
from stepgame_solver import Edge, GraphError, solve_edges
from stepgame_source import parse_babi_examples, reconstruct_manifest_item
from stepgame_freeze import FreezeError, verify_freeze
from stepgame_live_gate import LiveGateError, validate_qualification
from stepgame_response import ResponseEnvelopeError, response_text, tool_calls


LIVE_MODELS = ("gpt-5.6-terra", "gpt-5.6-luna")
API_ARMS = ("Direct1", "Prose2", "StructuredLLM", "GoldGraphLLM")
ALL_ARMS = API_ARMS + ("StructuredSolver", "GoldSolver")
QUALIFICATION_CANDIDATES = (256, 128, 64)
QUALIFICATION_STAGES = ("Direct", "ProseT1", "ProseT2", "StructuredT1", "StructuredT2", "Gold")


class CampaignError(RuntimeError):
    """A deterministic campaign input, response, or endpoint failure."""


class CampaignHardStop(CampaignError):
    """An ambiguous request outcome requires explicit operator recovery."""


class CampaignTransientError(CampaignError):
    """A known HTTP overload may be retried with the same idempotency key."""


class _CampaignGlobalStop(CampaignHardStop):
    """Internal sentinel: another cell has already stopped this run."""


class CampaignTransport(Protocol):
    def request(self, request: dict[str, object], idempotency_key: str) -> dict[str, object]: ...


class _MeasuredTransport:
    """Serialize campaign-wide attempt accounting and its fail-closed breaker."""

    def __init__(self, inner: CampaignTransport, output_dir: Path, checkpoint: Path, stop_event: Event) -> None:
        self.inner = inner
        self.endpoint_snapshot = getattr(inner, "endpoint_snapshot", "")
        self.output_dir = output_dir
        self.checkpoint = checkpoint
        self.stop_event = stop_event
        self.lock = Lock()
        self.active = self.highwater = self.attempts = self.known_transient_attempts = 0

    def halt(self) -> None:
        self.stop_event.set()

    def _raise_if_stopped(self) -> None:
        if self.stop_event.is_set():
            raise _CampaignGlobalStop("stage=campaign: global stop already requested")

    def _evaluate_breaker_locked(self) -> dict[str, object] | None:
        rate = self.known_transient_attempts / self.attempts if self.attempts else 0.0
        if self.attempts < 256 or rate <= 0.15 or self.stop_event.is_set():
            return None
        self.stop_event.set()
        return {
            "reason": "transient_rate_exceeded",
            "attempts": self.attempts,
            "transient_rate": rate,
            "checkpoint": str(self.checkpoint),
            "action": "operator_must_copy_checkpoint_to_next_qualification_tier",
        }

    def _hard_stop_for_breaker(self, artifact: dict[str, object] | None) -> None:
        if artifact is None:
            return
        _atomic_json(self.output_dir / "downgrade_hard_stop.json", artifact)
        raise _CampaignGlobalStop("stage=campaign: transient rate exceeds 15%; explicit tier downgrade required")

    def request(self, request: dict[str, object], idempotency_key: str) -> dict[str, object]:
        artifact: dict[str, object] | None = None
        with self.lock:
            self._raise_if_stopped()
            self.attempts += 1
            artifact = self._evaluate_breaker_locked()
            if artifact is None:
                self.active += 1
                self.highwater = max(self.highwater, self.active)
        self._hard_stop_for_breaker(artifact)
        try:
            return self.inner.request(request, idempotency_key)
        except CampaignTransientError:
            with self.lock:
                self.known_transient_attempts += 1
                artifact = self._evaluate_breaker_locked()
            self._hard_stop_for_breaker(artifact)
            raise
        except (CampaignHardStop, TimeoutError, ConnectionError, socket.timeout, urllib.error.URLError):
            # Stop peers immediately; _send still writes this request's durable evidence.
            self.halt()
            raise
        except CampaignError:
            self.halt()
            raise
        finally:
            with self.lock:
                self.active -= 1


def _atomic_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(value, handle, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
        _fsync_parent(path)
    except BaseException:
        if os.path.exists(temporary):
            os.unlink(temporary)
        raise

def _fsync_parent(path: Path) -> None:
    directory = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)

def _atomic_bytes(path: Path, value: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(value)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
        _fsync_parent(path)
    except BaseException:
        if os.path.exists(temporary):
            os.unlink(temporary)
        raise

def _read_json(path: Path, default: object) -> object:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise CampaignError(f"stage=checkpoint path={path}: invalid JSON") from error

def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

def stable_idempotency_key(item_id: str, model: str, arm: str, stage: str, endpoint_snapshot: str = "", request: Mapping[str, object] | None = None) -> str:
    """Return a deterministic endpoint key, stable across explicit recovery."""
    serialized = json.dumps(request, ensure_ascii=False, sort_keys=True, separators=(",", ":")) if request is not None else ""
    payload = f"stepgame-v1|{item_id}|{model}|{arm}|{stage}|{endpoint_snapshot}|{serialized}"
    return f"stepgame-{_digest(payload)}"

def _required(mapping: Mapping[str, object], names: set[str], anchor: str) -> None:
    if set(mapping) != names:
        raise CampaignError(f"stage=manifest item={anchor}: expected fields {sorted(names)}")

def _as_item(value: object, index: int) -> dict[str, object]:
    if not isinstance(value, dict):
        raise CampaignError(f"stage=manifest index={index}: item must be object")
    expected = {"id", "split", "hop", "label", "source_file", "source_file_sha256", "raw_example_sha256", "raw_example", "story", "story_text", "question", "answer"}
    _required(value, expected, str(index))
    item_id = value["id"]
    if not isinstance(item_id, str) or not item_id:
        raise CampaignError(f"stage=manifest index={index}: id invalid")
    if not isinstance(value["story"], list) or not isinstance(value["story_text"], list) or not isinstance(value["question"], dict):
        raise CampaignError(f"stage=manifest item={item_id}: story/question invalid")
    return dict(value)

def load_and_gate_manifest(path: Path, source_dir: Path | None = None) -> tuple[dict[str, object], ...]:
    """Validate frozen source attestations and the local gold solver before calls."""
    raw = _read_json(path, [])
    if not isinstance(raw, list) or not raw:
        raise CampaignError(f"stage=manifest path={path}: nonempty list required")
    items = tuple(_as_item(value, index) for index, value in enumerate(raw))
    if len({str(item["id"]) for item in items}) != len(items):
        raise CampaignError("stage=manifest: duplicate item id")
    for item in items:
        _gate_item(item, source_dir)
    return items

def _gate_item(item: Mapping[str, object], source_dir: Path | None) -> None:
    item_id = str(item["id"])
    raw_example = item["raw_example"]
    if not isinstance(raw_example, str) or _digest(raw_example) != item["raw_example_sha256"]:
        raise CampaignError(f"stage=manifest item={item_id}: raw example hash mismatch")
    source_file = item["source_file"]
    if source_dir is not None:
        if not isinstance(source_file, str) or "/" in source_file or "\\" in source_file:
            raise CampaignError(f"stage=manifest item={item_id}: unsafe source file")
        source = source_dir / source_file
        if not source.is_file() or hashlib.sha256(source.read_bytes()).hexdigest() != item["source_file_sha256"]:
            raise CampaignError(f"stage=manifest item={item_id}: source hash mismatch file={source_file}")
        examples = parse_babi_examples(source.read_bytes(), source_file)
        matching = tuple(example for example in examples if example.raw_example_sha256 == item["raw_example_sha256"])
        if len(matching) != 1:
            raise CampaignError(f"stage=manifest item={item_id}: source row missing or ambiguous")
        rebuilt = reconstruct_manifest_item(matching[0].raw_bytes, str(item["split"]), int(item["hop"]), source_file, str(item["source_file_sha256"]), source_dir / "correct.py")
        fields = ("id", "source_file", "source_file_sha256", "raw_example_sha256", "raw_example", "story", "story_text", "question", "answer")
        if any(item[field] != rebuilt[field] for field in fields):
            raise CampaignError(f"stage=manifest item={item_id}: reconstructed source fields mismatch")
    try:
        edges = tuple(Edge(**edge) for edge in item["story"] if isinstance(edge, dict))
        question = item["question"]
        if len(edges) != len(item["story"]) or not isinstance(question, dict):
            raise GraphError("story edge invalid")
        actual = solve_edges(edges, str(question["source"]), str(question["target"]))
    except (GraphError, KeyError, TypeError) as error:
        raise CampaignError(f"stage=gold_gate item={item_id}: invalid graph") from error
    if actual != item["answer"]:
        raise CampaignError(f"stage=gold_gate item={item_id}: expected={item['answer']} actual={actual}")


def _story_text(item: Mapping[str, object]) -> str:
    visible = item["story_text"]
    if not isinstance(visible, list) or not visible:
        raise CampaignError(f"stage=prompt item={item['id']}: story_text unavailable")
    lines: list[str] = []
    for fact in visible:
        if not isinstance(fact, dict) or set(fact) != {"sentence_id", "text"}:
            raise CampaignError(f"stage=prompt item={item['id']}: story_text schema invalid")
        sentence_id, text = fact["sentence_id"], fact["text"]
        if isinstance(sentence_id, bool) or not isinstance(sentence_id, int) or sentence_id < 1 or not isinstance(text, str) or not text:
            raise CampaignError(f"stage=prompt item={item['id']}: story_text fact invalid")
        lines.append(f"{sentence_id}: {text}")
    if len(set(lines)) != len(lines):
        raise CampaignError(f"stage=prompt item={item['id']}: duplicate story_text fact")
    return "\n".join(lines)


def _query(item: Mapping[str, object]) -> dict[str, str]:
    question = item["question"]
    if not isinstance(question, dict) or set(question) != {"source", "target", "text"}:
        raise CampaignError(f"stage=manifest item={item['id']}: question schema invalid")
    source, target, text = question["source"], question["target"], question["text"]
    if not all(isinstance(value, str) and value for value in (source, target, text)):
        raise CampaignError(f"stage=manifest item={item['id']}: question field invalid")
    expected = f"What is the relation of the agent {source} to the agent {target}?"
    if text != expected:
        raise CampaignError(f"stage=manifest item={item['id']}: question.text mismatch")
    return {"source": source, "target": target}


def _request(model: str, prompt: str, tool: bool = False) -> dict[str, object]:
    body: dict[str, object] = {"model": model, "input": prompt, "reasoning": {"effort": "high"}, "store": False, "max_output_tokens": 2048}
    if tool:
        body = {**body, "tools": [SPATIAL_CONSTRAINT_GRAPH_TOOL], "tool_choice": {"type": "function", "name": "SpatialConstraintGraph"}}
    return body


def _response_text(response: Mapping[str, object], item_id: str, stage: str) -> str:
    try:
        return response_text(response)
    except ResponseEnvelopeError as error:
        raise CampaignError(f"stage={stage} item={item_id}: {error}") from error


def _tool_calls(response: Mapping[str, object], item_id: str) -> tuple[dict[str, object], ...]:
    try:
        return tool_calls(response)
    except ResponseEnvelopeError as error:
        raise CampaignError(f"stage=structured_t1 item={item_id}: {error}") from error


def _edge_dicts(item: Mapping[str, object]) -> tuple[dict[str, object], ...]:
    story = item["story"]
    if not isinstance(story, list) or not all(isinstance(edge, dict) for edge in story):
        raise CampaignError(f"stage=manifest item={item['id']}: story malformed")
    return tuple(dict(edge) for edge in story)


def _answer_record(item: Mapping[str, object], model: str, arm: str, answer: str | None, status: str, **extra: object) -> dict[str, object]:
    correct = answer == item["answer"] if answer is not None else False
    return {
        "item_id": item["id"],
        "model": model,
        "arm": arm,
        "answer": answer,
        "expected": item["answer"],
        "correct": correct,
        "coverage": answer is not None,
        "status": status,
        "label": item["label"],
        "hop": item["hop"],
        **extra,
    }


def _record_key(record: Mapping[str, object]) -> str:
    return f"{record['item_id']}|{record['model']}|{record['arm']}"


def _write_records(path: Path, records: Mapping[str, dict[str, object]]) -> None:
    _atomic_json(path, [records[key] for key in sorted(records)])


def _load_records(path: Path) -> dict[str, dict[str, object]]:
    raw = _read_json(path, [])
    if not isinstance(raw, list) or not all(isinstance(value, dict) for value in raw):
        raise CampaignError(f"stage=checkpoint path={path}: records must be a list")
    records = {_record_key(value): dict(value) for value in raw}
    if len(records) != len(raw):
        raise CampaignError(f"stage=checkpoint path={path}: duplicate record key")
    return records


def _terminal(records: Mapping[str, dict[str, object]], item: Mapping[str, object], model: str, arm: str) -> bool:
    return _record_key({"item_id": item["id"], "model": model, "arm": arm}) in records


def _save_response(output_dir: Path, key: str, response: Mapping[str, object]) -> None:
    """Preserve the legacy raw-response cache format for existing campaign outputs."""
    _atomic_json(output_dir / "responses" / f"{key}.json", dict(response))


def _save_success_audit(output_dir: Path, key: str, request: Mapping[str, object], response: Mapping[str, object]) -> None:
    """Durably bind the canonical request, raw response, and idempotency key."""
    _atomic_json(
        output_dir / "requests" / f"{key}.json",
        {
            "canonical_request": dict(request),
            "raw_response": dict(response),
            "idempotency_key": key,
        },
    )
    _save_response(output_dir, key, response)


def _save_invalid_response(output_dir: Path, key: str, request: Mapping[str, object], raw_response: object) -> None:
    _atomic_json(
        output_dir / "invalid_responses" / f"{key}.json",
        {
            "canonical_request": dict(request),
            "raw_response": raw_response,
            "idempotency_key": key,
        },
    )


def _validate_envelope(response: Mapping[str, object], model: str, stage: str, item_id: object) -> None:
    if (response.get("object") != "response" and response.get("type") != "response") or response.get("model") != model:
        raise CampaignError(f"stage={stage} item={item_id}: response envelope/model mismatch")
    status = response.get("status")
    if status is not None and status != "completed":
        raise CampaignError(f"stage={stage} item={item_id}: response status={status}")


def _halt_campaign(transport: CampaignTransport) -> None:
    if isinstance(transport, _MeasuredTransport):
        transport.halt()


def _check_campaign_running(transport: CampaignTransport) -> None:
    if isinstance(transport, _MeasuredTransport):
        transport._raise_if_stopped()


def _invalid_envelope_hard_stop(transport: CampaignTransport, output_dir: Path, key: str, item: Mapping[str, object], model: str, arm: str, stage: str, request: Mapping[str, object], raw_response: object, error: CampaignError) -> None:
    _save_invalid_response(output_dir, key, request, raw_response)
    _atomic_json(
        output_dir / "hard_stop.json",
        {
            "stage": stage,
            "item_id": item["id"],
            "model": model,
            "arm": arm,
            "reason": "invalid_response_envelope",
            "idempotency_key": key,
        },
    )
    _halt_campaign(transport)
    raise CampaignHardStop(f"stage={stage} item={item['id']}: invalid response envelope") from error


def _send(transport: CampaignTransport, output_dir: Path, item: Mapping[str, object], model: str, arm: str, stage: str, request: dict[str, object], recover_unknown: bool) -> dict[str, object]:
    _check_campaign_running(transport)
    key = stable_idempotency_key(str(item["id"]), model, arm, stage, str(getattr(transport, "endpoint_snapshot", "")), request)
    destination = output_dir / "responses" / f"{key}.json"
    if destination.exists():
        cached = _read_json(destination, {})
        if isinstance(cached, dict) and cached.get("status") == "unknown":
            if not recover_unknown:
                _halt_campaign(transport)
                raise CampaignHardStop(f"stage={stage} item={item['id']}: prior unknown request; use explicit recover_unknown")
        if isinstance(cached, dict) and cached.get("status") != "unknown":
            try:
                _validate_envelope(cached, model, stage, item["id"])
            except CampaignError as error:
                _invalid_envelope_hard_stop(transport, output_dir, key, item, model, arm, stage, request, cached, error)
            return cached
        if not isinstance(cached, dict):
            error = CampaignError(f"stage={stage} item={item['id']}: cached response is not an object")
            _invalid_envelope_hard_stop(transport, output_dir, key, item, model, arm, stage, request, cached, error)
    for attempt in range(3):
        _check_campaign_running(transport)
        try:
            response = transport.request(request, key)
            break
        except CampaignTransientError as error:
            _atomic_json(output_dir / "attempts" / f"{key}.json", {"attempts": attempt + 1, "last_error": str(error)})
            if attempt == 2:
                _halt_campaign(transport)
                raise CampaignError(f"stage={stage} item={item['id']}: transient retries exhausted") from error
            time.sleep(0.25 * (2 ** attempt))
        except _CampaignGlobalStop:
            raise
        except (CampaignHardStop, TimeoutError, ConnectionError, socket.timeout, urllib.error.URLError) as error:
            _save_response(output_dir, key, {"status": "unknown", "error": type(error).__name__, "idempotency_key": key})
            _atomic_json(output_dir / "hard_stop.json", {"stage": stage, "item_id": item["id"], "model": model, "arm": arm, "reason": "unknown_transport", "idempotency_key": key})
            _halt_campaign(transport)
            raise CampaignHardStop(f"stage={stage} item={item['id']}: unknown transport outcome") from error
    else:
        _halt_campaign(transport)
        raise CampaignError(f"stage={stage} item={item['id']}: retry state invalid")
    if not isinstance(response, dict):
        error = CampaignError(f"stage={stage} item={item['id']}: transport returned non-object")
        _invalid_envelope_hard_stop(transport, output_dir, key, item, model, arm, stage, request, response, error)
    try:
        _validate_envelope(response, model, stage, item["id"])
    except CampaignError as error:
        _invalid_envelope_hard_stop(transport, output_dir, key, item, model, arm, stage, request, response, error)
    _save_success_audit(output_dir, key, request, response)
    return response


def _complete_direct(item: Mapping[str, object], model: str, transport: CampaignTransport, output_dir: Path, recover_unknown: bool) -> dict[str, object]:
    response = _send(transport, output_dir, item, model, "Direct1", "answer", _request(model, build_direct_prompt(_story_text(item), _query(item))), recover_unknown)
    try:
        answer = parse_spatial_answer(_response_text(response, str(item["id"]), "direct"))
        return _answer_record(item, model, "Direct1", answer, "complete")
    except (ProtocolFormatError, CampaignError) as error:
        return _answer_record(item, model, "Direct1", None, "protocol_failure", error=str(error))


def _complete_prose(item: Mapping[str, object], model: str, transport: CampaignTransport, output_dir: Path, recover_unknown: bool) -> dict[str, object]:
    gold_edges = list(_edge_dicts(item))
    first = _send(transport, output_dir, item, model, "Prose2", "t1", _request(model, build_prose_turn1_prompt(_story_text(item))), recover_unknown)
    try:
        graph = validate_prose_turn1(_response_text(first, str(item["id"]), "prose_t1"), _edge_dicts(item))
        second = _send(transport, output_dir, item, model, "Prose2", "t2", _request(model, build_turn2_prompt(graph, _query(item))), recover_unknown)
        return _answer_record(item, model, "Prose2", parse_spatial_answer(_response_text(second, str(item["id"]), "prose_t2")), "complete", graph=graph, gold_edges=gold_edges)
    except (ProtocolFormatError, CampaignError) as error:
        if isinstance(error, CampaignHardStop):
            raise
        return _answer_record(item, model, "Prose2", None, "protocol_failure", error=str(error), gold_edges=gold_edges)


def _complete_structured(item: Mapping[str, object], model: str, transport: CampaignTransport, output_dir: Path, recover_unknown: bool) -> tuple[dict[str, object], dict[str, object]]:
    gold_edges = list(_edge_dicts(item))
    first = _send(transport, output_dir, item, model, "StructuredLLM", "t1", _request(model, build_structured_turn1_prompt(_story_text(item)), True), recover_unknown)
    try:
        graph = parse_structured_turn1_calls(_tool_calls(first, str(item["id"])), _edge_dicts(item))
        edges = tuple(Edge(**edge) for edge in graph["edges"] if isinstance(edge, dict))
        question = _query(item)
        solver = solve_edges(edges, str(question["source"]), str(question["target"]))
        solver_record = _answer_record(item, model, "StructuredSolver", solver, "complete", graph=graph, gold_edges=gold_edges)
    except (ProtocolFormatError, CampaignError, GraphError, TypeError, KeyError) as error:
        if isinstance(error, CampaignHardStop):
            raise
        failure = _answer_record(item, model, "StructuredLLM", None, "protocol_failure", error=str(error), gold_edges=gold_edges)
        return failure, _answer_record(item, model, "StructuredSolver", None, "protocol_failure", error=str(error), gold_edges=gold_edges)
    try:
        second = _send(transport, output_dir, item, model, "StructuredLLM", "t2", _request(model, build_turn2_prompt(graph, question)), recover_unknown)
        llm = _answer_record(item, model, "StructuredLLM", parse_spatial_answer(_response_text(second, str(item["id"]), "structured_t2")), "complete", graph=graph, gold_edges=gold_edges)
        return llm, solver_record
    except (ProtocolFormatError, CampaignError, GraphError, TypeError, KeyError) as error:
        if isinstance(error, CampaignHardStop):
            raise
        failure = _answer_record(item, model, "StructuredLLM", None, "protocol_failure", error=str(error), gold_edges=gold_edges)
        return failure, solver_record


def _complete_gold(item: Mapping[str, object], model: str, transport: CampaignTransport, output_dir: Path, recover_unknown: bool) -> tuple[dict[str, object], dict[str, object]]:
    question = _query(item)
    response = _send(transport, output_dir, item, model, "GoldGraphLLM", "answer", _request(model, build_gold_prompt(_edge_dicts(item), question)), recover_unknown)
    try:
        llm = _answer_record(item, model, "GoldGraphLLM", parse_spatial_answer(_response_text(response, str(item["id"]), "gold")), "complete")
    except (ProtocolFormatError, CampaignError) as error:
        llm = _answer_record(item, model, "GoldGraphLLM", None, "protocol_failure", error=str(error))
    return llm, _gold_solver_record(item, model)


def _gold_solver_record(item: Mapping[str, object], model: str) -> dict[str, object]:
    question = _query(item)
    edges = tuple(Edge(**edge) for edge in _edge_dicts(item))
    gold_edges = list(_edge_dicts(item))
    try:
        answer = solve_edges(edges, str(question["source"]), str(question["target"]))
    except (GraphError, TypeError, KeyError) as error:
        return _answer_record(item, model, "GoldSolver", None, "protocol_failure", error=str(error), gold_edges=gold_edges)
    graph = {"nodes": sorted({edge.source for edge in edges} | {edge.target for edge in edges}), "edges": gold_edges}
    return _answer_record(item, model, "GoldSolver", answer, "complete", graph=graph, gold_edges=gold_edges)


def _structured_solver_from_llm(item: Mapping[str, object], model: str, llm_record: Mapping[str, object]) -> dict[str, object]:
    gold_edges = list(_edge_dicts(item))
    if llm_record.get("status") != "complete":
        return _answer_record(item, model, "StructuredSolver", None, "protocol_failure", error=str(llm_record.get("error", "StructuredLLM did not complete")), gold_edges=gold_edges)
    graph = llm_record.get("graph")
    try:
        if not isinstance(graph, dict):
            raise CampaignError(f"stage=resume item={item['id']}: StructuredLLM graph missing")
        raw_edges = graph.get("edges")
        if not isinstance(raw_edges, list):
            raise CampaignError(f"stage=resume item={item['id']}: StructuredLLM graph edges missing")
        edges = tuple(Edge(**edge) for edge in raw_edges if isinstance(edge, dict))
        if len(edges) != len(raw_edges):
            raise CampaignError(f"stage=resume item={item['id']}: StructuredLLM graph edge invalid")
        question = _query(item)
        answer = solve_edges(edges, str(question["source"]), str(question["target"]))
    except (CampaignError, GraphError, TypeError, KeyError) as error:
        return _answer_record(item, model, "StructuredSolver", None, "protocol_failure", error=str(error), gold_edges=gold_edges)
    return _answer_record(item, model, "StructuredSolver", answer, "complete", graph=graph, gold_edges=gold_edges)


def _store_many(records: dict[str, dict[str, object]], values: Sequence[dict[str, object]], path: Path) -> None:
    for record in values:
        records[_record_key(record)] = record
    _write_records(path, records)


def _run_cell(item: Mapping[str, object], model: str, transport: CampaignTransport, output_dir: Path, recover_unknown: bool, records: dict[str, dict[str, object]], checkpoint: Path, lock: Lock) -> None:
    with lock:
        direct = _terminal(records, item, model, "Direct1")
        prose = _terminal(records, item, model, "Prose2")
        structured_llm = _terminal(records, item, model, "StructuredLLM")
        structured_solver = _terminal(records, item, model, "StructuredSolver")
        gold_llm = _terminal(records, item, model, "GoldGraphLLM")
        gold_solver = _terminal(records, item, model, "GoldSolver")
    if not direct:
        value = _complete_direct(item, model, transport, output_dir, recover_unknown)
        with lock:
            _store_many(records, (value,), checkpoint)
    if not prose:
        value = _complete_prose(item, model, transport, output_dir, recover_unknown)
        with lock:
            _store_many(records, (value,), checkpoint)
    if not structured_llm and not structured_solver:
        llm, solver = _complete_structured(item, model, transport, output_dir, recover_unknown)
        with lock:
            _store_many(records, (llm, solver), checkpoint)
    elif not structured_solver:
        with lock:
            key = _record_key({"item_id": item["id"], "model": model, "arm": "StructuredLLM"})
            _store_many(records, (_structured_solver_from_llm(item, model, records[key]),), checkpoint)
    elif not structured_llm:
        llm, _ = _complete_structured(item, model, transport, output_dir, recover_unknown)
        with lock:
            _store_many(records, (llm,), checkpoint)
    if not gold_llm and not gold_solver:
        llm, solver = _complete_gold(item, model, transport, output_dir, recover_unknown)
        with lock:
            _store_many(records, (llm, solver), checkpoint)
    elif not gold_solver:
        with lock:
            _store_many(records, (_gold_solver_record(item, model),), checkpoint)
    elif not gold_llm:
        llm, _ = _complete_gold(item, model, transport, output_dir, recover_unknown)
        with lock:
            _store_many(records, (llm,), checkpoint)


def _run_identity(manifest_path: Path, models: Sequence[str], endpoint_snapshot: str, concurrency: int, freeze_path: Path, qualification_sha256: str | None = None) -> dict[str, object]:
    return {"manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(), "freeze_sha256": hashlib.sha256(freeze_path.read_bytes()).hexdigest(), "qualification_sha256": qualification_sha256, "models": list(models), "protocol_sha256": hashlib.sha256(Path(__file__).with_name("stepgame_protocol.py").read_bytes()).hexdigest(), "campaign_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "endpoint_snapshot": endpoint_snapshot, "concurrency": concurrency}


def _validate_records(records: Mapping[str, dict[str, object]], items: Sequence[Mapping[str, object]], models: Sequence[str], *, require_complete: bool) -> None:
    items_by_id = {str(item["id"]): item for item in items}
    required = {"item_id", "model", "arm", "answer", "expected", "correct", "coverage", "status", "label", "hop"}
    allowed = required | {"error", "graph", "gold_edges"}
    gold_edge_arms = {"Prose2", "StructuredLLM", "StructuredSolver", "GoldSolver"}
    for key, record in records.items():
        if _record_key(record) != key:
            raise CampaignError(f"stage=checkpoint key={key}: record key mismatch")
        if not required.issubset(record) or set(record) - allowed:
            raise CampaignError(f"stage=checkpoint key={key}: record schema mismatch")
        item_id = record["item_id"]
        if not isinstance(item_id, str) or item_id not in items_by_id:
            raise CampaignError(f"stage=checkpoint key={key}: unknown item")
        item = items_by_id[item_id]
        if record["model"] not in models or record["arm"] not in ALL_ARMS:
            raise CampaignError(f"stage=checkpoint item={item_id}: model or arm invalid")
        if record["expected"] != item["answer"] or record["label"] != item["label"] or record["hop"] != item["hop"]:
            raise CampaignError(f"stage=checkpoint item={item_id}: manifest metadata mismatch")
        answer = record["answer"]
        if answer is not None and (not isinstance(answer, str) or answer not in SPATIAL_ONTOLOGY):
            raise CampaignError(f"stage=checkpoint item={item_id}: answer invalid")
        if not isinstance(record["coverage"], bool) or not isinstance(record["correct"], bool):
            raise CampaignError(f"stage=checkpoint item={item_id}: boolean metadata invalid")
        if record["coverage"] is not (answer is not None) or record["correct"] is not (answer == item["answer"] if answer is not None else False):
            raise CampaignError(f"stage=checkpoint item={item_id}: answer metadata mismatch")
        if record["status"] not in {"complete", "protocol_failure"}:
            raise CampaignError(f"stage=checkpoint item={item_id}: status invalid")
        if record["status"] == "complete" and answer is None:
            raise CampaignError(f"stage=checkpoint item={item_id}: complete record has no answer")
        if record["status"] == "protocol_failure" and (answer is not None or record["coverage"] or record["correct"]):
            raise CampaignError(f"stage=checkpoint item={item_id}: protocol failure answer metadata invalid")
        if record["status"] == "protocol_failure" and "graph" in record:
            raise CampaignError(f"stage=checkpoint item={item_id}: failed record must not contain graph")
        if record["status"] == "complete" and record["arm"] in gold_edge_arms and "graph" not in record:
            raise CampaignError(f"stage=checkpoint item={item_id}: complete graph arm missing graph")
        if "graph" in record:
            try:
                validate_visible_graph(record["graph"], _edge_dicts(item))
            except (ProtocolFormatError, TypeError, KeyError, ValueError) as error:
                raise CampaignError(f"stage=checkpoint item={item_id}: graph invalid") from error
        if record["arm"] in gold_edge_arms and record.get("gold_edges") != list(_edge_dicts(item)):
            raise CampaignError(f"stage=checkpoint item={item_id}: gold edges mismatch")
    if require_complete:
        expected = {f"{item['id']}|{model}|{arm}" for item in items for model in models for arm in ALL_ARMS}
        if set(records) != expected:
            raise CampaignError("stage=campaign: checkpoint completeness failure; expected each item/model to have six arms")


def _validate_pinned_manifest(manifest_path: Path) -> None:
    pinned = Path(__file__).parent / "data" / "manifests" / "stepgame_test.json"
    try:
        supplied = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
        expected = hashlib.sha256(pinned.read_bytes()).hexdigest()
    except OSError as error:
        raise CampaignError(f"stage=manifest_gate: cannot read path={manifest_path}") from error
    if supplied != expected:
        raise CampaignError("stage=manifest_gate: supplied manifest must exactly match package data/manifests/stepgame_test.json")


def _run_campaign_unchecked(manifest_path: Path, output_dir: Path, transport: CampaignTransport, *, models: Sequence[str] = LIVE_MODELS, source_dir: Path | None = None, recover_unknown: bool = False, endpoint_snapshot: str = "", concurrency: int = 1, freeze_path: Path | None = None, qualification_sha256: str | None = None) -> dict[str, object]:
    """Run missing cells only; terminal checkpoints are never sent again."""
    if tuple(models) != LIVE_MODELS or concurrency < 1 or source_dir is None:
        raise CampaignError("stage=config: models must be nonempty approved live models")
    package_root = Path(__file__).parent
    frozen = freeze_path or package_root / "data" / "manifests" / "stepgame_freeze.json"
    if qualification_sha256 is not None:
        copied = output_dir / "qualification_artifact.json"
        if not copied.is_file() or hashlib.sha256(copied.read_bytes()).hexdigest() != qualification_sha256:
            raise CampaignError("stage=qualification_gate: output qualification artifact SHA mismatch")
    try:
        verify_freeze(package_root, frozen, endpoint_snapshot, LIVE_MODELS, (256, 128, 64))
    except FreezeError as error:
        raise CampaignError("stage=freeze: verification failed") from error
    identity_path = output_dir / "run_identity.json"
    identity = _run_identity(manifest_path, models, endpoint_snapshot, concurrency, frozen, qualification_sha256)
    configured_snapshot = getattr(transport, "endpoint_snapshot", endpoint_snapshot)
    if configured_snapshot != endpoint_snapshot:
        raise CampaignError("stage=config: endpoint_snapshot differs from transport configuration")
    existing_identity = _read_json(identity_path, identity)
    if existing_identity != identity:
        raise CampaignError("stage=resume: run identity drift (manifest/protocol/code/models/endpoint/concurrency)")
    _atomic_json(identity_path, identity)
    items = load_and_gate_manifest(manifest_path, source_dir)
    checkpoint = output_dir / "results.json"
    records = _load_records(checkpoint)
    _validate_records(records, items, models, require_complete=False)
    lock = Lock()
    stop_event = Event()
    measured = _MeasuredTransport(transport, output_dir, checkpoint, stop_event)
    cells = tuple((item, model) for item in items for model in models)
    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = [executor.submit(_run_cell, item, model, measured, output_dir, recover_unknown, records, checkpoint, lock) for item, model in cells]
        for future in as_completed(futures):
            try:
                future.result()
            except BaseException:
                measured.halt()
                for queued in futures:
                    queued.cancel()
                raise
    if stop_event.is_set():
        raise CampaignHardStop("stage=campaign: global stop requested; inspect checkpoint and hard-stop evidence")
    _validate_records(records, items, models, require_complete=True)
    attempts = measured.attempts
    transient_rate = measured.known_transient_attempts / attempts if attempts else 0.0
    api_calls_current = attempts - measured.known_transient_attempts
    return {"manifest": str(manifest_path), "records": [records[key] for key in sorted(records)], "api_calls": api_calls_current, "api_calls_current": api_calls_current, "attempts": attempts, "attempts_current": attempts, "transient_rate": transient_rate, "highwater": measured.highwater, "gold_gate": "passed"}


def run_campaign(manifest_path: Path, output_dir: Path, transport: CampaignTransport, *, qualification_path: Path, models: Sequence[str] = LIVE_MODELS, source_dir: Path | None = None, recover_unknown: bool = False, endpoint_snapshot: str = "", concurrency: int = 1, freeze_path: Path | None = None) -> dict[str, object]:
    """Run only the pinned 360-item manifest after qualification verification."""
    _validate_pinned_manifest(manifest_path)
    package_root = Path(__file__).parent
    frozen = freeze_path or package_root / "data" / "manifests" / "stepgame_freeze.json"
    frozen_source = source_dir or package_root / "data" / "source"
    try:
        qualification_sha256 = validate_qualification(qualification_path, endpoint_snapshot, concurrency, LIVE_MODELS, QUALIFICATION_CANDIDATES, QUALIFICATION_STAGES, package_root / "data" / "manifests" / "stepgame_test.json", frozen_source, frozen, package_root / "stepgame_qualification.py")
    except LiveGateError as error:
        raise CampaignError(str(error)) from error
    artifact_bytes = qualification_path.read_bytes()
    if hashlib.sha256(artifact_bytes).hexdigest() != qualification_sha256:
        raise CampaignError("stage=qualification_gate: qualification artifact changed during validation")
    copied = output_dir / "qualification_artifact.json"
    try:
        existing = copied.read_bytes() if copied.exists() else None
    except OSError as error:
        raise CampaignError(f"stage=qualification_gate: cannot read existing output artifact path={copied}") from error
    if existing is not None and existing != artifact_bytes:
        raise CampaignError("stage=qualification_gate: existing output qualification artifact differs")
    if existing is None:
        _atomic_bytes(copied, artifact_bytes)
    return _run_campaign_unchecked(manifest_path, output_dir, transport, models=models, source_dir=source_dir, recover_unknown=recover_unknown, endpoint_snapshot=endpoint_snapshot, concurrency=concurrency, freeze_path=frozen, qualification_sha256=qualification_sha256)


class ResponsesTransport:
    """Small stdlib Responses client; secrets stay solely in process environment."""
    def __init__(self, base_url: str, api_key: str, endpoint_snapshot: str) -> None:
        normalized = base_url.rstrip("/")
        try:
            parsed = urllib.parse.urlsplit(normalized)
        except ValueError as error:
            raise CampaignError("stage=config: LLM_PROXY_BASE_URL invalid") from error
        if parsed.scheme != "https" or not parsed.hostname or parsed.username is not None or parsed.password is not None or parsed.query or parsed.fragment or parsed.path not in {"", "/v1"}:
            raise CampaignError("stage=config: LLM_PROXY_BASE_URL must be https host with optional /v1 path only")
        self.base_url, self.api_key, self.endpoint_snapshot = normalized, api_key, endpoint_snapshot

    @classmethod
    def from_environment(cls) -> "ResponsesTransport":
        base = os.environ.get("LLM_PROXY_BASE_URL")
        key = os.environ.get("LLM_PROXY_API_KEY")
        snapshot = os.environ.get("STEPGAME_ENDPOINT_SNAPSHOT")
        if not base or not key or not snapshot:
            raise CampaignError("stage=config: LLM_PROXY_BASE_URL/API_KEY/STEPGAME_ENDPOINT_SNAPSHOT required")
        return cls(base, key, snapshot)

    def request(self, request: dict[str, object], idempotency_key: str) -> dict[str, object]:
        payload = json.dumps(request).encode("utf-8")
        target = f"{self.base_url}/responses"
        outgoing = urllib.request.Request(target, payload, {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json", "Idempotency-Key": idempotency_key, "X-StepGame-Endpoint-Snapshot": self.endpoint_snapshot}, method="POST")
        try:
            with urllib.request.urlopen(outgoing, timeout=600) as response:
                value = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            if error.code == 429 or 500 <= error.code < 600:
                raise CampaignTransientError(f"stage=http endpoint=/responses status={error.code}") from error
            raise CampaignError(f"stage=http endpoint=/responses status={error.code}") from error
        except (TimeoutError, socket.timeout, urllib.error.URLError) as error:
            raise CampaignHardStop("stage=http endpoint=/responses: unknown transport outcome") from error
        if not isinstance(value, dict):
            raise CampaignError("stage=http endpoint=/responses: non-object response")
        return value


def main() -> None:
    parser = argparse.ArgumentParser(description="运行冻结的 StepGame 全量 live campaign；模型固定为已资格验证的两款模型。")
    parser.add_argument("--manifest", required=True, type=Path, help="冻结的 StepGame manifest JSON 文件路径")
    parser.add_argument("--output-dir", required=True, type=Path, help="写入 results、response 审计及 hard-stop 证据的目录路径")
    parser.add_argument("--source-dir", required=True, type=Path, help="manifest 的冻结 source 文件与 correct.py 所在目录路径")
    parser.add_argument("--concurrency", required=True, type=int, help="资格验证后获准的并发上限，例如 256")
    parser.add_argument("--qualification-path", required=True, type=Path, help="同一 endpoint 快照的资格验证 artifact JSON 路径")
    parser.add_argument("--recover-unknown", action="store_true", help="仅在操作员确认未知结果后，允许复用幂等键恢复该请求")
    parser.add_argument("--freeze-path", type=Path, help="冻结绑定 JSON 路径；默认使用包内 data/manifests/stepgame_freeze.json")
    args = parser.parse_args()
    transport = ResponsesTransport.from_environment()
    report = run_campaign(
        args.manifest,
        args.output_dir,
        transport,
        qualification_path=args.qualification_path,
        source_dir=args.source_dir,
        recover_unknown=args.recover_unknown,
        endpoint_snapshot=transport.endpoint_snapshot,
        concurrency=args.concurrency,
        freeze_path=args.freeze_path,
    )
    summary = {key: value for key, value in report.items() if key != "records"}
    summary["record_count"] = len(report["records"])
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
