"""Auto-vs-forced 的冻结离线协议与严格响应解析。"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from types import MappingProxyType
from typing import Generic, Mapping, Sequence, TypeVar

PROTOCOL_VERSION = "toolchoice-cpdag-v1"
TOOL_NAME = "CausalAnalysis"
ANALYSIS_FIELDS = ("variables", "skeleton", "non_adjacent", "v_structures", "directed", "undirected")
T = TypeVar("T")


@dataclass(frozen=True)
class Result(Generic[T]):
    ok: bool
    code: str
    message: str
    value: T | None = None


@dataclass(frozen=True)
class Turn1Call:
    call_id: str
    analysis: Mapping[str, tuple[str, ...]]
    raw_call: Mapping[str, object]


CAUSAL_ANALYSIS_TOOL = {
    "type": "function", "name": TOOL_NAME,
    "description": "Structured causal analysis following the PC algorithm.\n\n    Determine the causal skeleton, identify v-structures, apply Meek's rules,\n    and record the resulting CPDAG.",
    "parameters": {"type": "object", "required": list(ANALYSIS_FIELDS), "properties": {
        "variables": {"type": "array", "items": {"type": "string"}, "description": "All variable names, e.g. ['A', 'B', 'C', 'D']"},
        "skeleton": {"type": "array", "items": {"type": "string"}, "description": "Adjacent pairs in the causal skeleton (edges remaining after removing conditionally independent pairs). Format: ['A-B', 'C-D', 'A-E']"},
        "non_adjacent": {"type": "array", "items": {"type": "string"}, "description": "Non-adjacent pairs with their separating set. Format: ['A-C|B', 'E-F|A,C,D']"},
        "v_structures": {"type": "array", "items": {"type": "string"}, "description": "Identified v-structures (colliders). X->Z<-Y requires: X,Y non-adjacent; both adjacent to Z; Z NOT in sep(X,Y). Format: ['A->E<-C', 'B->F<-D']"},
        "directed": {"type": "array", "items": {"type": "string"}, "description": "All edges with determined direction from v-structures and Meek's rules. Format: ['A->E', 'C->E', 'E->F']"},
        "undirected": {"type": "array", "items": {"type": "string"}, "description": "Skeleton edges whose direction cannot be determined. Format: ['D-E', 'A-F']"},
    }},
}

_ALGORITHM = """You are an expert in causal inference and the PC algorithm for causal discovery from observational data.

Given correlational premises (marginal dependencies and conditional independencies) and a causal hypothesis, analyze the causal structure using the PC algorithm:

## Step 1: Determine the Skeleton
- Start with a complete undirected graph over all variables.
- For each conditional independence X _||_ Y | S, REMOVE edge X-Y. Record S as the separating set sep(X,Y).
- CRITICAL: If two variables are adjacent in a faithful DAG, they CANNOT be conditionally independent given ANY subset. So any stated CI X _||_ Y | S proves there is NO direct edge X-Y.
- Marginal correlation does NOT imply adjacency — variables can correlate through indirect paths.

## Step 2: Identify V-Structures (Colliders)
- For each non-adjacent pair (X, Y) with common neighbor Z in the skeleton:
  - If Z is NOT in sep(X,Y) -> orient as X -> Z <- Y (v-structure)
  - If Z IS in sep(X,Y) -> NOT a v-structure, do not orient

## Step 3: Apply Meek's Rules (iterate until no changes)
- R1: X -> Y — Z, X and Z non-adjacent => orient Y -> Z
- R2: X -> Y -> Z, X — Z => orient X -> Z
- R3: X — Z, Y -> Z, W -> Z, X adj Y, X adj W, Y and W non-adjacent => orient X -> Z

## Step 4: Record your CPDAG using the CausalAnalysis tool

Important principles:
- Closed-world assumption: only the stated independencies hold. Any independence not listed is assumed to NOT hold.
- A hypothesis is deducible iff it holds in ALL DAGs of the Markov equivalence class (all valid completions of the CPDAG).

