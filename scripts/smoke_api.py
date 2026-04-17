"""Smoke test: can gpt-5.4-mini (via llm-proxy.ftai.chat) run the two-turn
structured causal-reasoning flow the vllm pipeline uses?

Tests in order:
1. Basic chat (does the model respond?)
2. Forced tool_choice + JSON schema → does it emit a valid KnowledgeGraph?
3. Two-turn conversation: assistant.tool_calls → role=tool → final "Answer: Yes/No"

Reads credentials from .env (LLM_PROXY_BASE_URL / LLM_PROXY_API_KEY).
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

# Load .env manually (no python-dotenv dependency)
ROOT = Path(__file__).resolve().parents[1]
env_path = ROOT / ".env"
if env_path.exists():
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())

sys.path.insert(0, str(ROOT))

import re
from openai import OpenAI  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402


# Inline minimal KG schema + helpers (avoids importing src.schema which pulls
# in langchain_core / outlines_core — not available in system python).

class _Node(BaseModel):
    id: int
    label: str


class _Edge(BaseModel):
    source: int
    target: int
    label: str


class _KnowledgeGraph(BaseModel):
    nodes: list[_Node] = Field(...)
    edges: list[_Edge] = Field(...)


def _build_tool_schema() -> list[dict]:
    s = _KnowledgeGraph.model_json_schema()
    # Inline $defs (OpenAI tool schema doesn't love $ref/$defs)
    defs = s.pop("$defs", {})

    def inline(obj):
        if isinstance(obj, dict):
            if "$ref" in obj and obj["$ref"].startswith("#/$defs/"):
                name = obj["$ref"].split("/")[-1]
                return inline(defs[name])
            return {k: inline(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [inline(x) for x in obj]
        return obj

    params = inline(s)
    return [{
        "type": "function",
        "function": {
            "name": "KnowledgeGraph",
            "description": "Structured causal knowledge graph.",
            "parameters": params,
        },
    }]


def validate_kg(kg: dict) -> bool:
    try:
        _KnowledgeGraph.model_validate(kg)
        return True
    except Exception:
        return False


def kg_to_dot(kg: dict) -> str:
    lines = ["digraph KG {"]
    for n in kg["nodes"]:
        lines.append(f'  {n["id"]} [label="{n["label"]}"];')
    for e in kg["edges"]:
        lines.append(f'  {e["source"]} -> {e["target"]} [label="{e["label"]}"];')
    lines.append("}")
    return "\n".join(lines)


def extract_answer(text: str) -> int:
    m = re.search(r"Answer:\s*(Yes|No)", text, re.IGNORECASE)
    if not m:
        return -1
    return 1 if m.group(1).lower() == "yes" else 0


TOOLS = _build_tool_schema()


# Prompts — inlined to avoid importing src.prompts (which is fine without langchain,
# but we already inline schema, so keep this self-contained).

SYSTEM_STRUCTURED_ENHANCED = (
    "You are an expert in causal inference, graphical causal models, and "
    "causal discovery from observational data. When given correlational "
    "premises and a causal hypothesis, first construct a knowledge graph of "
    "all stated statistical relationships via the provided tool, then use it "
    "to determine whether the hypothesis can be deduced. Apply the PC/FCI "
    "style reasoning: skeleton, v-structures, Meek propagation, Markov "
    "equivalence class. A hypothesis is deducible iff it holds in every DAG "
    "consistent with the independencies. Assume closed-world (unlisted "
    "relations are dependences). Rules for KG: one node per variable; edge "
    "labels are 'correlates with', 'independent', or 'independent given "
    "[vars]'. End your final answer with exactly 'Answer: Yes' or 'Answer: No'."
)


def make_user_prompt(premise: str, hypothesis: str) -> str:
    return (
        f"Question: {premise}\n"
        f"Can we deduce the following: {hypothesis}? Answer 'Yes' or 'No'.\n"
        "First call KnowledgeGraph to structure the premises, then reason over it."
    )


def make_tool_result(kg: dict, dot: str) -> str:
    return (
        "Knowledge graph (JSON):\n"
        f"{json.dumps(kg, indent=2)}\n\n"
        "DOT representation:\n"
        f"{dot}\n\n"
        "Use this graph to determine whether the hypothesis holds in every "
        "DAG consistent with the stated independencies."
    )


MODEL = os.environ.get("SMOKE_MODEL", "gpt-5.4-mini")

# One small corr2cause-style sample (3 variables, collider structure).
PREMISE = (
    "Suppose there is a closed system of 3 variables, A, B, and C. "
    "All the statistical relations among these 3 variables are as follows: "
    "A and B are independent. A and C are dependent. B and C are dependent. "
    "A and B are dependent given C."
)
HYPOTHESIS = "C directly causes A."
# Ground-truth: the described pattern is an A -> C <- B v-structure (collider at C).
# "C directly causes A" would create a cycle with A -> C, so Answer: No.
EXPECTED_LABEL = "No"


def make_client() -> OpenAI:
    base = os.environ["LLM_PROXY_BASE_URL"].rstrip("/")
    if not base.endswith("/v1"):
        base = base + "/v1"
    return OpenAI(base_url=base, api_key=os.environ["LLM_PROXY_API_KEY"])


def test_1_basic(client: OpenAI) -> None:
    print("── Test 1: basic chat ──")
    t0 = time.time()
    r = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": "Reply with exactly: pong"}],
    )
    dt = time.time() - t0
    print(f"  latency: {dt:.2f}s")
    print(f"  reply: {r.choices[0].message.content!r}")
    print(f"  usage: {r.usage}")


def test_2_tool_call(client: OpenAI) -> dict:
    print("\n── Test 2: forced tool_choice → KnowledgeGraph ──")
    messages = [
        {"role": "system", "content": SYSTEM_STRUCTURED_ENHANCED},
        {"role": "user", "content": make_user_prompt(PREMISE, HYPOTHESIS)},
    ]
    tools = TOOLS  # already OpenAI-compatible
    tool_name = tools[0]["function"]["name"]
    print(f"  tool: {tool_name}")
    t0 = time.time()
    r = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=tools,
        tool_choice={"type": "function", "function": {"name": tool_name}},
    )
    dt = time.time() - t0
    msg = r.choices[0].message
    print(f"  latency: {dt:.2f}s")
    print(f"  finish_reason: {r.choices[0].finish_reason}")
    if not msg.tool_calls:
        print(f"  ERROR: no tool_calls in response. content={msg.content!r}")
        raise SystemExit(2)
    tc = msg.tool_calls[0]
    args_raw = tc.function.arguments
    print(f"  raw args (first 300): {args_raw[:300]}")
    kg = json.loads(args_raw)
    ok = validate_kg(kg)
    print(f"  parsed KG: {len(kg.get('nodes', []))} nodes, "
          f"{len(kg.get('edges', []))} edges, valid={ok}")
    if not ok:
        print("  ERROR: KG failed validation")
        raise SystemExit(3)
    return {"tool_call_id": tc.id, "tool_name": tool_name, "kg": kg,
            "assistant_message": msg}


def test_3_two_turn(client: OpenAI, turn1: dict) -> None:
    print("\n── Test 3: two-turn (tool_result → final answer) ──")
    dot = kg_to_dot(turn1["kg"])
    tool_content = make_tool_result(turn1["kg"], dot)

    messages = [
        {"role": "system", "content": SYSTEM_STRUCTURED_ENHANCED},
        {"role": "user", "content": make_user_prompt(PREMISE, HYPOTHESIS)},
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [{
                "id": turn1["tool_call_id"],
                "type": "function",
                "function": {
                    "name": turn1["tool_name"],
                    "arguments": json.dumps(turn1["kg"]),
                },
            }],
        },
        {
            "role": "tool",
            "tool_call_id": turn1["tool_call_id"],
            "content": tool_content,
        },
    ]
    t0 = time.time()
    r = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=TOOLS,  # keep tools in context (matches pipeline.py behavior)
    )
    dt = time.time() - t0
    text = r.choices[0].message.content or ""
    pred = extract_answer(text)
    pred_label = {1: "Yes", 0: "No", -1: "UNPARSED"}[pred]
    print(f"  latency: {dt:.2f}s")
    print(f"  finish_reason: {r.choices[0].finish_reason}")
    print(f"  answer text (last 400): ...{text[-400:]!r}")
    print(f"  extracted prediction: {pred_label}")
    print(f"  expected (ground truth): {EXPECTED_LABEL}")
    print(f"  {'MATCH' if pred_label == EXPECTED_LABEL else 'MISMATCH (ok for smoke)'}")


def main() -> None:
    print(f"Model: {MODEL}")
    print(f"Base URL: {os.environ['LLM_PROXY_BASE_URL']}")
    client = make_client()
    test_1_basic(client)
    turn1 = test_2_tool_call(client)
    test_3_two_turn(client, turn1)
    print("\n✓ All three tests completed.")


if __name__ == "__main__":
    main()
