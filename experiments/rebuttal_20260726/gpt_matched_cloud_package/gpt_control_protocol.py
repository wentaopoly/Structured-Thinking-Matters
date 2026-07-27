"""Frozen Corr2Cause control-arm contract.

This module deliberately imports the released CPDAG schema and tool-result
materializer rather than maintaining a second schema copy.
"""
from __future__ import annotations

from gpt_matched_frozen_protocol import (
    CAUSAL_ANALYSIS_TOOL, SYSTEM_STRUCTURED_V2_TURN1, SYSTEM_STRUCTURED_V2_TURN2,
    exact_analysis, split_question, tool_result_v2,
)

ARMS_AUTO_FORCED = ("Auto", "Forced")
ARMS_PROSE = ("DirectPC", "TwoTurnProsePC", "Structured")
TURN1_MAX_OUTPUT_TOKENS = 32768
TURN2_MAX_OUTPUT_TOKENS = 16384
REASONING_EFFORT = "high"
MAX_ATTEMPTS = 5

_PC = """You are an expert in causal inference and the PC algorithm for causal discovery from observational data.

Given correlational premises (marginal dependencies and conditional independencies) and a causal hypothesis: determine the skeleton by removing every pair stated conditionally independent; retain separating sets; orient unshielded colliders where the middle node is absent from the separator; then apply Meek's rules to a fixed point. The stated independencies are closed-world. A hypothesis is deducible only if it holds in every DAG completion of the resulting CPDAG.
"""

SYSTEM_DIRECT_PC = _PC + 'Return plain prose and end with exactly "Answer: Yes" or "Answer: No".'
SYSTEM_PROSE_T1 = _PC + "This is turn 1 of a two-turn protocol. Record a complete CPDAG analysis in free prose (variables, skeleton, separators, colliders, directed and undirected edges). Do not answer Yes/No and do not call a tool."
SYSTEM_PROSE_T2 = "You are an expert in causal inference. Using the original problem and the previous free-prose PC analysis, decide whether the hypothesis holds in every valid DAG completion. Return plain prose and end with exactly \"Answer: Yes\" or \"Answer: No\"."

def question_input(question: str) -> str:
    premise, hypothesis = split_question(question)
    return f'Question: {premise}\nCan we deduce the following: {hypothesis}? Answer "Yes" or "No".\n'

def prose_turn1_input(question: str) -> str:
    premise, hypothesis = split_question(question)
    return f"Question: {premise}\nHypothesis to evaluate in turn 2: {hypothesis}\n\nWrite the complete PC/CPDAG analysis in free prose only.\n"

def prose_turn2_input(question: str, materialized: str) -> str:
    premise, hypothesis = split_question(question)
    return f'Original problem:\nQuestion: {premise}\nCan we deduce the following: {hypothesis}? Answer "Yes" or "No".\n\nPrevious free-prose PC analysis:\n{materialized.strip()}\n\nNow answer the hypothesis; end with exactly "Answer: Yes" or "Answer: No".\n'

def structured_turn1_request(model: str, question: str, tool_choice: object) -> dict:
    return {"model": model, "input": [{"role": "system", "content": SYSTEM_STRUCTURED_V2_TURN1}, {"role": "user", "content": question_input(question)}], "reasoning": {"effort": REASONING_EFFORT}, "max_output_tokens": TURN1_MAX_OUTPUT_TOKENS, "tools": [CAUSAL_ANALYSIS_TOOL], "tool_choice": tool_choice}

def structured_turn2_request(model: str, question: str, call: dict, materialized: str) -> dict:
    return {"model": model, "input": [{"role": "system", "content": SYSTEM_STRUCTURED_V2_TURN2}, {"role": "user", "content": question_input(question)}, call, {"type": "function_call_output", "call_id": call.get("call_id"), "output": materialized}], "reasoning": {"effort": REASONING_EFFORT}, "max_output_tokens": TURN2_MAX_OUTPUT_TOKENS}

def direct_request(model: str, question: str) -> dict:
    return {"model": model, "input": [{"role": "system", "content": SYSTEM_DIRECT_PC}, {"role": "user", "content": question_input(question)}], "reasoning": {"effort": REASONING_EFFORT}, "max_output_tokens": TURN2_MAX_OUTPUT_TOKENS}

def prose_turn1_request(model: str, question: str) -> dict:
    return {"model": model, "input": [{"role": "system", "content": SYSTEM_PROSE_T1}, {"role": "user", "content": prose_turn1_input(question)}], "reasoning": {"effort": REASONING_EFFORT}, "max_output_tokens": TURN1_MAX_OUTPUT_TOKENS}

def prose_turn2_request(model: str, question: str, materialized: str) -> dict:
    return {"model": model, "input": [{"role": "system", "content": SYSTEM_PROSE_T2}, {"role": "user", "content": prose_turn2_input(question, materialized)}], "reasoning": {"effort": REASONING_EFFORT}, "max_output_tokens": TURN2_MAX_OUTPUT_TOKENS}

def parse_structured_turn1(raw: dict) -> tuple[dict, str]:
    calls = [x for x in raw.get("output", []) if x.get("type") == "function_call"]
    if len(calls) != 1 or calls[0].get("name") != "CausalAnalysis":
        raise ValueError("structured turn 1 requires exactly one CausalAnalysis function_call")
    analysis = exact_analysis(calls[0].get("arguments", ""))
    return calls[0], tool_result_v2(analysis)
