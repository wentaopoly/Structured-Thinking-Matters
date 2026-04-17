"""KnowledgeGraph schema, parsing, validation, DOT conversion, and regex building."""

from __future__ import annotations

import json
import re
from typing import Optional

from pydantic import BaseModel, Field

# langchain_core is optional. When present (vllm/prod env) we use its
# convert_to_openai_tool so that emitted tool-schemas stay bit-identical
# with historical experiments. When absent (lightweight API-only envs), we
# fall back to a pure-Pydantic equivalent that produces the same structural
# contract ({type:function, function:{name,description,parameters}}).
try:
    from langchain_core.utils.function_calling import (  # type: ignore
        convert_to_openai_tool as _lc_convert_to_openai_tool,
    )
    _HAS_LANGCHAIN = True
except ImportError:
    _lc_convert_to_openai_tool = None  # type: ignore
    _HAS_LANGCHAIN = False


def _pydantic_to_openai_tool(model_cls) -> dict:
    """Pure-Pydantic fallback: convert a BaseModel to an OpenAI tool spec.

    Inlines $defs/$refs so downstream consumers don't need a resolver.
    Produces the structure expected by the OpenAI chat.completions 'tools' arg.
    """
    schema = model_cls.model_json_schema()
    defs = schema.pop("$defs", {})

    def inline(obj):
        if isinstance(obj, dict):
            if "$ref" in obj and obj["$ref"].startswith("#/$defs/"):
                return inline(defs[obj["$ref"].split("/")[-1]])
            return {k: inline(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [inline(x) for x in obj]
        return obj

    return {
        "type": "function",
        "function": {
            "name": model_cls.__name__,
            "description": (model_cls.__doc__ or "").strip() or model_cls.__name__,
            "parameters": inline(schema),
        },
    }


def _to_openai_tool(model_cls) -> dict:
    if _HAS_LANGCHAIN:
        return _lc_convert_to_openai_tool(model_cls)
    return _pydantic_to_openai_tool(model_cls)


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
TOOLS = [_to_openai_tool(KnowledgeGraph)]


# ────────── Constrained decoding regex ──────────

def build_kg_regex(enable_thinking: bool = True) -> str:
    """Build regex that constrains model output to <think>...</think><tool_call>valid_KG_JSON</tool_call>.

    Uses outlines to derive a JSON-schema regex for the KG arguments,
    then wraps it in the expected tool-call envelope.
    """
    from outlines_core.json_schema import build_regex_from_schema

    schema_str = json.dumps(KnowledgeGraph.model_json_schema())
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
    # Strategy 1: <tool_call> JSON tags  {"name": "KnowledgeGraph", "arguments": ...}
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

    # Strategy 2: Qwen-style <tool_call><function=KnowledgeGraph><parameter=...> format
    param_nodes = re.search(r"<parameter=nodes>\s*(.*?)\s*</parameter>", text, re.DOTALL)
    param_edges = re.search(r"<parameter=edges>\s*(.*?)\s*</parameter>", text, re.DOTALL)
    if param_nodes and param_edges:
        try:
            nodes = json.loads(param_nodes.group(1))
            edges = json.loads(param_edges.group(1))
            return {"nodes": nodes, "edges": edges}
        except (json.JSONDecodeError, TypeError):
            pass

    # Strategy 3: any JSON block with "nodes" key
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
    lines = ["graph G {"]
    for label in nodes.values():
        lines.append(f'  "{label}";')
    for edge in kg.get("edges", []):
        src = nodes.get(edge["source"], str(edge["source"]))
        tgt = nodes.get(edge["target"], str(edge["target"]))
        lbl = edge.get("label", "")
        lines.append(f'  "{src}" -- "{tgt}" [label="{lbl}"];')
    lines.append("}")
    return "\n".join(lines)


# ────────── CausalAnalysis schema (v2: CPDAG-oriented) ──────────

class CausalAnalysis(BaseModel):
    """Structured causal analysis following the PC algorithm.

    Determine the causal skeleton, identify v-structures, apply Meek's rules,
    and record the resulting CPDAG.
    """

    variables: list[str] = Field(
        ..., description="All variable names, e.g. ['A', 'B', 'C', 'D']"
    )
    skeleton: list[str] = Field(
        ...,
        description=(
            "Adjacent pairs in the causal skeleton (edges remaining after "
            "removing conditionally independent pairs). "
            "Format: ['A-B', 'C-D', 'A-E']"
        ),
    )
    non_adjacent: list[str] = Field(
        ...,
        description=(
            "Non-adjacent pairs with their separating set. "
            "Format: ['A-C|B', 'E-F|A,C,D']"
        ),
    )
    v_structures: list[str] = Field(
        ...,
        description=(
            "Identified v-structures (colliders). "
            "X->Z<-Y requires: X,Y non-adjacent; both adjacent to Z; "
            "Z NOT in sep(X,Y). Format: ['A->E<-C', 'B->F<-D']"
        ),
    )
    directed: list[str] = Field(
        ...,
        description=(
            "All edges with determined direction from v-structures "
            "and Meek's rules. Format: ['A->E', 'C->E', 'E->F']"
        ),
    )
    undirected: list[str] = Field(
        ...,
        description=(
            "Skeleton edges whose direction cannot be determined. "
            "Format: ['D-E', 'A-F']"
        ),
    )


TOOLS_ANALYSIS = [_to_openai_tool(CausalAnalysis)]


# ────────── Constrained decoding regex (v2) ──────────

def build_analysis_regex(enable_thinking: bool = True) -> str:
    """Build regex that constrains model output to valid CausalAnalysis JSON."""
    from outlines_core.json_schema import build_regex_from_schema

    schema_str = json.dumps(CausalAnalysis.model_json_schema())
    args_regex = build_regex_from_schema(schema_str)

    tool_call_body = (
        r'\{"name":\s*"CausalAnalysis",\s*"arguments":\s*'
        + args_regex
        + r"\}"
    )
    tool_call = r"<tool_call>\s*" + tool_call_body + r"\s*</tool_call>"

    if enable_thinking:
        return r"<think>\s*[\s\S]+?</think>\s*" + tool_call
    return tool_call


def build_analysis_regex_mistral(enable_thinking: bool = True) -> str:
    """Build regex for Magistral / Mistral-family models.

    Unlike Qwen's <think>+<tool_call> envelope, Magistral uses [THINK]...[/THINK]
    special tokens for reasoning and has no JSON tool-call envelope in free
    generation mode. We therefore constrain to a required thinking block
    followed by a raw CausalAnalysis JSON object. Parser strategy 3 (JSON block
    search) extracts the CausalAnalysis dict from the full output.

    Thinking is left unbounded to match the Qwen recipe (build_analysis_regex
    uses `[\\s\\S]+?` without a length cap).
    """
    from outlines_core.json_schema import build_regex_from_schema

    schema_str = json.dumps(CausalAnalysis.model_json_schema())
    args_regex = build_regex_from_schema(schema_str)

    if enable_thinking:
        return r"\[THINK\][\s\S]+?\[/THINK\]\s*" + args_regex
    return args_regex


# ────────── Parsing (v2) ──────────

_ANALYSIS_FIELDS = ("variables", "skeleton", "non_adjacent", "v_structures", "directed", "undirected")


def parse_analysis_from_output(text: str) -> Optional[dict]:
    """Extract CausalAnalysis dict from model output."""
    # Strategy 1: <tool_call> JSON tags  {"name": "CausalAnalysis", "arguments": ...}
    match = re.search(r"<tool_call>\s*(.*?)\s*</tool_call>", text, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group(1))
            args = data.get("arguments", data)
            if isinstance(args, str):
                args = json.loads(args)
            if "variables" in args and "skeleton" in args:
                return args
        except (json.JSONDecodeError, KeyError, TypeError):
            pass

    # Strategy 2: Qwen-style <function=CausalAnalysis><parameter=field_name>...</parameter>
    fields: dict = {}
    for fname in _ANALYSIS_FIELDS:
        param = re.search(rf"<parameter={fname}>\s*(.*?)\s*</parameter>", text, re.DOTALL)
        if param:
            try:
                fields[fname] = json.loads(param.group(1))
            except (json.JSONDecodeError, TypeError):
                pass
    if "variables" in fields and "skeleton" in fields:
        return fields

    # Strategy 3: Gemma 4 non-standard call:CausalAnalysis{key:[val,...]} format
    # Gemma 4 emits tool calls without JSON quoting: call:CausalAnalysis{directed:[A->C],skeleton:[A-C,B-C],...}
    gemma_match = re.search(r"call:CausalAnalysis\{(.*?)\}\s*$", text, re.DOTALL)
    if gemma_match:
        body = gemma_match.group(1)
        fields = {}
        for fname in _ANALYSIS_FIELDS:
            m = re.search(rf"{fname}:\[(.*?)\]", body)
            if m:
                content = m.group(1).strip()
                fields[fname] = [item.strip() for item in content.split(",")] if content else []
        if "variables" in fields and "skeleton" in fields:
            return fields

    # Strategy 4: any JSON block with "variables" and "skeleton"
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
                        if "variables" in data and "skeleton" in data:
                            return data
                    except json.JSONDecodeError:
                        pass
                    break
    return None


# ────────── Validation (v2) ──────────

def validate_analysis(analysis: dict) -> bool:
    """Validate CausalAnalysis output has all required fields."""
    variables = analysis.get("variables", [])
    if not variables:
        return False
    required = ["skeleton", "non_adjacent", "v_structures", "directed", "undirected"]
    return all(isinstance(analysis.get(f), list) for f in required)


# ────────── DOT conversion (v2: CPDAG) ──────────

def analysis_to_dot(analysis: dict) -> str:
    """Convert CausalAnalysis to CPDAG DOT format."""
    lines = ["digraph CPDAG {"]
    for var in analysis.get("variables", []):
        lines.append(f'  "{var}";')
    for edge_str in analysis.get("directed", []):
        parts = edge_str.split("->")
        if len(parts) == 2:
            lines.append(f'  "{parts[0].strip()}" -> "{parts[1].strip()}";')
    for edge_str in analysis.get("undirected", []):
        if "->" not in edge_str:
            parts = edge_str.split("-")
            if len(parts) == 2:
                lines.append(
                    f'  "{parts[0].strip()}" -> "{parts[1].strip()}" [dir=none];'
                )
    lines.append("}")
    return "\n".join(lines)