"""
SYSTEM_TURN1 = _ALGORITHM + "Your output for this turn MUST be a call to the CausalAnalysis tool recording your complete CPDAG. Do not answer the hypothesis (Yes/No) in this turn — even if the answer seems obvious. The hypothesis will be evaluated against your CPDAG in a subsequent turn. Always call the tool, including on trivial cases."
SYSTEM_TURN2 = _ALGORITHM + 'End your final answer with exactly "Answer: Yes" or "Answer: No".'


def _failure(code: str, message: str) -> Result[object]:
    return Result(False, code, message)


def _question(item: Mapping[str, object]) -> str:
    question = item.get("question")
    if isinstance(question, str) and question.strip():
        return question
    identifier = item.get("id")
    if isinstance(identifier, str) and identifier:
        return "Qualification control item " + identifier
    raise ValueError("item.question must be a nonempty string")


def _user_prompt(item: Mapping[str, object]) -> str:
    question = item.get("question")
    if isinstance(question, str) and question.strip():
        marker = "\nHypothesis:"
        if marker not in question:
            raise ValueError("item.question 缺少 Hypothesis marker")
        premise, hypothesis = question.split(marker, 1)
        if not premise or not hypothesis.strip():
            raise ValueError("item.question 的 premise 或 hypothesis 为空")
        return f'Question: {premise}\nCan we deduce the following: {hypothesis.strip()}? Answer "Yes" or "No".\n'
    return f'Question: {_question(item)}\nCan we deduce the following: Qualification control hypothesis? Answer "Yes" or "No".\n'


def _arm_choice(arm: str) -> object:
    if arm in {"auto", "Auto"}:
        return "auto"
    if arm in {"forced", "Forced"}:
        return {"type": "function", "name": TOOL_NAME}
    raise ValueError("arm must be auto or forced")


def build_turn1_request(item: Mapping[str, object], arm: str, model: str) -> dict[str, object]:
    if not isinstance(model, str) or not model:
        raise ValueError("model must be a nonempty string")
    return {"model": model, "input": [{"role": "system", "content": SYSTEM_TURN1},
            {"role": "user", "content": _user_prompt(item)}], "reasoning": {"effort": "high"},
            "tools": [CAUSAL_ANALYSIS_TOOL], "tool_choice": _arm_choice(arm), "max_output_tokens": 32768,
            "store": False}


def turn1_request(question: str, model: str, arm: str) -> dict[str, object]:
    return build_turn1_request({"question": question}, arm, model)


def build_turn2_request(item: Mapping[str, object], arm: str, model: str,
                        function_call: Mapping[str, object], function_output: str) -> dict[str, object]:
    _arm_choice(arm)
    if not isinstance(model, str) or not model or not isinstance(function_output, str):
        raise ValueError("model 与 function_output 必须是非空字符串")
    call_id = function_call.get("call_id")
    if not isinstance(call_id, str) or not call_id:
        raise ValueError("function_call.call_id must be a nonempty string")
    return {"model": model, "input": [{"role": "system", "content": SYSTEM_TURN2},
            {"role": "user", "content": _user_prompt(item)}, dict(function_call),
            {"type": "function_call_output", "call_id": call_id, "output": function_output}],
            "reasoning": {"effort": "high"}, "max_output_tokens": 16384, "store": False}


def canonical_analysis(value: object) -> Result[Mapping[str, tuple[str, ...]]]:
    if not isinstance(value, Mapping) or set(value) != set(ANALYSIS_FIELDS):
        return Result(False, "turn1.schema", "CausalAnalysis 必须恰有六个冻结字段")
    normalized: dict[str, tuple[str, ...]] = {}
    for field in ANALYSIS_FIELDS:
        entries = value[field]
        if not isinstance(entries, list) or any(not isinstance(entry, str) or not entry.strip() for entry in entries):
            return Result(False, "turn1.schema." + field, field + " 必须是非空字符串组成的列表")
        normalized[field] = tuple(entry.strip() for entry in entries)
    if not normalized["variables"]:
        return Result(False, "turn1.schema.variables", "variables 不得为空")
    return Result(True, "ok", "", MappingProxyType(normalized))


def parse_turn1_response(response: object, expected_model: str | None = None) -> Result[Turn1Call]:
    if not isinstance(response, Mapping):
        return Result(False, "turn1.response", "response 必须是对象")
    if response.get("status") != "completed":
        return Result(False, "turn1.status", "Turn1 status 必须为 completed")
    model = response.get("model")
    if not isinstance(model, str) or not model or (expected_model is not None and model != expected_model):
        return Result(False, "turn1.model", "Turn1 model 与期望值不一致")
    output = response.get("output")
    if not isinstance(output, Sequence) or isinstance(output, (str, bytes)):
        return Result(False, "turn1.output", "Turn1 output 必须是列表")
    if any(
        not isinstance(entry, Mapping)
        or entry.get("type") not in {"reasoning", "function_call"}
        for entry in output
    ):
        return Result(False, "turn1.output", "Turn1 只允许 reasoning 与 function_call output item")
    calls = [entry for entry in output if isinstance(entry, Mapping) and entry.get("type") == "function_call"]
    if (
        len(calls) != 1
        or calls[0].get("name") != TOOL_NAME
        or calls[0].get("status") != "completed"
    ):
        return Result(False, "turn1.call", "Turn1 必须恰有一个 completed CausalAnalysis function_call")
    arguments = calls[0].get("arguments")
    call_id = calls[0].get("call_id")
    if not isinstance(arguments, str) or not isinstance(call_id, str) or not call_id:
        return Result(False, "turn1.call", "function_call 缺少 arguments 或 call_id")
    try:
        parsed = json.loads(arguments)
    except json.JSONDecodeError:
        return Result(False, "turn1.arguments", "arguments 不是有效 JSON")
    analysis = canonical_analysis(parsed)
    if not analysis.ok:
        return Result(False, analysis.code, analysis.message)
    return Result(True, "ok", "", Turn1Call(call_id, analysis.value, MappingProxyType(dict(calls[0]))))


def validate_turn1_call(response: object, expected_model: str | None = None) -> Mapping[str, object]:
    """Runner 窄接口：返回原始 call；所有不合规输入均抛出 ValueError。"""
    parsed = parse_turn1_response(response, expected_model)
    if not parsed.ok:
        raise ValueError(parsed.code + ": " + parsed.message)
    return dict(parsed.value.raw_call)


_ANSWER = re.compile(r"(?:^|\s)(?:(?P<open>\*\*)answer: (?P<wrapped>yes|no)\*\*|answer: (?P<plain>yes|no))", re.IGNORECASE)


def final_answer(text: object) -> Result[bool]:
    if not isinstance(text, str):
        return Result(False, "turn2.type", "Turn2 输出必须是文本")
    stripped = text.rstrip()
    markers = tuple(_ANSWER.finditer(stripped))
    if len(markers) != 1 or markers[0].end() != len(stripped):
        return Result(False, "turn2.marker", "Turn2 必须以完整 Answer: Yes|No 终止")
    match = markers[0]
    answer = match.group("wrapped") or match.group("plain")
    return Result(True, "ok", "", answer.lower() == "yes")


def parse_turn2(response: object, expected_model: str | None = None) -> bool:
    if not isinstance(response, Mapping) or response.get("status") != "completed":
        raise ValueError("turn2.status: Turn2 status 必须为 completed")
    model = response.get("model")
    if not isinstance(model, str) or not model or (expected_model is not None and model != expected_model):
        raise ValueError("turn2.model: Turn2 model 与期望值不一致")
    parsed = final_answer(response.get("output_text"))
    if not parsed.ok:
        raise ValueError(parsed.code + ": " + parsed.message)
    return parsed.value


def _analysis_dot(analysis: Mapping[str, tuple[str, ...]]) -> str:
    lines = ["digraph CPDAG {"]
    lines.extend(f'  "{variable}";' for variable in analysis["variables"])
    for edge in analysis["directed"]:
        pieces = edge.split("->")
        if len(pieces) == 2:
            lines.append(f'  "{pieces[0].strip()}" -> "{pieces[1].strip()}";')
    for edge in analysis["undirected"]:
        pieces = edge.split("-")
        if "->" not in edge and len(pieces) == 2:
            lines.append(f'  "{pieces[0].strip()}" -> "{pieces[1].strip()}" [dir=none];')
    return "\n".join((*lines, "}"))


def tool_result_v2(call_or_analysis: Mapping[str, object]) -> str:
    """把已接受的 call/analysis 按历史 matched 协议物化为 Turn2 output。"""
    source = call_or_analysis.get("arguments", call_or_analysis)
    try:
        analysis_value = json.loads(source) if isinstance(source, str) else source
    except json.JSONDecodeError as error:
        raise ValueError("tool_result.arguments: arguments 不是有效 JSON") from error
    analysis = canonical_analysis(analysis_value)
    if not analysis.ok:
        raise ValueError(analysis.code + ": " + analysis.message)
    value = analysis.value
    lines = ["Causal analysis recorded. Your CPDAG summary:\n"]
    for label, field in (("Variables", "variables"), ("Skeleton", "skeleton"), ("Non-adjacent", "non_adjacent"), ("V-structures", "v_structures"), ("Directed", "directed"), ("Undirected", "undirected")):
        lines.append("  " + label + ": " + (", ".join(value[field]) or "(none)"))
    lines.extend((
        f"\n{_analysis_dot(value)}",
        "\nNow evaluate the hypothesis against this CPDAG:",
        "1. Check if the relevant edge exists in the skeleton.",
        "2. Check if its direction is determined in the directed edges.",
        "3. For undetermined edges: enumerate ALL valid DAG completions and verify the hypothesis holds in EVERY one.",
        "4. For indirect causation claims: check if a directed path exists in ALL valid completions.",
        "5. Use systematic case analysis — do NOT simply conclude 'direction is unknown, therefore No'.",
        "6. DO NOT re-run the PC algorithm or call the CausalAnalysis tool again — the CPDAG above is final. Verify the hypothesis against it and respond in plain prose, ending with exactly 'Answer: Yes' or 'Answer: No'.",
    ))
    return "\n".join(lines)
