"""Prompt templates for structured causal reasoning.

Single conversation flow:
  User asks → model generates KG via tool call (constrained) → tool returns result → model answers.
"""

import json


# ─────────── Structured (with tool calling) ───────────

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


def make_user_prompt(premise: str, hypothesis: str) -> str:
    return (
        f"Question: {premise}\n"
        f"Can we deduce the following: {hypothesis}? "
        "Generate the knowledge graph using the available tool "
        'and then answer "Yes" or "No".\n'
    )


def make_tool_result(kg: dict, kg_dot: str) -> str:
    """Content returned by the KG 'tool' — fed back into the conversation."""
    return (
        "Knowledge graph constructed successfully.\n\n"
        f"Structured representation:\n{json.dumps(kg, indent=2)}\n\n"
        f"Graph visualization (DOT):\n{kg_dot}\n\n"
        "Now analyze the graph and determine whether the hypothesis "
        "can be deduced from the premises."
    )


# ─────────── Baseline (direct, no KG) ─────────────────

SYSTEM_BASELINE = (
    "You are an expert in causal inference. Given correlational premises "
    "and a causal hypothesis, determine whether the hypothesis can be "
    "deduced from the premises.\n\n"
    'End your response with exactly "Answer: Yes" or "Answer: No".'
)


def make_baseline_prompt(premise: str, hypothesis: str) -> str:
    return (
        f"Question: {premise}\n"
        f"Can we deduce the following: {hypothesis}? "
        'Just answer "Yes" or "No".\n'
    )
