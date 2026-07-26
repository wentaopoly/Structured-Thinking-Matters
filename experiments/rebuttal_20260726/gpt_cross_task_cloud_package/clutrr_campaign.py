#!/usr/bin/env python3
"""Resume-safe Terra/Luna CLUTRR four-arm campaign runner."""
from __future__ import annotations

import argparse
import concurrent.futures
from contextlib import nullcontext
from dataclasses import dataclass
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import sys
from threading import Event, Lock
import time
import traceback
from typing import Mapping, Sequence
from urllib.parse import urlsplit

from clutrr_common import canonical_sha256, durable_json, sha256_file, stabilize_run_tree
from clutrr_concurrency import HalfOpenTickTracker
from clutrr_metrics import paired_comparison, primary_metrics
from clutrr_source import validate_frozen_artifacts
from clutrr_protocol import (
    KINSHIP_GRAPH_TOOL,
    ProtocolFormatError,
    build_direct_prompt,
    build_gold_prompt,
    build_graph_turn1_prompt,
    build_prose_turn1_prompt,
    build_turn2_prompt,
    materialize_prose,
    parse_kinship_graph,
    parse_ontology_answer,
    parse_prose_inventory,
    validate_visible_graph,
)


MODELS = ("gpt-5.6-terra", "gpt-5.6-luna")
ARMS = ("Direct1", "Prose2", "Structured2", "Gold1")
MAX_CONCURRENCY = 256
TIMEOUT_SECONDS = 480
MAX_ATTEMPTS = 5
TURN1_MAX_OUTPUT_TOKENS = 4096
TURN2_MAX_OUTPUT_TOKENS = 2048
PROTOCOL = {
    "name": "clutrr_gpt_cross_task_v2_inverse_normalized",
    "api": "responses",
    "reasoning_effort": "high",
    "turn1_max_output_tokens": TURN1_MAX_OUTPUT_TOKENS,
    "turn2_max_output_tokens": TURN2_MAX_OUTPUT_TOKENS,
    "timeout_seconds": TIMEOUT_SECONDS,
    "max_attempts": MAX_ATTEMPTS,
    "temperature": None,
    "top_p": None,
    "turn1_query_blind": True,
    "turn2_story_free": True,
    "turn1_visible_edge_policy": "exact_or_declared_inverse_on_same_explicit_adjacency",
    "arms": {"Direct1": 1, "Prose2": 2, "Structured2": 2, "Gold1": 1},
}


class GlobalHardStop(RuntimeError):
    """A campaign-level invariant or endpoint identity failed."""


@dataclass(frozen=True)
class Environment:
    base_url: str
    api_key: str
    endpoint_snapshot: str


def validate_concurrency(value: object) -> int:
    if isinstance(value, bool):
        raise ValueError("concurrency must be an integer from 1 to 256")
    try:
        parsed = int(value)
    except (TypeError, ValueError) as error:
        raise ValueError("concurrency must be an integer from 1 to 256") from error
    if str(parsed) != str(value) and not isinstance(value, int):
        raise ValueError("concurrency must be an integer from 1 to 256")
    if not 1 <= parsed <= MAX_CONCURRENCY:
        raise ValueError("concurrency must be an integer from 1 to 256")
    return parsed


def campaign_item_key(model: str, example_id: object) -> str:
    if model not in MODELS or not isinstance(example_id, str) or not example_id:
        raise ValueError("campaign item key needs an approved model and example_id")
    return f"{model}__{example_id}"


def _request(model: str, prompt: str, max_tokens: int) -> dict[str, object]:
    return {
        "model": model,
        "input": prompt,
        "reasoning": {"effort": "high"},
        "max_output_tokens": max_tokens,
    }


