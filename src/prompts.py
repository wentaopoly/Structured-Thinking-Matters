"""Prompt templates for structured causal reasoning.

Single conversation flow:
  User asks → model generates KG via tool call (constrained) → tool returns result → model answers.
"""

import json


# ─────────── Shared enhanced reasoning instructions ───────────

ENHANCED_REASONING = (
    "You are an expert in causal inference, graphical causal models, and "
    "causal discovery from observational data.\n\n"
    "When given correlational premises (marginal and conditional "
    "independencies) and a causal hypothesis, apply the following "
    "reasoning framework:\n\n"
    "1. IDENTIFY the skeleton: which pairs of variables are adjacent "
    "(connected) based on marginal and conditional dependencies.\n"
    "2. ORIENT v-structures (colliders): if X and Y are both adjacent "
    "to Z but not to each other, orient as X -> Z <- Y.\n"
    "3. APPLY orientation rules (Meek's rules) to propagate edge "
    "directions where forced by acyclicity and existing orientations.\n"
    "4. DETERMINE the Markov equivalence class: identify which edges "
    "have determined directions and which remain ambiguous.\n"
    "5. EVALUATE the hypothesis: a causal claim can be DEDUCED if and "
    "only if it holds in ALL DAGs within the Markov equivalence class "
    "consistent with the observed independencies.\n\n"
    "Important principles:\n"
    "- Assume the stated statistical relations are exhaustive (the "
    "closed-world assumption): any independence not listed is a dependence.\n"
    "- Conditional independence X _||_ Y | Z constrains the graph structure.\n"
    "- Some causal directions CAN be determined from observational data "
    "(especially via v-structures and orientation propagation).\n"
    "- A hypothesis is deducible if every faithful DAG consistent with "
    "the stated independencies entails that hypothesis.\n"
    "- A hypothesis is NOT deducible if there exists at least one "
    "faithful DAG consistent with the premises where it does not hold.\n\n"
)


# ─────────── Structured (with tool calling) ───────────

# Legacy prompt (kept for reproducibility of old experiments)
SYSTEM = (
    "You are an expert in causal inference and graphical models. "
    "When given correlational premises and a causal hypothesis, "
    "first construct a knowledge graph capturing all stated statistical "
    "relationships using the provided tool, then use the graph to "
    "determine whether the hypothesis can be deduced.\n\n"
    "Rules for KG construction:\n"
    '- One node per variable\n'
    '- Edge labels: "correlates with", "independent", '
    'or "independent given [variables]"\n'
    "- Only encode relationships explicitly stated in the premises\n"
    "- Do not infer causal directions\n\n"
    'End your final answer with exactly "Answer: Yes" or "Answer: No".'
)

SYSTEM_STRUCTURED_ENHANCED = (
    ENHANCED_REASONING
    + "When analyzing the problem, first construct a knowledge graph "
    "capturing all stated statistical relationships using the provided "
    "tool, then use the graph together with the reasoning framework "
    "above to determine whether the hypothesis can be deduced.\n\n"
    "Rules for KG construction:\n"
    "- One node per variable\n"
    '- Edge labels: "correlates with", "independent", '
    'or "independent given [variables]"\n'
    "- Only encode relationships explicitly stated in the premises\n\n"
    'End your final answer with exactly "Answer: Yes" or "Answer: No".'
)


def make_user_prompt(premise: str, hypothesis: str) -> str:
    """User prompt for structured methods (mentions tool call)."""
    return (
        f"Question: {premise}\n"
        f"Can we deduce the following: {hypothesis}? "
        'Answer "Yes" or "No".\n'
    )


def make_tool_result(kg: dict, kg_dot: str, enhanced: bool = False) -> str:
    """Content returned by the KG 'tool' — fed back into the conversation."""
    if enhanced:
        instruction = (
            "Now apply the causal discovery reasoning framework: "
            "identify the skeleton, orient v-structures, apply Meek's rules, "
            "and determine whether the hypothesis can be deduced."
        )
    else:
        instruction = (
            "Now analyze the graph and determine whether the hypothesis "
            "can be deduced from the premises."
        )
    return (
        "Knowledge graph constructed successfully.\n\n"
        f"Structured representation:\n{json.dumps(kg, indent=2)}\n\n"
        f"Graph visualization (DOT):\n{kg_dot}\n\n"
        + instruction
    )


# ─────────── Baseline (direct, no KG) ─────────────────

# Legacy prompt (kept for reproducibility of old experiments)
SYSTEM_BASELINE = (
    "You are an expert in causal inference. Given correlational premises "
    "and a causal hypothesis, determine whether the hypothesis can be "
    "deduced from the premises.\n\n"
    'End your response with exactly "Answer: Yes" or "Answer: No".'
)

SYSTEM_BASELINE_ENHANCED = (
    ENHANCED_REASONING
    + 'End your response with exactly "Answer: Yes" or "Answer: No".'
)


def make_baseline_prompt(premise: str, hypothesis: str) -> str:
    return (
        f"Question: {premise}\n"
        f"Can we deduce the following: {hypothesis}? "
        'Answer "Yes" or "No".\n'
    )


# ─────────── Structured V2 (CausalAnalysis tool) ───────────

_STRUCTURED_V2_ALGORITHM = (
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
)

# Shared between Turn 1 and Turn 2 historically; kept for backward
# compatibility with the vllm pipeline (Qwen/Gemma) which regex-forces the
# tool call so the "End your final answer..." line is inert on Turn 1.
SYSTEM_STRUCTURED_V2 = (
    _STRUCTURED_V2_ALGORITHM
    + 'End your final answer with exactly "Answer: Yes" or "Answer: No".'
)

# Turn-1 specific variant for the API pipeline.  On API backends the
# Turn-1 call has tool_choice="auto" (to avoid server-side reasoning
# suppression, see R3 in /Users/wentao/Structured-Thinking-Matters/REVIEWER_REPORT.md),
# so the "End with Answer: Yes/No" line would otherwise tempt the model
# to skip the tool call on easy samples.  Replace it with an explicit
# instruction to emit only the CausalAnalysis tool call in this turn.
SYSTEM_STRUCTURED_V2_TURN1 = (
    _STRUCTURED_V2_ALGORITHM
    + "Your output for this turn MUST be a call to the CausalAnalysis tool "
      "recording your complete CPDAG. Do not answer the hypothesis "
      "(Yes/No) in this turn — even if the answer seems obvious. The "
      "hypothesis will be evaluated against your CPDAG in a subsequent "
      "turn. Always call the tool, including on trivial cases."
)


def make_tool_result_v2(analysis: dict, dot: str) -> str:
    """Tool result for CausalAnalysis — guides systematic hypothesis evaluation."""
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
