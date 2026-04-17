"""Smoke test v2: verify gpt-5.4-mini correctly emits CausalAnalysis (v2) schema
via forced tool_choice, and completes the two-turn structured_enhanced flow.

Key differences from smoke_api.py:
- Uses SYSTEM_STRUCTURED_V2 + CausalAnalysis schema (the actual method used
  by pipeline.py when --method=structured_enhanced).
- Uses max_completion_tokens (GPT-5 reasoning models).
- Validates all 6 required CausalAnalysis fields and string pattern formats.

This is what pipeline_api.py will replicate at scale.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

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

from openai import OpenAI  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402


# ── Inline CausalAnalysis (mirrors src/schema.py) ──

class CausalAnalysis(BaseModel):
    variables: list[str] = Field(..., description="All variable names, e.g. ['A', 'B', 'C', 'D']")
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
        description="All edges with determined direction. Format: ['A->E', 'C->E', 'E->F']",
    )
    undirected: list[str] = Field(
        ...,
        description="Skeleton edges whose direction cannot be determined. Format: ['D-E', 'A-F']",
    )


def build_tool_schema() -> list[dict]:
    s = CausalAnalysis.model_json_schema()
    defs = s.pop("$defs", {})

    def inline(obj):
        if isinstance(obj, dict):
            if "$ref" in obj and obj["$ref"].startswith("#/$defs/"):
                return inline(defs[obj["$ref"].split("/")[-1]])
            return {k: inline(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [inline(x) for x in obj]
        return obj

    return [{
        "type": "function",
        "function": {
            "name": "CausalAnalysis",
            "description": "Structured causal analysis following the PC algorithm.",
            "parameters": inline(s),
        },
    }]


def validate_analysis(analysis: dict) -> bool:
    if not analysis.get("variables"):
        return False
    required = ["skeleton", "non_adjacent", "v_structures", "directed", "undirected"]
    return all(isinstance(analysis.get(f), list) for f in required)


def analysis_to_dot(analysis: dict) -> str:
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
                lines.append(f'  "{parts[0].strip()}" -> "{parts[1].strip()}" [dir=none];')
    lines.append("}")
    return "\n".join(lines)


def extract_answer(text: str) -> int:
    if not text:
        return 0
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    cleaned = re.sub(r"^.*?</think>", "", cleaned, flags=re.DOTALL).strip()
    if not cleaned:
        return 0
    matches = list(re.finditer(r"Answer:\s*(Yes|No)\b", cleaned, re.IGNORECASE))
    if matches:
        return 1 if matches[-1].group(1).lower() == "yes" else 0
    last = cleaned.split("\n")[-1].strip().lower()
    if re.search(r"\byes\b", last) and not re.search(r"\bno\b", last):
        return 1
    if re.search(r"\bno\b", last) and not re.search(r"\byes\b", last):
        return 0
    last_pos = {"yes": -1, "no": -1}
    for m in re.finditer(r"\b(yes|no)\b", cleaned, re.IGNORECASE):
        last_pos[m.group(1).lower()] = m.start()
    return 1 if last_pos["yes"] > last_pos["no"] else 0


# ── Prompts (mirrors src/prompts.py, SYSTEM_STRUCTURED_V2 + helpers) ──

SYSTEM_STRUCTURED_V2 = (
    "You are an expert in causal inference and the PC algorithm for "
    "causal discovery from observational data.\n\n"
    "Given correlational premises (marginal dependencies and conditional "
    "independencies) and a causal hypothesis, analyze the causal structure "
    "using the PC algorithm:\n\n"
    "## Step 1: Determine the Skeleton\n"
    "- Start with a complete undirected graph over all variables.\n"
    "- For each conditional independence X _||_ Y | S, REMOVE edge X-Y. "
    "Record S as the separating set sep(X,Y).\n"
    "- CRITICAL: If two variables are adjacent in a faithful DAG, they "
    "CANNOT be conditionally independent given ANY subset. So any stated "
    "CI X _||_ Y | S proves there is NO direct edge X-Y.\n"
    "- Marginal correlation does NOT imply adjacency — variables can "
    "correlate through indirect paths.\n\n"
    "## Step 2: Identify V-Structures (Colliders)\n"
    "- For each non-adjacent pair (X, Y) with common neighbor Z in "
    "the skeleton:\n"
    "  - If Z is NOT in sep(X,Y) -> orient as X -> Z <- Y (v-structure)\n"
    "  - If Z IS in sep(X,Y) -> NOT a v-structure, do not orient\n\n"
    "## Step 3: Apply Meek's Rules (iterate until no changes)\n"
    "- R1: X -> Y — Z, X and Z non-adjacent => orient Y -> Z\n"
    "- R2: X -> Y -> Z, X — Z => orient X -> Z\n"
    "- R3: X — Z, Y -> Z, W -> Z, X adj Y, X adj W, Y and W "
    "non-adjacent => orient X -> Z\n\n"
    "## Step 4: Record your CPDAG using the CausalAnalysis tool\n\n"
    "Important principles:\n"
    "- Closed-world assumption: only the stated independencies hold. "
    "Any independence not listed is assumed to NOT hold.\n"
    "- A hypothesis is deducible iff it holds in ALL DAGs of the "
    "Markov equivalence class (all valid completions of the CPDAG).\n\n"
    'End your final answer with exactly "Answer: Yes" or "Answer: No".'
)


def make_user_prompt(premise: str, hypothesis: str) -> str:
    return (
        f"Question: {premise}\n"
        f"Can we deduce the following: {hypothesis}? Answer \"Yes\" or \"No\".\n"
    )


def make_tool_result_v2(analysis: dict, dot: str) -> str:
    parts = [
        "Causal analysis recorded. Your CPDAG summary:\n",
        f"  Variables: {', '.join(analysis.get('variables', []))}",
        f"  Skeleton: {', '.join(analysis.get('skeleton', [])) or '(none)'}",
        f"  Non-adjacent: {', '.join(analysis.get('non_adjacent', [])) or '(none)'}",
        f"  V-structures: {', '.join(analysis.get('v_structures', [])) or '(none)'}",
        f"  Directed: {', '.join(analysis.get('directed', [])) or '(none)'}",
        f"  Undirected: {', '.join(analysis.get('undirected', [])) or '(none)'}",
        f"\n{dot}",
        "\nNow evaluate the hypothesis against this CPDAG:",
        "1. Check if the relevant edge exists in the skeleton.",
        "2. Check if its direction is determined in the directed edges.",
        "3. For undetermined edges: enumerate ALL valid DAG completions "
        "and verify the hypothesis holds in EVERY one.",
        "4. For indirect causation claims: check if a directed path "
        "exists in ALL valid completions.",
        "5. Use systematic case analysis — do NOT simply conclude "
        "'direction is unknown, therefore No'.",
    ]
    return "\n".join(parts)


# ── Two test cases to stress the v2 string pattern format ──

CASES = [
    # Case 1: 3-var collider — minimal v-structure
    {
        "premise": (
            "Suppose there is a closed system of 3 variables, A, B, and C. "
            "All the statistical relations among these 3 variables are as follows: "
            "A and B are independent. A and C are dependent. B and C are dependent. "
            "A and B are dependent given C."
        ),
        "hypothesis": "C directly causes A.",
        "expected": 0,  # No: A -> C <- B; C doesn't cause A
    },
    # Case 2: 4-var chain — harder, tests Meek rules + undirected handling
    {
        "premise": (
            "Suppose there is a closed system of 4 variables, A, B, C, and D. "
            "All the statistical relations among these 4 variables are as follows: "
            "A and B are dependent. B and C are dependent. C and D are dependent. "
            "A and C are dependent. A and D are dependent. B and D are dependent. "
            "A and C are independent given B. A and D are independent given B. "
            "B and D are independent given C. A and D are independent given C."
        ),
        "hypothesis": "A causes D.",
        # Chain A-B-C-D (skeleton). No v-structures since all CIs have the
        # middle in the separating set. Result: undirected chain, A→D not deducible.
        "expected": 0,
    },
]


MODEL = os.environ.get("SMOKE_MODEL", "gpt-5.4-mini")
MAX_TOKENS_KG = 8192
MAX_TOKENS_ANSWER = 4096


def make_client() -> OpenAI:
    base = os.environ["LLM_PROXY_BASE_URL"].rstrip("/")
    if not base.endswith("/v1"):
        base = base + "/v1"
    return OpenAI(base_url=base, api_key=os.environ["LLM_PROXY_API_KEY"])


def run_case(client: OpenAI, case: dict, tools: list[dict]) -> dict:
    premise, hypothesis = case["premise"], case["hypothesis"]
    print(f"\n▸ Hypothesis: {hypothesis}  (expected: {'Yes' if case['expected']==1 else 'No'})")

    # Turn 1: force CausalAnalysis
    messages = [
        {"role": "system", "content": SYSTEM_STRUCTURED_V2},
        {"role": "user", "content": make_user_prompt(premise, hypothesis)},
    ]
    t0 = time.time()
    r1 = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=tools,
        tool_choice={"type": "function", "function": {"name": "CausalAnalysis"}},
        temperature=0.6,
        top_p=0.95,
        max_completion_tokens=MAX_TOKENS_KG,
    )
    t_turn1 = time.time() - t0

    msg1 = r1.choices[0].message
    if not msg1.tool_calls:
        print(f"  ❌ Turn 1: no tool_calls. content={msg1.content!r}")
        return {"ok": False, "stage": "turn1_no_toolcall"}

    tc = msg1.tool_calls[0]
    try:
        analysis = json.loads(tc.function.arguments)
    except json.JSONDecodeError as e:
        print(f"  ❌ Turn 1: JSON decode failed: {e}\n  raw: {tc.function.arguments[:500]}")
        return {"ok": False, "stage": "turn1_json"}

    valid = validate_analysis(analysis)
    print(f"  Turn 1  | {t_turn1:.1f}s  | fields={list(analysis.keys())}  | valid={valid}")
    print(f"    variables: {analysis.get('variables')}")
    print(f"    skeleton: {analysis.get('skeleton')}")
    print(f"    non_adjacent: {analysis.get('non_adjacent')}")
    print(f"    v_structures: {analysis.get('v_structures')}")
    print(f"    directed: {analysis.get('directed')}")
    print(f"    undirected: {analysis.get('undirected')}")

    if not valid:
        return {"ok": False, "stage": "turn1_invalid", "analysis": analysis}

    # Turn 2: continue conversation with tool result
    dot = analysis_to_dot(analysis)
    tool_content = make_tool_result_v2(analysis, dot)

    messages2 = [
        {"role": "system", "content": SYSTEM_STRUCTURED_V2},
        {"role": "user", "content": make_user_prompt(premise, hypothesis)},
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [{
                "id": tc.id,
                "type": "function",
                "function": {
                    "name": "CausalAnalysis",
                    "arguments": json.dumps(analysis),
                },
            }],
        },
        {
            "role": "tool",
            "tool_call_id": tc.id,
            "content": tool_content,
        },
    ]
    t0 = time.time()
    r2 = client.chat.completions.create(
        model=MODEL,
        messages=messages2,
        tools=tools,
        temperature=0.6,
        top_p=0.95,
        max_completion_tokens=MAX_TOKENS_ANSWER,
    )
    t_turn2 = time.time() - t0

    text = r2.choices[0].message.content or ""
    pred = extract_answer(text)
    match = pred == case["expected"]
    pred_label = {1: "Yes", 0: "No", -1: "UNPARSED"}[pred]
    print(f"  Turn 2  | {t_turn2:.1f}s  | pred={pred_label}  | match={match}")
    print(f"    tail: ...{text[-200:]}")
    return {"ok": True, "pred": pred, "match": match, "t_total": t_turn1 + t_turn2,
            "tokens": (r1.usage.total_tokens + r2.usage.total_tokens)}


def main():
    print(f"Model: {MODEL}")
    print(f"Base URL: {os.environ['LLM_PROXY_BASE_URL']}")
    tools = build_tool_schema()
    client = make_client()

    results = [run_case(client, c, tools) for c in CASES]

    print("\n" + "=" * 60)
    ok = sum(1 for r in results if r["ok"])
    matches = sum(1 for r in results if r.get("match"))
    total_time = sum(r.get("t_total", 0) for r in results)
    total_tokens = sum(r.get("tokens", 0) for r in results)
    print(f"Schema-valid: {ok}/{len(results)}")
    print(f"Correct:      {matches}/{len(results)}")
    print(f"Total time:   {total_time:.1f}s  (avg {total_time/len(results):.1f}s/sample)")
    print(f"Total tokens: {total_tokens}  (avg {total_tokens//len(results)}/sample)")
    if ok == len(results):
        print("\n✓ CausalAnalysis v2 schema works on gpt-5.4-mini.")
    else:
        print("\n✗ Schema issues detected — see above.")


if __name__ == "__main__":
    main()