def arm_plans(item: Mapping[str, object], model: str) -> dict[str, list[dict[str, object]]]:
    story, query, edges = item.get("story"), item.get("query"), item.get("selected_edges")
    if not isinstance(story, str) or not isinstance(query, Mapping) or not isinstance(edges, list):
        raise ValueError("manifest item lacks story/query/selected_edges")
    structured = _request(model, build_graph_turn1_prompt(story), TURN1_MAX_OUTPUT_TOKENS)
    structured = {
        **structured,
        "tools": [KINSHIP_GRAPH_TOOL],
        "tool_choice": {"type": "function", "name": "KinshipGraph"},
    }
    placeholder = build_turn2_prompt(query) + "\n\nTurn 1 state:\n<TURN1_STATE>"
    return {
        "Direct1": [_request(model, build_direct_prompt(story, query), TURN2_MAX_OUTPUT_TOKENS)],
        "Gold1": [_request(model, build_gold_prompt(edges, query), TURN2_MAX_OUTPUT_TOKENS)],
        "Prose2": [
            _request(model, build_prose_turn1_prompt(story), TURN1_MAX_OUTPUT_TOKENS),
            _request(model, placeholder, TURN2_MAX_OUTPUT_TOKENS),
        ],
        "Structured2": [
            structured,
            _request(model, placeholder, TURN2_MAX_OUTPUT_TOKENS),
        ],
    }


def _environment() -> Environment:
    base = os.environ.get("LLM_PROXY_BASE_URL", "").rstrip("/")
    key = os.environ.get("LLM_PROXY_API_KEY", "")
    snapshot = os.environ.get("CLUTRR_ENDPOINT_SNAPSHOT", "")
    parsed = urlsplit(base)
    if (
        parsed.scheme != "https"
        or not parsed.netloc
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
    ):
        raise GlobalHardStop("LLM_PROXY_BASE_URL must be a credential-free HTTPS URL")
    if not key or not snapshot:
        raise GlobalHardStop("LLM_PROXY_API_KEY and CLUTRR_ENDPOINT_SNAPSHOT are required")
    if (
        len(snapshot) > 200
        or not snapshot
        or any(not (character.isalnum() or character in "._:-") for character in snapshot)
    ):
        raise GlobalHardStop("CLUTRR_ENDPOINT_SNAPSHOT contains unsafe characters")
    return Environment(base, key, snapshot)


def _response_dump(response: object) -> dict[str, object]:
    raw = response.model_dump() if hasattr(response, "model_dump") else response
    if not isinstance(raw, dict):
        raise GlobalHardStop("Responses result is not an object")
    if not isinstance(raw.get("id"), str) or not isinstance(raw.get("model"), str):
        raise GlobalHardStop("Responses result lacks response id/model")
    output_text = getattr(response, "output_text", None)
    return {**raw, "output_text": output_text} if isinstance(output_text, str) else raw


def _output_text(raw: Mapping[str, object]) -> str:
    value = raw.get("output_text")
    if not isinstance(value, str) or not value.strip():
        raise ProtocolFormatError("response has no nonempty output_text")
    return value


def _tool_graph(raw: Mapping[str, object]) -> dict[str, list[object]]:
    output = raw.get("output")
    if not isinstance(output, list):
        raise ProtocolFormatError("structured turn 1 has no output list")
    calls = [
        item
        for item in output
        if isinstance(item, Mapping) and item.get("type") == "function_call"
    ]
    if len(calls) != 1 or calls[0].get("name") != "KinshipGraph":
        raise ProtocolFormatError("structured turn 1 needs exactly one KinshipGraph call")
    arguments = calls[0].get("arguments")
    if not isinstance(arguments, str):
        raise ProtocolFormatError("KinshipGraph arguments are missing")
    return parse_kinship_graph(arguments)


def _redact(message: object, key: str) -> str:
    return str(message).replace(key, "[REDACTED]")


def _error_kind(error: BaseException) -> str:
    status = getattr(error, "status_code", None)
    message = str(error).lower()
    error_type = type(error).__name__
    if status in {401, 403} or any(token in message for token in ("api key", "authentication", "unauthorized")):
        return "global_hard_stop"
    if isinstance(status, int) and status not in {408, 409, 429} and status < 500:
        return "global_hard_stop"
    if error_type in {
        "APITimeoutError",
        "APIConnectionError",
        "RateLimitError",
        "InternalServerError",
    }:
        return "fallback_eligible"
    if isinstance(error, (TimeoutError, ConnectionError, OSError)) or status in {408, 409, 429} or (
        isinstance(status, int) and status >= 500
    ):
        return "fallback_eligible"
    return "global_hard_stop"


