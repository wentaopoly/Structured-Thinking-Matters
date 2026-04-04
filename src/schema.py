"""KnowledgeGraph schema, parsing, validation, DOT conversion, and regex building."""

from __future__ import annotations

import json
import re
from typing import Optional

from langchain_core.utils.function_calling import convert_to_openai_tool
from pydantic import BaseModel, Field


# ────────── Pydantic schema ──────────

class Node(BaseModel):
    id: int = Field(..., description="Unique identifier starting at 1")
    label: str = Field(..., description="Variable name (e.g. A, B, X1)")


class Edge(BaseModel):
    source: int = Field(..., description="Source node ID")
    target: int = Field(..., description="Target node ID")
    label: str = Field(
        ...,
        description=(
            "Relationship label: 'correlates with', 'independent', "
            "or 'independent given ...' with conditioning variables "
            "(e.g. 'independent given A', 'independent given A and B')"
        ),
    )


class KnowledgeGraph(BaseModel):
    nodes: list[Node] = Field(..., description="All variables as nodes")
    edges: list[Edge] = Field(..., description="All stated relationships as edges")


# OpenAI-compatible tool definition
TOOLS = [convert_to_openai_tool(KnowledgeGraph)]


# ────────── Constrained decoding regex ──────────

def build_kg_regex(enable_thinking: bool = True) -> str:
    """Build regex that constrains model output to <think>...</think><tool_call>valid_KG_JSON</tool_call>.

    Uses outlines to derive a JSON-schema regex for the KG arguments,
    then wraps it in the expected tool-call envelope.
    """
    from outlines.fsm.json_schema import convert_json_schema_to_str
    from outlines_core.fsm.json_schema import build_regex_from_schema

    schema_str = convert_json_schema_to_str(
        json.dumps(KnowledgeGraph.model_json_schema())
    )
    kg_args_regex = build_regex_from_schema(schema_str)

    # Tool-call envelope: {"name": "KnowledgeGraph", "arguments": <kg_json>}
    tool_call_body = (
        r'\{"name":\s*"KnowledgeGraph",\s*"arguments":\s*'
        + kg_args_regex
        + r"\}"
    )
    # Use \s* instead of strict \n — actual whitespace varies by model
    tool_call = r"<tool_call>\s*" + tool_call_body + r"\s*</tool_call>"

    if enable_thinking:
        return r"<think>\s*[\s\S]+?</think>\s*" + tool_call

    return tool_call


# ────────── Parsing ──────────

def parse_kg_from_output(text: str) -> Optional[dict]:
    """Extract KG dict from model output (tool_call tags or raw JSON)."""
    # Strategy 1: <tool_call> tags
    match = re.search(r"<tool_call>\s*(.*?)\s*</tool_call>", text, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group(1))
            args = data.get("arguments", data)
            if isinstance(args, str):
                args = json.loads(args)
            if "nodes" in args and "edges" in args:
                return args
        except (json.JSONDecodeError, KeyError, TypeError):
            pass

    # Strategy 2: any JSON block with "nodes" key
    for m in re.finditer(r"\{", text):
        start = m.start()
        depth = 0
        for i in range(start, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    try:
                        data = json.loads(text[start : i + 1])
                        if "nodes" in data and "edges" in data:
                            return data
                    except json.JSONDecodeError:
                        pass
                    break
    return None


# ────────── Validation ──────────

def validate_kg(kg: dict) -> bool:
    nodes = kg.get("nodes", [])
    edges = kg.get("edges", [])
    if not nodes:
        return False
    node_ids = {n["id"] for n in nodes}
    return all(e["source"] in node_ids and e["target"] in node_ids for e in edges)


# ────────── DOT conversion (Style 2: bidirectional) ──────────

def kg_to_dot(kg: dict) -> str:
    nodes = {n["id"]: n["label"] for n in kg.get("nodes", [])}
    lines = ["digraph G {"]
    for label in nodes.values():
        lines.append(f'  "{label}";')
    for edge in kg.get("edges", []):
        src = nodes.get(edge["source"], str(edge["source"]))
        tgt = nodes.get(edge["target"], str(edge["target"]))
        lbl = edge.get("label", "")
        lines.append(f'  "{src}" -> "{tgt}" [label="{lbl}"];')
        lines.append(f'  "{tgt}" -> "{src}" [label="{lbl}"];')
    lines.append("}")
    return "\n".join(lines)
