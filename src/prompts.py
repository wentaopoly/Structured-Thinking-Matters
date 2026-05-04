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


# ─────────── Two-turn direct baseline (no tool / no schema) ───────────

_STRUCTURED_V2_NO_TOOL_ALGORITHM = _STRUCTURED_V2_ALGORITHM.replace(
    "## Step 4: Record your CPDAG using the CausalAnalysis tool\n\n",
    "## Step 4: Record the CPDAG in prose\n"
    "- Summarize variables, skeleton edges, non-adjacent pairs and "
    "separating sets, v-structures, directed edges, and undirected edges "
    "in plain text. Do not call a tool or emit JSON/schema output.\n\n",
)

SYSTEM_BASELINE_TWO_TURN_ANALYSIS = (
    _STRUCTURED_V2_NO_TOOL_ALGORITHM
    + "This is the first turn of a two-turn direct baseline. Write a "
      "complete free-form causal analysis only. Do NOT answer the "
      "hypothesis yet, and do NOT include an 'Answer: Yes' or "
      "'Answer: No' line. The final answer will be requested in the "
      "second turn."
)

SYSTEM_BASELINE_TWO_TURN_ANSWER = (
    "You are an expert in causal inference and graphical causal models. "
    "You will receive the original causal problem plus a free-form causal "
    "analysis produced in a previous turn. Use that analysis as working "
    "notes, verify it against the premises where needed, and decide "
    "whether the hypothesis is deducible in all faithful DAGs consistent "
    "with the stated statistical relations.\n\n"
    'End your response with exactly "Answer: Yes" or "Answer: No".'
)


SYSTEM_BASELINE_TWO_TURN_FREE_ANALYSIS = (
    "You are an expert in causal inference. This is the first turn of a "
    "two-turn direct baseline. Explain your reasoning in free text. Do NOT "
    "give the final Yes/No answer yet, and do NOT include an 'Answer: Yes' "
    "or 'Answer: No' line. The final answer will be requested in the "
    "second turn."
)

SYSTEM_BASELINE_TWO_TURN_FREE_ANSWER = (
    "You are an expert in causal inference. You will receive the original "
    "causal problem plus your previous free-text reasoning. Now answer "
    "whether the hypothesis can be deduced from the premises.\n\n"
    'End your response with exactly "Answer: Yes" or "Answer: No".'
)


def make_baseline_two_turn_analysis_prompt(premise: str, hypothesis: str) -> str:
    return (
        f"Question: {premise}\n"
        f"Hypothesis to analyze later: {hypothesis}\n\n"
        "Write the causal analysis for this hypothesis, including the "
        "skeleton, separating sets, v-structures/colliders, forced "
        "directions, remaining undirected edges, and any all-DAG "
        "case analysis that will be needed. Do not give the final "
        "Yes/No answer in this turn.\n"
    )


def make_baseline_two_turn_answer_prompt(
    premise: str,
    hypothesis: str,
    analysis: str,
) -> str:
    return (
        "Original problem:\n"
        f"Question: {premise}\n"
        f"Can we deduce the following: {hypothesis}? "
        'Answer "Yes" or "No".\n\n'
        "Free-form causal analysis from the previous turn:\n"
        f"{analysis.strip()}\n\n"
        "Now use the analysis to answer the hypothesis. Do not call any "
        "tool or emit structured data; respond in plain prose and end "
        'with exactly "Answer: Yes" or "Answer: No".\n'
    )


def make_baseline_two_turn_free_analysis_prompt(
    premise: str,
    hypothesis: str,
) -> str:
    return (
        f"Question: {premise}\n"
        f"Hypothesis to answer later: {hypothesis}\n\n"
        "Please explain your reasoning in free text. Do not give the final "
        "Yes/No answer in this turn.\n"
    )


def make_baseline_two_turn_free_answer_prompt(
    premise: str,
    hypothesis: str,
    reasoning: str,
) -> str:
    return (
        "Original problem:\n"
        f"Question: {premise}\n"
        f"Can we deduce the following: {hypothesis}? "
        'Answer "Yes" or "No".\n\n'
        "Your previous free-text reasoning:\n"
        f"{reasoning.strip()}\n\n"
        "Now, based on your previous reasoning, answer the hypothesis. "
        'End with exactly "Answer: Yes" or "Answer: No".\n'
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
        "6. DO NOT re-run the PC algorithm or call the CausalAnalysis tool "
        "again — the CPDAG above is final. Verify the hypothesis against "
        "it and respond in plain prose, ending with exactly "
        "'Answer: Yes' or 'Answer: No'.",
    ]
    return "\n".join(parts)


# ─────────── Structured V2 — paraphrased (for prompt-sensitivity ablation)
#
# Same operational semantics as SYSTEM_STRUCTURED_V2 (identify skeleton,
# orient colliders, propagate orientations, evaluate hypothesis against the
# equivalence class), reworded to test whether the measured F1 depends on
# the exact phrasing vs the reasoning content it describes. Reviewer W? /
# P1-13. Used with --prompt-variant paraphrase.