def _request_outcome_may_be_unknown(error: BaseException) -> bool:
    return isinstance(error, (TimeoutError, ConnectionError, OSError)) or type(error).__name__ in {
        "APITimeoutError",
        "APIConnectionError",
    }


class Caller:
    def __init__(
        self,
        *,
        client: object,
        state: dict[str, object],
        checkpoint: Path,
        model: str,
        environment: Environment,
        stop: Event | None = None,
        tracker: HalfOpenTickTracker | None = None,
        retry_unknown_with_idempotency: bool = False,
    ) -> None:
        self.client = client
        self.state = state
        self.checkpoint = checkpoint
        self.model = model
        self.environment = environment
        self.stop = stop
        self.tracker = tracker
        self.retry_unknown_with_idempotency = retry_unknown_with_idempotency

    def _save(self) -> None:
        durable_json(self.checkpoint, self.state)

    def call(self, arm: str, stage: str, request: Mapping[str, object]) -> dict[str, object]:
        if self.stop is not None and self.stop.is_set():
            raise GlobalHardStop("campaign stopped before sending another logical call")
        arm_state = self.state["arms"].setdefault(arm, {"status": "running", "calls": {}, "events": []})
        call_state = arm_state["calls"].setdefault(stage, {"attempts": []})
        if isinstance(call_state.get("response"), dict):
            return call_state["response"]
        recovered_unknown = False
        for attempt_event in call_state["attempts"]:
            if attempt_event.get("status") in {"started", "unknown_request_hard_stop"}:
                attempt_event["status"] = (
                    "unknown_retry_authorized"
                    if self.retry_unknown_with_idempotency
                    else "unknown"
                )
                attempt_event["recovered_at"] = time.time()
                recovered_unknown = True
        self._save()
        if recovered_unknown and not self.retry_unknown_with_idempotency:
            raise GlobalHardStop(
                f"arm={arm} stage={stage}: prior request outcome is unknown; refusing automatic resend"
            )
        start_attempt = len(call_state["attempts"]) + 1
        idempotency_key = hashlib.sha256(
            json.dumps(
                {
                    "endpoint_snapshot": self.environment.endpoint_snapshot,
                    "item_key": self.state["item_key"],
                    "arm": arm,
                    "stage": stage,
                    "request": dict(request),
                },
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest()
        wire_request = {
            **dict(request),
            "extra_headers": {"Idempotency-Key": idempotency_key},
        }
        for attempt in range(start_attempt, MAX_ATTEMPTS + 1):
            if self.stop is not None and self.stop.is_set():
                raise GlobalHardStop("campaign stopped before a retry")
            event = {
                "attempt": attempt,
                "status": "started",
                "request_started_at": time.time(),
                "endpoint": self.environment.base_url,
                "endpoint_snapshot": self.environment.endpoint_snapshot,
                "request": wire_request,
            }
            call_state["attempts"].append(event)
            self._save()
            entered_ns = time.monotonic_ns()
            try:
                tracking = self.tracker.tick() if self.tracker is not None else nullcontext()
                with tracking:
                    response = self.client.responses.create(
                        **wire_request,
                        timeout=TIMEOUT_SECONDS,
                    )
                exited_ns = time.monotonic_ns()
                raw = _response_dump(response)
                if raw["model"] != self.model:
                    event.update({
                        "status": "global_hard_stop",
                        "api_enter_ns": entered_ns,
                        "api_exit_ns": exited_ns,
                        "response_id": raw["id"],
                        "response_model": raw["model"],
                    })
                    call_state["rejected_response"] = raw
                    self._save()
                    raise GlobalHardStop(
                        f"response model mismatch: expected {self.model}, got {raw['model']}"
                    )
                event.update({
                    "status": "response",
                    "api_enter_ns": entered_ns,
                    "api_exit_ns": exited_ns,
                    "response_id": raw["id"],
                })
                call_state["response"] = raw
                call_state["request"] = wire_request
                self._save()
                return raw
            except GlobalHardStop:
                raise
            except BaseException as error:
                exited_ns = time.monotonic_ns()
                kind = _error_kind(error)
                event.update({
                    "status": (
                        "unknown_request_hard_stop"
                        if _request_outcome_may_be_unknown(error)
                        else "error"
                    ),
                    "api_enter_ns": entered_ns,
                    "api_exit_ns": exited_ns,
                    "error_class": kind,
                    "error_type": type(error).__name__,
                    "error": _redact(error, self.environment.api_key),
                })
                self._save()
                if _request_outcome_may_be_unknown(error):
                    raise GlobalHardStop(event["error"]) from error
                if kind == "global_hard_stop":
                    raise GlobalHardStop(event["error"]) from error
                if attempt < MAX_ATTEMPTS:
                    time.sleep((1.0, 2.2, 4.4, 8.6)[attempt - 1])
        raise ConnectionError(f"arm={arm} stage={stage}: transport failed after five attempts")


def _state(item: Mapping[str, object], model: str, checkpoint: Path) -> dict[str, object]:
    if checkpoint.exists():
        value = json.loads(checkpoint.read_text(encoding="utf-8"))
        if value.get("example") != item or value.get("model") != model:
            raise GlobalHardStop(f"checkpoint provenance drift: {checkpoint}")
        return value
    return {
        "item_key": campaign_item_key(model, item["example_id"]),
        "model": model,
        "example": dict(item),
        "arms": {},
        "created_at": time.time(),
    }


def _protocol_incorrect(
    caller: Caller,
    arm: str,
    stage: str,
    error: BaseException,
    block_turn2: bool = False,
) -> None:
    arm_state = caller.state["arms"][arm]
    arm_state.update({
        "status": "incorrect",
        "failure_class": "item_protocol_incorrect",
        "failure_stage": stage,
        "error": str(error),
    })
    if block_turn2:
        arm_state["calls"]["turn2"] = {"status": "blocked_upstream_protocol"}
    caller._save()


def _answer_arm(
    caller: Caller,
    arm: str,
    request: Mapping[str, object],
    *,
    stage: str = "answer",
) -> None:
    raw = caller.call(arm, stage, request)
    try:
        prediction = parse_ontology_answer(_output_text(raw))
    except ProtocolFormatError as error:
        _protocol_incorrect(caller, arm, stage, error)
        return
    gold = caller.state["example"]["answer"]
    caller.state["arms"][arm].update({
        "status": "complete",
        "prediction": prediction,
        "gold": gold,
        "outcome": "correct" if prediction == gold else "incorrect",
        "completed_at": time.time(),
    })
    caller._save()


def _two_turn_arm(caller: Caller, arm: str, requests: Sequence[Mapping[str, object]]) -> None:
    raw = caller.call(arm, "turn1", requests[0])
    item = caller.state["example"]
    visible_edges = item["selected_edges"]
    try:
        if arm == "Structured2":
            visible_graph = validate_visible_graph(_tool_graph(raw), visible_edges)
            state_text = canonical_graph(visible_graph)
        else:
            visible_graph = validate_visible_graph(
                parse_prose_inventory(_output_text(raw)),
                visible_edges,
            )
            state_text = materialize_prose(visible_graph["edges"])
    except ProtocolFormatError as error:
        _protocol_incorrect(caller, arm, "turn1", error, block_turn2=True)
        return
    query = item["query"]
    turn2_prompt = build_turn2_prompt(query) + f"\n\nTurn 1 state:\n{state_text}"
    request = _request(caller.model, turn2_prompt, TURN2_MAX_OUTPUT_TOKENS)
    _answer_arm(caller, arm, request, stage="turn2")
    caller.state["arms"][arm]["materialized_turn1"] = state_text
    caller._save()


def canonical_graph(graph: Mapping[str, object]) -> str:
    return json.dumps(graph, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _run_item(
    item: Mapping[str, object],
    model: str,
    output: Path,
    environment: Environment,
    stop: Event,
    client: object,
    tracker: HalfOpenTickTracker,
    retry_unknown_with_idempotency: bool,
) -> Path:
    checkpoint = output / "checkpoints" / f"{campaign_item_key(model, item['example_id'])}.json"
    state = _state(item, model, checkpoint)
    plans = arm_plans(item, model)
    caller = Caller(
        client=client,
        state=state,
        checkpoint=checkpoint,
        model=model,
        environment=environment,
        stop=stop,
        tracker=tracker,
        retry_unknown_with_idempotency=retry_unknown_with_idempotency,
    )
    arm_order = item.get("arm_order")
    if not isinstance(arm_order, list) or set(arm_order) != set(ARMS):
        raise GlobalHardStop(f"item={item['example_id']}: invalid arm_order")
    try:
        for arm in arm_order:
            if stop.is_set():
                raise GlobalHardStop("campaign stopped before starting another arm")
            arm_state = state["arms"].get(arm, {})
            if arm_state.get("status") in {"complete", "incorrect"}:
                continue
            if arm in {"Direct1", "Gold1"}:
                _answer_arm(caller, arm, plans[arm][0])
            else:
                _two_turn_arm(caller, arm, plans[arm])
    except BaseException:
        stop.set()
        raise
    return checkpoint


def functional_subset(items: Sequence[Mapping[str, object]]) -> list[dict[str, object]]:
    by_cell: dict[tuple[int, int], list[dict[str, object]]] = {}
    for raw_item in items:
        item = dict(raw_item)
        task, length = item.get("task"), item.get("length")
        if type(task) is not int or type(length) is not int:
            raise GlobalHardStop("functional subset item lacks integer task/length")
        by_cell.setdefault((task, length), []).append(item)
    frozen_cells = {(task, length) for task in (1, 4) for length in (5, 6, 7, 8)}
    if set(by_cell) != frozen_cells or any(len(by_cell[cell]) < 2 for cell in frozen_cells):
        raise GlobalHardStop("functional subset does not cover two items in every frozen cell")
    return [
        item
        for cell in sorted(frozen_cells)
        for item in sorted(by_cell[cell], key=lambda value: str(value["example_id"]))[:2]
    ]


def _manifest(
    path: Path,
    subset: str,
    *,
    require_frozen: bool,
) -> tuple[list[dict[str, object]], str, dict[str, object]]:
    provenance = (
        validate_frozen_artifacts(path)
        if require_frozen
        else {"mode": "test", "manifest_sha256": sha256_file(path)}
    )
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list) or not raw:
        raise GlobalHardStop("manifest must be a nonempty JSON list")
    items = [dict(item) for item in raw if isinstance(item, Mapping)]
    if len(items) != len(raw):
        raise GlobalHardStop("manifest contains a non-object item")
    if subset == "functional":
        items = functional_subset(items)
    elif subset != "all":
        raise GlobalHardStop("subset must be functional or all")
    return items, sha256_file(path), provenance


def _code_hashes() -> dict[str, str]:
    root = Path(__file__).resolve().parent
    names = (
        "clutrr_campaign.py",
        "clutrr_common.py",
        "clutrr_concurrency.py",
        "clutrr_metrics.py",
        "clutrr_protocol.py",
        "clutrr_manifest.py",
        "clutrr_qualification.py",
        "clutrr_source.py",
        "requirements-live.txt",
    )
    return {name: sha256_file(root / name) for name in names}


def _run_identity(
    *,
    manifest_hash: str,
    subset: str,
    models: Sequence[str],
    concurrency: int,
    environment: Environment,
    source_provenance: Mapping[str, object],
    execution_gate: Mapping[str, object],
    retry_unknown_with_idempotency: bool,
) -> dict[str, object]:
    return {
        "protocol": PROTOCOL,
        "protocol_sha256": canonical_sha256(PROTOCOL),
        "manifest_sha256": manifest_hash,
        "subset": subset,
        "models": list(models),
        "concurrency_initial": concurrency,
        "endpoint": environment.base_url,
        "endpoint_snapshot": environment.endpoint_snapshot,
        "source_provenance": dict(source_provenance),
        "execution_gate": dict(execution_gate),
        "recovery_policy": {
            "retry_unknown_with_same_idempotency_key": retry_unknown_with_idempotency,
        },
        "code_sha256": _code_hashes(),
    }


def _read_gate_json(path: Path, description: str) -> dict[str, object]:
    if not path.is_file() or path.is_symlink():
        raise GlobalHardStop(f"{description} must be a regular JSON file: {path}")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise GlobalHardStop(f"{description} must contain a JSON object")
    return value


def _execution_gate(
    *,
    subset: str,
    source_provenance: Mapping[str, object],
    models: Sequence[str],
    concurrency: int,
    environment: Environment,
    require_frozen: bool,
    functional_results: Path | None,
    qualification_ladder: Path | None,
) -> dict[str, object]:
    if not require_frozen:
        return {"stage": "test", "enforced": False}
    mode = source_provenance.get("mode")
    if subset == "functional":
        if mode != "dev":
            raise GlobalHardStop("functional smoke requires the frozen dev manifest")
        return {"stage": "functional", "enforced": True}
    if mode != "full":
        raise GlobalHardStop("--subset all requires the frozen full manifest")
    if functional_results is None or qualification_ladder is None:
        raise GlobalHardStop(
            "full run requires --functional-results and --qualification-ladder"
        )
    functional = _read_gate_json(functional_results, "functional results")
    functional_run = functional.get("run")
    checkpoints = functional.get("checkpoints")
    if not isinstance(functional_run, Mapping) or not isinstance(checkpoints, list):
        raise GlobalHardStop("functional results lacks run/checkpoints")
    expected_functional = {
        "subset": "functional",
        "models": list(models),
        "endpoint": environment.base_url,
        "endpoint_snapshot": environment.endpoint_snapshot,
        "protocol_sha256": canonical_sha256(PROTOCOL),
    }
    if any(functional_run.get(key) != value for key, value in expected_functional.items()):
        raise GlobalHardStop("functional results provenance/protocol/code drift")
    if (
        not isinstance(functional_run.get("source_provenance"), Mapping)
        or functional_run["source_provenance"].get("mode") != "dev"
        or len(checkpoints) != 16 * len(models)
        or any(
            not isinstance(checkpoint, Mapping)
            or not isinstance(checkpoint.get("arms"), Mapping)
            or any(
                not isinstance(checkpoint["arms"].get(arm), Mapping)
                or checkpoint["arms"][arm].get("status") not in {"complete", "incorrect"}
                for arm in ARMS
            )
            for checkpoint in checkpoints
        )
    ):
        raise GlobalHardStop("functional results is incomplete")
    ladder = _read_gate_json(qualification_ladder, "qualification ladder")
    selection_basis = ladder.get("selection_basis", "pre_registered_gate")
    if ladder.get("selected_concurrency") != concurrency:
        raise GlobalHardStop("qualification selected concurrency does not match full run")
    if selection_basis == "user_explicit_override":
        selected_report_value = ladder.get("selected_report")
        selected_report_hash = ladder.get("selected_report_sha256")
        if not isinstance(selected_report_value, str) or not isinstance(selected_report_hash, str):
            raise GlobalHardStop("qualification override lacks selected report provenance")
        selected_report = Path(selected_report_value)
        if not selected_report.is_absolute():
            selected_report = qualification_ladder.parent / selected_report
        if sha256_file(selected_report) != selected_report_hash:
            raise GlobalHardStop("qualification override selected report SHA-256 drift")
        selected = _read_gate_json(selected_report, "qualification selected report")
    else:
        reports = ladder.get("reports")
        if not isinstance(reports, list) or not reports:
            raise GlobalHardStop("qualification ladder lacks reports")
        selected = reports[-1]
    override_is_supported = (
        isinstance(selected, Mapping)
        and selection_basis == "user_explicit_override"
        and selected.get("reason") == "qualification_gate_failed"
        and selected.get("tracker_highwater") == concurrency
        and selected.get("max_overlap") == concurrency
        and selected.get("status_counts") == {"response": concurrency}
        and selected.get("fallback_error_rate") == 0
        and selected.get("rate_error_rate") == 0
        and selected.get("global_hard_stop_count") == 0
        and selected.get("unknown_count") == 0
        and functional_run.get("code_sha256") == selected.get("code_sha256")
    )
    if (
        not isinstance(selected, Mapping)
        or selected.get("candidate") != concurrency
        or (selected.get("passed") is not True and not override_is_supported)
        or selected.get("endpoint") != environment.base_url
        or selected.get("endpoint_snapshot") != environment.endpoint_snapshot
        or selected.get("protocol_sha256") != canonical_sha256(PROTOCOL)
        or (
            not override_is_supported
            and selected.get("code_sha256") != _code_hashes()
        )
        or selected.get("manifest_sha256")
        != "be5fc7dadc0f327515f80b4f76a9b2a8b2a6264276de76f84b8e0ad68ec43834"
    ):
        raise GlobalHardStop("qualification report provenance/gate drift")
    return {
        "stage": "full",
        "enforced": True,
        "functional_results": str(functional_results),
        "functional_results_sha256": sha256_file(functional_results),
        "qualification_ladder": str(qualification_ladder),
        "qualification_ladder_sha256": sha256_file(qualification_ladder),
        "selected_concurrency": concurrency,
        "selection_basis": selection_basis,
        "pre_registered_latency_gate_overridden": override_is_supported,
        "selected_p99_seconds": selected.get("p99_seconds"),
    }


def _prepare_run(output: Path, expected: Mapping[str, object], n_items: int) -> None:
    output.mkdir(parents=True, exist_ok=True)
    stabilized = stabilize_run_tree(output)
    if not stabilized["stable"]:
        raise GlobalHardStop(f"run tree failed recovery stabilization: {stabilized}")
    run_file = output / "run.json"
    if run_file.exists():
        prior = json.loads(run_file.read_text(encoding="utf-8"))
        for key, value in expected.items():
            if prior.get(key) != value:
                raise GlobalHardStop(f"refusing resume: run identity drift at {key}")
        return
    durable_json(run_file, {
        **dict(expected),
        "created_at": time.time(),
        "n_item_model_pairs": n_items,
        "python": sys.version,
        "openai_sdk": importlib.metadata.version("openai"),
        "concurrency_history": [{"value": expected["concurrency_initial"], "reason": "initial"}],
    })


def _records_and_metrics(
    checkpoints: Sequence[Mapping[str, object]],
    models: Sequence[str],
) -> tuple[list[dict[str, object]], dict[str, object]]:
    records: list[dict[str, object]] = []
    for checkpoint in checkpoints:
        example = checkpoint.get("example")
        model = checkpoint.get("model")
        arms = checkpoint.get("arms")
        if not isinstance(example, Mapping) or model not in models or not isinstance(arms, Mapping):
            raise GlobalHardStop("checkpoint cannot be reconstructed into primary records")
        for arm in ARMS:
            arm_state = arms.get(arm)
            if not isinstance(arm_state, Mapping) or arm_state.get("status") not in {
                "complete",
                "incorrect",
            }:
                raise GlobalHardStop(
                    f"item={example.get('example_id')} arm={arm}: nonterminal checkpoint"
                )
            records.append({
                "example_id": example["example_id"],
                "model": model,
                "arm": arm,
                "gold": example["answer"],
                "prediction": arm_state.get("prediction"),
                "outcome": (
                    arm_state.get("outcome")
                    if arm_state.get("status") == "complete"
                    else "incorrect"
                ),
                "failure_class": arm_state.get("failure_class"),
                "failure_stage": arm_state.get("failure_stage"),
                "task": example["task"],
                "length": example["length"],
            })
    by_model: dict[str, object] = {}
    for model in models:
        model_records = [record for record in records if record["model"] == model]
        by_arm = {
            arm: [record for record in model_records if record["arm"] == arm]
            for arm in ARMS
        }
        by_model[model] = {
            "arms": {arm: primary_metrics(values) for arm, values in by_arm.items()},
            "structured_vs_prose": paired_comparison(
                by_arm["Structured2"],
                by_arm["Prose2"],
            ),
        }
    return records, {"models": by_model, "n_records": len(records)}


def run_campaign(
    manifest: Path,
    output: Path,
    models: Sequence[str],
    concurrency: int,
    subset: str,
    *,
    require_frozen: bool = True,
    functional_results: Path | None = None,
    qualification_ladder: Path | None = None,
    retry_unknown_with_idempotency: bool = False,
) -> None:
    from openai import DefaultHttpxClient, OpenAI
    import httpx

    environment = _environment()
    items, manifest_hash, source_provenance = _manifest(
        manifest,
        subset,
        require_frozen=require_frozen,
    )
    if any(model not in MODELS for model in models) or len(set(models)) != len(models):
        raise GlobalHardStop("models must be unique approved Terra/Luna identifiers")
    work = [(item, model) for item in items for model in models]
    execution_gate = _execution_gate(
        subset=subset,
        source_provenance=source_provenance,
        models=models,
        concurrency=concurrency,
        environment=environment,
        require_frozen=require_frozen,
        functional_results=functional_results,
        qualification_ladder=qualification_ladder,
    )
    expected = _run_identity(
        manifest_hash=manifest_hash,
        subset=subset,
        models=models,
        concurrency=concurrency,
        environment=environment,
        source_provenance=source_provenance,
        execution_gate=execution_gate,
        retry_unknown_with_idempotency=retry_unknown_with_idempotency,
    )
    _prepare_run(output, expected, len(work))
    completed = 0
    progress_lock = Lock()
    stop = Event()
    tracker = HalfOpenTickTracker(concurrency)

    def execute(pair: tuple[dict[str, object], str]) -> Path:
        nonlocal completed
        result = _run_item(
            pair[0],
            pair[1],
            output,
            environment,
            stop,
            client,
            tracker,
            retry_unknown_with_idempotency,
        )
        with progress_lock:
            completed += 1
            if completed % 10 == 0 or completed == len(work):
                print(f"progress {completed}/{len(work)} item-model pairs", flush=True)
        return result

    errors: list[str] = []
    http_client = DefaultHttpxClient(
        limits=httpx.Limits(
            max_connections=concurrency,
            max_keepalive_connections=concurrency,
        )
    )
    try:
        with OpenAI(
            base_url=environment.base_url,
            api_key=environment.api_key,
            timeout=TIMEOUT_SECONDS,
            max_retries=0,
            http_client=http_client,
        ) as client:
            with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as pool:
                futures = [pool.submit(execute, pair) for pair in work]
                for future in concurrent.futures.as_completed(futures):
                    try:
                        future.result()
                    except BaseException:
                        stop.set()
                        errors.append(traceback.format_exc())
                        for pending in futures:
                            pending.cancel()
                        break
    finally:
        http_client.close()
    if errors:
        durable_json(output / "hard_stop.json", {"at": time.time(), "errors": errors})
        raise GlobalHardStop(errors[0])
    checkpoints = [
        json.loads(path.read_text(encoding="utf-8"))
        for path in sorted((output / "checkpoints").glob("*.json"))
    ]
    if len(checkpoints) != len(work):
        raise GlobalHardStop(
            f"checkpoint cardinality drift: expected {len(work)}, got {len(checkpoints)}"
        )
    records, metrics = _records_and_metrics(checkpoints, models)
    durable_json(output / "results.json", {
        "run": json.loads((output / "run.json").read_text(encoding="utf-8")),
        "generated_at": time.time(),
        "client_concurrency": {
            "configured": concurrency,
            "observed_highwater": tracker.highwater,
            "trace_replay": HalfOpenTickTracker.replay(tracker.trace()),
        },
        "checkpoints": checkpoints,
    })
    durable_json(output / "records.json", records)
    durable_json(output / "metrics.json", metrics)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--models", nargs="+", default=list(MODELS), choices=MODELS)
    parser.add_argument("--concurrency", type=validate_concurrency, required=True)
    parser.add_argument("--subset", choices=("functional", "all"), required=True)
    parser.add_argument("--functional-results")
    parser.add_argument("--qualification-ladder")
    parser.add_argument("--retry-unknown-with-idempotency", action="store_true")
    args = parser.parse_args()
    run_campaign(
        Path(args.manifest).resolve(),
        Path(args.output).resolve(),
        tuple(args.models),
        args.concurrency,
        args.subset,
        functional_results=(
            Path(args.functional_results).resolve() if args.functional_results else None
        ),
        qualification_ladder=(
            Path(args.qualification_ladder).resolve()
            if args.qualification_ladder
            else None
        ),
        retry_unknown_with_idempotency=args.retry_unknown_with_idempotency,
    )


if __name__ == "__main__":
    main()
