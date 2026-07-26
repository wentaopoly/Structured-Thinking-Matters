"""Immutable, auditable checkpoint state for one CLUTRR item."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from typing import Mapping


class DurableSuccessExistsError(RuntimeError):
    """Raised when a completed logical call would be sent again."""


def _copy(state: Mapping[str, object]) -> dict[str, object]:
    return deepcopy(dict(state))


def _event(state: dict[str, object], kind: str, **details: object) -> dict[str, object]:
    events = state["events"]
    assert isinstance(events, list)
    events.append({"id": len(events) + 1, "kind": kind, "at": _now(), **details})
    return state


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_state(example_id: str, max_attempts: int = 2) -> dict[str, object]:
    if not example_id or max_attempts < 1:
        raise ValueError("example_id and a positive max_attempts are required")
    state: dict[str, object] = {
        "example_id": example_id, "max_attempts": max_attempts, "status": "pending",
        "turns": {}, "events": [],
    }
    return _event(state, "state_created")


def _turn(state: dict[str, object], turn: int) -> dict[str, object]:
    turns = state["turns"]
    assert isinstance(turns, dict)
    return turns.setdefault(str(turn), {"status": "pending", "attempts": []})


def may_send(state: Mapping[str, object], turn: int) -> bool:
    if state["status"] == "attempts_exhausted":
        return False
    turn_state = dict(state["turns"]).get(str(turn))
    if not isinstance(turn_state, dict):
        return True
    return turn_state["status"] in {"pending", "unknown", "retryable"}


def request_started(state: Mapping[str, object], turn: int, attempt: int, request_id: str) -> dict[str, object]:
    next_state = _copy(state)
    if not may_send(next_state, turn):
        raise DurableSuccessExistsError(f"turn {turn} cannot be resent")
    turn_state = _turn(next_state, turn)
    attempts = turn_state["attempts"]
    assert isinstance(attempts, list)
    if attempt != len(attempts) + 1:
        raise ValueError("attempt numbers must be contiguous")
    max_attempts = next_state["max_attempts"]
    assert isinstance(max_attempts, int)
    if attempt > max_attempts:
        raise ValueError("attempt exceeds max_attempts")
    turn_state["status"] = "in_flight"
    attempts.append({"attempt": attempt, "request_id": request_id, "status": "started"})
    return _event(next_state, "request_started", turn=turn, attempt=attempt, request_id=request_id)


def _terminal(state: Mapping[str, object], turn: int, attempt: int, status: str, **details: object) -> dict[str, object]:
    next_state = _copy(state)
    turn_state = _turn(next_state, turn)
    attempts = turn_state["attempts"]
    assert isinstance(attempts, list)
    if not attempts or attempts[-1]["attempt"] != attempt or attempts[-1]["status"] != "started":
        raise ValueError("terminal event must match the current started attempt")
    attempts[-1] = {**attempts[-1], "status": status, **details}
    turn_state["status"] = status
    return _event(next_state, f"terminal_{status}", turn=turn, attempt=attempt, **details)


def terminal_response(state: Mapping[str, object], turn: int, attempt: int, response: object) -> dict[str, object]:
    next_state = _terminal(state, turn, attempt, "success", response=response)
    next_state["status"] = "success"
    return next_state


def terminal_failure(state: Mapping[str, object], turn: int, attempt: int, error_class: str, error: str | None = None) -> dict[str, object]:
    next_state = _terminal(state, turn, attempt, error_class, error=error)
    turn_state = _turn(next_state, turn)
    attempts = turn_state["attempts"]
    assert isinstance(attempts, list)
    maximum = next_state["max_attempts"]
    assert isinstance(maximum, int)
    if error_class == "fallback_eligible" and len(attempts) < maximum:
        turn_state["status"] = "retryable"
    elif error_class == "fallback_eligible":
        next_state["status"] = "attempts_exhausted"
        turn_state["status"] = "attempts_exhausted"
        _event(next_state, "attempts_exhausted", turn=turn)
    elif error_class == "item_protocol_incorrect":
        next_state["status"] = "incorrect"
    elif error_class == "global_hard_stop":
        next_state["status"] = "hard_stop"
    return next_state


def recover_unknown_requests(state: Mapping[str, object]) -> dict[str, object]:
    next_state = _copy(state)
    for turn, turn_state in dict(next_state["turns"]).items():
        attempts = turn_state["attempts"]
        assert isinstance(attempts, list)
        for index, attempt in enumerate(attempts):
            if attempt["status"] == "started":
                attempts[index] = {**attempt, "status": "unknown"}
                turn_state["status"] = "unknown"
                _event(next_state, "request_recovered_unknown", turn=int(turn), attempt=attempt["attempt"])
    return next_state


def block_turn(state: Mapping[str, object], turn: int, reason: str) -> dict[str, object]:
    next_state = _copy(state)
    turn_state = _turn(next_state, turn)
    turn_state["status"] = "blocked"
    return _event(next_state, "turn_blocked", turn=turn, reason=reason)


def protocol_incorrect(state: Mapping[str, object], turn: int, detail: str) -> dict[str, object]:
    """Retain the durable raw response while recording its failed protocol parse."""
    next_state = _copy(state)
    next_state["status"] = "incorrect"
    return _event(next_state, "protocol_incorrect", turn=turn, detail=detail)


def item_outcome(state: Mapping[str, object]) -> str:
    return "correct" if state["status"] == "success" else "incorrect"