SYSTEM_STRUCTURED_V2_PARAPHRASE = (
    "You specialise in causal inference and in recovering causal structure "
    "from observational data using the PC procedure.\n\n"
    "You will see a set of correlational premises — some marginal "
    "dependencies, some conditional independencies — together with a "
    "causal hypothesis. Reason about the underlying causal graph as "
    "follows:\n\n"
    "## Stage 1: Work out which pairs are directly connected\n"
    "- Begin with every variable connected to every other variable.\n"
    "- Whenever the premises state X _||_ Y | S, conclude that X and Y "
    "are NOT directly connected and retain S as the separator set "
    "between them.\n"
    "- Note: if two variables were truly adjacent in the data-generating "
    "DAG, no conditioning set can make them independent. So a single "
    "stated conditional independence X _||_ Y | S rules out the edge "
    "X-Y outright.\n"
    "- A marginal correlation does not, on its own, establish a direct "
    "link — two variables can be correlated via common causes or "
    "mediators.\n\n"
    "## Stage 2: Locate the unshielded colliders\n"
    "- Take each non-adjacent pair (X, Y) that shares a neighbour Z in "
    "the current graph:\n"
    "  - If Z does NOT lie in the separator set sep(X,Y), the three "
    "nodes form a collider and you should orient X → Z ← Y.\n"
    "  - If Z DOES lie in sep(X,Y), the triple is not a collider and "
    "remains unoriented.\n\n"
    "## Stage 3: Propagate orientations using Meek's rules\n"
    "Iterate these until nothing changes:\n"
    "- Rule 1: if X → Y, Y — Z, and X and Z are not adjacent, then "
    "orient Y → Z.\n"
    "- Rule 2: if X → Y → Z and X — Z, orient X → Z.\n"
    "- Rule 3: if X — Z, Y → Z, W → Z, with X adjacent to both Y and W "
    "but Y and W not adjacent, orient X → Z.\n\n"
    "## Stage 4: Emit your CPDAG through the CausalAnalysis tool\n\n"
    "Things to keep in mind:\n"
    "- Closed-world reading: only the independencies you are given "
    "actually hold. Anything not listed is assumed to be a dependence.\n"
    "- A hypothesis is deducible iff it is true under EVERY DAG in the "
    "Markov equivalence class implied by the CPDAG.\n\n"
    'End your final answer with exactly "Answer: Yes" or "Answer: No".'
)


# ─────────── Structured V2 — neutral wording (for clean --PC-prompt ablation)

# Drops PC-algorithm operational steps, sep(X,Y) notation, Meek rules,
# CPDAG/v-structure vocabulary and "CRITICAL" emphases from
# SYSTEM_STRUCTURED_V2, but keeps the surrounding workflow (use the
# CausalAnalysis tool, then evaluate the hypothesis) so the Turn-1/Turn-2
# interface is unchanged. Used by `ablation-simple-prompt-neutral-*`
# experiments to isolate the PC-prompt contribution (REVIEWER_REPORT W2).
SYSTEM_STRUCTURED_V2_NEUTRAL = (
    "You are an expert in causal inference. Given correlational premises "
    "(marginal dependencies and conditional independencies) and a causal "
    "hypothesis, first use the CausalAnalysis tool to record the "
    "structural relationships implied by the premises, then decide "
    "whether the hypothesis can be deduced.\n\n"
    "When recording the analysis:\n"
    "- List all variables.\n"
    "- Record which pairs of variables should be connected and which "
    "should not, based on the stated relationships.\n"
    "- Record any edge directions you can infer.\n\n"
    "Assume the stated statistical relations are exhaustive: any "
    "independence not listed does not hold. A hypothesis is deducible "
    "iff it follows from the premises with certainty.\n\n"
    'End your final answer with exactly "Answer: Yes" or "Answer: No".'
)


def make_tool_result_v2_neutral(analysis: dict, dot: str) -> str:
    """Generic-graph-vocabulary Turn-2 tool result.

    Pairs with SYSTEM_STRUCTURED_V2_NEUTRAL. Uses the same CausalAnalysis
    schema (so the information content is identical to make_tool_result_v2)
    but relabels fields with PC-free wording and drops the CPDAG-specific
    decision guidance. The v_structures field is omitted because its
    edges are already represented in `directed`.
    """
    parts = [
        "Graph analysis recorded. Summary:\n",
        f"  Nodes: {', '.join(analysis.get('variables', []))}",
        f"  Edges present: "
        f"{', '.join(analysis.get('skeleton', [])) or '(none)'}",
        f"  Edges absent: "
        f"{', '.join(analysis.get('non_adjacent', [])) or '(none)'}",
        f"  Edges with determined direction: "
        f"{', '.join(analysis.get('directed', [])) or '(none)'}",
        f"  Edges without determined direction: "
        f"{', '.join(analysis.get('undirected', [])) or '(none)'}",
        f"\n{dot}",
        "\nBased on this graph, decide whether the hypothesis can be "
        "deduced from the premises. Consider all graphs consistent with "
        "the recorded structure before committing to an answer.",
    ]
    return "\n".join(parts)
