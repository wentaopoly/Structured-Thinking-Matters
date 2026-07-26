"""Offline-testable arm runner.  It never hides protocol failures or retries."""
from __future__ import annotations

import json
from typing import Mapping, Sequence

import clutrr_checkpoint as checkpoint
import clutrr_protocol as protocol
from clutrr_common import ErrorClass, classify_error
from clutrr_transport import base_request, send_responses


ARM_ORDER = ("Direct1", "Gold1", "Prose2", "Structured2")


def _text(raw: Mapping[str, object]) -> str:
    text = raw.get("output_text")
    if not isinstance(text, str):
        raise protocol.ProtocolFormatError("response has no output_text")
    return text


def _tool_graph(raw: Mapping[str, object]) -> dict[str, object]:
    output = raw.get("output")
    if not isinstance(output, list) or len(output) != 1 or not isinstance(output[0], dict):
        raise protocol.ProtocolFormatError("expected exactly one KinshipGraph tool call")
    call = output[0]
    if call.get("name") != "KinshipGraph" or not isinstance(call.get("arguments"), str):
        raise protocol.ProtocolFormatError("invalid KinshipGraph tool call")
    graph = json.loads(call["arguments"])
    if not isinstance(graph, dict) or set(graph) != {"nodes", "edges"}:
        raise protocol.ProtocolFormatError("invalid KinshipGraph arguments")
    return graph


def _graph_from_text(raw: Mapping[str, object]) -> dict[str, object]:
    return protocol.parse_kinship_graph(_text(raw))


def _send(state: Mapping[str, object], client: object, request: Mapping[str, object], turn: int,
          max_attempts: int) -> tuple[dict[str, object], dict[str, object] | None, str | None]:
    current = dict(state)
    for attempt in range(1, max_attempts + 1):
        request_id = f"{current['example_id']}-t{turn}-a{attempt}"
        current = checkpoint.request_started(current, turn, attempt, request_id)
        try:
            result = send_responses(client, request)
            current = checkpoint.terminal_response(current, turn, attempt, {
                "response": result.response, "started_ns": result.started_ns, "finished_ns": result.finished_ns,
            })
            return current, result.response, None
        except Exception as error:
            error_class = classify_error(error)
            current = checkpoint.terminal_failure(current, turn, attempt, error_class.value, str(error))
            if error_class is not ErrorClass.FALLBACK_ELIGIBLE:
                return current, None, error_class.value
    return current, None, "fallback_eligible"


def _one_turn_request(item: Mapping[str, object], model: str) -> dict[str, object]:
    story = item["story"]
    query = item["query"]
    if not isinstance(story, str) or not isinstance(query, dict):
        raise ValueError("manifest item has no story or query")
    subject, object_ = query.get("subject"), query.get("object")
    if not isinstance(subject, str) or not isinstance(object_, str):
        raise ValueError("manifest query has invalid names")
    prompt = story + f"\nWhat is the relation of {subject} to {object_}? Return exactly JSON: {{\"answer\": relation}}."
    return base_request(model, prompt)


def _first_request(item: Mapping[str, object], arm: str, model: str) -> dict[str, object]:
    edges = item["selected_edges"]
    if not isinstance(edges, list):
        raise ValueError("manifest item has no selected_edges")
    prompt = protocol.build_turn1_prompt(edges)
    if arm == "Structured2":
        tool = protocol.KINSHIP_GRAPH_TOOL
        return base_request(model, prompt, tools=[tool], tool_choice={"type": "function", "name": "KinshipGraph"})
    return base_request(model, prompt)


def _second_request(item: Mapping[str, object], model: str, graph: Mapping[str, object]) -> dict[str, object]:
    query = item["query"]
    if not isinstance(query, dict):
        raise ValueError("manifest item has no query")
    prompt = protocol.build_turn2_prompt(query) + "\nVisible extracted graph: " + json.dumps(graph, sort_keys=True, separators=(",", ":"))
    return base_request(model, prompt)


def _result(item: Mapping[str, object], arm: str, state: Mapping[str, object], prediction: str | None,
            failure: str | None) -> dict[str, object]:
    gold = item.get("answer")
    correct = prediction is not None and prediction == gold and failure is None
    return {"example_id": item["example_id"], "arm": arm, "gold": gold, "prediction": prediction,
            "outcome": "correct" if correct else "incorrect", "failure_class": failure,
            "turns": state["turns"], "checkpoint": state}


def run_item(item: Mapping[str, object], *, arm: str, client: object, model: str,
             max_attempts: int = 1) -> dict[str, object]:
    if arm not in ARM_ORDER:
        raise ValueError(f"unknown arm: {arm}")
    state = checkpoint.new_state(str(item["example_id"]), max_attempts)
    if arm in {"Direct1", "Gold1"}:
        state, raw, failure = _send(state, client, _one_turn_request(item, model), 1, max_attempts)
        if raw is None:
            return _result(item, arm, state, None, failure)
        try:
            return _result(item, arm, state, protocol.parse_ontology_answer(_text(raw)), None)
        except protocol.ProtocolFormatError:
            state = checkpoint.protocol_incorrect(state, 1, "invalid_terminal_answer")
            return _result(item, arm, state, None, "item_protocol_incorrect")
    state, raw, failure = _send(state, client, _first_request(item, arm, model), 1, max_attempts)
    if raw is None:
        state = checkpoint.block_turn(state, 2, failure or "turn_one_failed")
        return _result(item, arm, state, None, failure)
    try:
        graph = protocol.parse_kinship_graph(json.dumps(_tool_graph(raw))) if arm == "Structured2" else _graph_from_text(raw)
    except (protocol.ProtocolFormatError, ValueError, json.JSONDecodeError):
        state = checkpoint.protocol_incorrect(state, 1, "invalid_turn_one_graph")
        state = checkpoint.block_turn(state, 2, "item_protocol_incorrect")
        return _result(item, arm, state, None, "item_protocol_incorrect")
    state, raw, failure = _send(state, client, _second_request(item, model, graph), 2, max_attempts)
    if raw is None:
        return _result(item, arm, state, None, failure)
    try:
        return _result(item, arm, state, protocol.parse_ontology_answer(_text(raw)), None)
    except protocol.ProtocolFormatError:
        state = checkpoint.protocol_incorrect(state, 2, "invalid_terminal_answer")
        return _result(item, arm, state, None, "item_protocol_incorrect")


def logical_call_accounting(item_ids: Sequence[str], *, t1_outcomes: Mapping[str, Mapping[str, str]]) -> dict[str, int]:
    direct_and_gold = 2 * len(item_ids)
    t1 = 2 * len(item_ids)
    allowed_t2 = sum(1 for item_id in item_ids for arm in ("Prose2_T1", "Structured2_T1")
                     if t1_outcomes.get(item_id, {}).get(arm) == "success")
    return {"planned_logical_calls": direct_and_gold + t1 + allowed_t2,
            "blocked_calls": 2 * len(item_ids) - allowed_t2}


def attempt_accounting(events: Sequence[Mapping[str, object]]) -> dict[str, int]:
    calls = {str(event["logical_call_id"]) for event in events}
    sent = [event for event in events if isinstance(event.get("attempt"), int) and event["attempt"] > 0]
    return {"logical_calls": len(calls), "attempts_sent": len(sent), "retries": sum(event["attempt"] > 1 for event in sent),
            "blocked": sum(event["status"] == "blocked" for event in events),
            "terminal_success": sum(event["status"] == "success" for event in events),
            "terminal_incorrect": sum(event["status"] == "item_protocol_incorrect" for event in events)}
