"""Package-local frozen CLADDER prompts, tool schema, and answer parser."""
from __future__ import annotations

import json
import re
from typing import Any

CAUSAL_SCENARIO_TOOL = {
    "type": "function",
    "name": "CausalScenario",
    "description": "Record the causal scenario without answering it.",
    "parameters": {"type": "object", "additionalProperties": False, "required": [
        "variables", "variable_meanings", "directed_edges", "query_type", "probability_facts", "target_quantity"
    ], "properties": {
        "variables": {"type": "array", "items": {"type": "string"}},
        "variable_meanings": {"type": "array", "items": {"type": "string"}},
        "directed_edges": {"type": "array", "items": {"type": "string"}},
        "query_type": {"type": "string"},
        "probability_facts": {"type": "array", "items": {"type": "string"}},
        "target_quantity": {"type": "string"},
    }},
}
SYSTEM_BASELINE_TURN1 = """You are an expert in causal inference and probabilistic reasoning. Analyze the CLADDER scenario carefully. Identify the causal graph, the numerical facts, and the requested yes/no proposition. Do not give a final answer in this turn; provide concise working for a second-turn answerer."""
SYSTEM_BASELINE_TURN2 = """You are an expert in causal inference and probabilistic reasoning. Using the original CLADDER scenario and the recorded first-turn working below, answer the question. End with exactly `Answer: Yes` or `Answer: No`."""
SYSTEM_STRUCTURED_TURN1 = """You are an expert in causal inference and probabilistic reasoning on Bayesian networks. Read the CLADDER scenario. Extract every variable and meaning, every explicitly stated directed edge, the query type, every numeric probability fact, and the formal target quantity. Your output for this turn MUST be one call to CausalScenario. Do not answer the yes/no question in this turn."""
SYSTEM_STRUCTURED_TURN2 = """You are an expert in causal inference and probabilistic reasoning. Use the original CLADDER scenario plus the CausalScenario tool record. Work from the supplied graph and facts only. Answer the question and end with exactly `Answer: Yes` or `Answer: No`."""

def final_answer(text: str) -> int:
    stripped = text.rstrip()
    for suffix, prediction in (("**answer: yes**", 1), ("**answer: no**", 0), ("answer: yes", 1), ("answer: no", 0)):
        if stripped.lower().endswith(suffix):
            start = len(stripped) - len(suffix)
            if start == 0 or stripped[start - 1].isspace():
                return prediction
    lines = [line.strip().lower().rstrip(".!") for line in text.splitlines() if line.strip()]
    if lines and lines[-1] in {"yes", "no"}:
        return int(lines[-1] == "yes")
    raise ValueError("unresolved final answer: missing or ambiguous terminal Yes/No")

def exact_scenario(arguments: str) -> dict[str, Any]:
    value = json.loads(arguments)
    fields = tuple(CAUSAL_SCENARIO_TOOL["parameters"]["required"])
    if not isinstance(value, dict) or set(value) != set(fields):
        raise ValueError("CausalScenario must have exactly the frozen six fields")
    for field in ("variables", "variable_meanings", "directed_edges", "probability_facts"):
        if not isinstance(value[field], list) or not all(isinstance(item, str) for item in value[field]):
            raise ValueError("invalid CausalScenario list field")
    if not all(isinstance(value[field], str) for field in ("query_type", "target_quantity")):
        raise ValueError("invalid CausalScenario string field")
    return value

def tool_result(scenario: dict[str, Any]) -> str:
    return "Causal scenario recorded as JSON. Use this exact record with the original scenario; do not invent omitted facts.\n" + json.dumps(scenario, ensure_ascii=False, sort_keys=True)

def prompt_from_parts(background: str, given_info: str, question: str) -> str:
    return f"{background.strip()}\n\n{given_info.strip()}\n\nQuestion: {question.strip()}\nAnswer \"Yes\" or \"No\"."
