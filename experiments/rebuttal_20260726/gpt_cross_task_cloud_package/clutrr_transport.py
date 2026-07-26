"""Narrow synchronous OpenAI Responses boundary with redacted audit records."""
from __future__ import annotations

import os
from dataclasses import dataclass
from time import monotonic_ns
from typing import Callable, Mapping, Protocol


ALLOWED_MODELS = frozenset({"gpt-5.6-terra", "gpt-5.6-luna"})


class ResponsesClient(Protocol):
    responses: object


@dataclass(frozen=True)
class TransportResult:
    response: dict[str, object]
    started_ns: int
    finished_ns: int


def redact(value: object) -> object:
    if isinstance(value, Mapping):
        return {str(key): "[REDACTED]" if "key" in str(key).lower() or "token" in str(key).lower() else redact(item)
                for key, item in value.items()}
    if isinstance(value, list):
        return [redact(item) for item in value]
    return value


def response_dump(response: object) -> dict[str, object]:
    dumped = response.model_dump() if hasattr(response, "model_dump") else response
    if not isinstance(dumped, dict):
        raise ValueError("Responses result must serialize to an object")
    for field in ("id", "model"):
        if not isinstance(dumped.get(field), str) or not dumped[field]:
            raise ValueError(f"Responses result lacks non-empty {field}")
    return redact(dumped)  # type: ignore[return-value]


def openai_client(model: str, timeout_seconds: float = 90.0) -> object:
    if model not in ALLOWED_MODELS:
        raise ValueError("model must be an approved Terra or Luna model")
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("OPENAI_API_KEY is required")
    try:
        from openai import OpenAI
    except ImportError as error:  # pragma: no cover - production-only dependency
        raise RuntimeError("openai package is required for live transport") from error
    return OpenAI(api_key=key, timeout=timeout_seconds, max_retries=0)


def send_responses(client: ResponsesClient, request: Mapping[str, object]) -> TransportResult:
    responses = client.responses
    create = getattr(responses, "create", None)
    if not callable(create):
        raise ValueError("client does not expose responses.create")
    started_ns = monotonic_ns()
    response = create(**dict(request))
    finished_ns = monotonic_ns()
    return TransportResult(response=response_dump(response), started_ns=started_ns, finished_ns=finished_ns)


def base_request(model: str, prompt: str, *, tools: list[dict[str, object]] | None = None,
                 tool_choice: dict[str, str] | None = None) -> dict[str, object]:
    request: dict[str, object] = {
        "model": model, "input": prompt, "reasoning": {"effort": "high"},
        "max_output_tokens": 1200,
    }
    if tools is not None:
        request["tools"] = tools
    if tool_choice is not None:
        request["tool_choice"] = tool_choice
    return request
