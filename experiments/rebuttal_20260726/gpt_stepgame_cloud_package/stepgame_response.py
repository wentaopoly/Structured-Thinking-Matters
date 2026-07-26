"""Strict normalization of raw Responses output envelopes."""
from __future__ import annotations

from typing import Mapping


class ResponseEnvelopeError(ValueError):
    """The response mixed output modes or contained hidden extra content."""


def _raw_output(response: Mapping[str, object]) -> list[dict[str, object]] | None:
    raw = response.get("output")
    if raw is None:
        return None
    if not isinstance(raw, list) or not all(isinstance(item, dict) for item in raw):
        raise ResponseEnvelopeError("raw output must be a list of objects")
    return raw


def response_text(response: Mapping[str, object]) -> str:
    """Return exactly one text output while rejecting mixed output modes."""
    top_present = "output_text" in response
    top = response.get("output_text")
    if top_present and not isinstance(top, str):
        raise ResponseEnvelopeError("top-level output_text must be a string")
    raw = _raw_output(response)
    if raw is None:
        if isinstance(top, str):
            return top
        raise ResponseEnvelopeError("response has no text output")
    unexpected = tuple(item for item in raw if item.get("type") not in {"reasoning", "message"})
    messages = tuple(item for item in raw if item.get("type") == "message")
    if unexpected:
        raise ResponseEnvelopeError("unexpected output item in text response")
    if len(messages) != 1:
        raise ResponseEnvelopeError("expected exactly one message output item")
    content = messages[0].get("content")
    if not isinstance(content, list) or len(content) != 1:
        raise ResponseEnvelopeError("message content must contain exactly one output_text")
    part = content[0]
    if not isinstance(part, dict) or part.get("type") != "output_text" or not isinstance(part.get("text"), str):
        raise ResponseEnvelopeError("message content must contain exactly one output_text")
    raw_text = part["text"]
    if isinstance(top, str) and top != raw_text:
        raise ResponseEnvelopeError("top-level output_text does not match raw output")
    return raw_text


def tool_calls(response: Mapping[str, object]) -> tuple[dict[str, object], ...]:
    """Return tool calls while allowing only non-answer reasoning siblings."""
    if "output_text" in response:
        raise ResponseEnvelopeError("top-level output_text is forbidden for tool output")
    raw = _raw_output(response)
    if raw is None:
        raise ResponseEnvelopeError("response has no output list")
    unexpected = tuple(item for item in raw if item.get("type") not in {"reasoning", "function_call"})
    if unexpected:
        raise ResponseEnvelopeError("unexpected output item in tool response")
    return tuple(
        {"name": item.get("name"), "arguments": item.get("arguments")}
        for item in raw if item.get("type") == "function_call"
    )
