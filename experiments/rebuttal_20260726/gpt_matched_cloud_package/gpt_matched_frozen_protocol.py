"""Frozen CPDAG prompt/schema contract copied from src/schema.py and src/prompts.py."""
from __future__ import annotations
import json

# Exact six-field CausalAnalysis v2 contract.  No free-form reasoning field is permitted.
ANALYSIS_FIELDS = ("variables", "skeleton", "non_adjacent", "v_structures", "directed", "undirected")
CAUSAL_ANALYSIS_TOOL = {"type": "function", "name": "CausalAnalysis", "description": "Structured causal analysis following the PC algorithm.\n\n    Determine the causal skeleton, identify v-structures, apply Meek's rules,\n    and record the resulting CPDAG.", "parameters": {"type": "object", "required": list(ANALYSIS_FIELDS), "properties": {
    "variables": {"type": "array", "items": {"type": "string"}, "description": "All variable names, e.g. ['A', 'B', 'C', 'D']"},
    "skeleton": {"type": "array", "items": {"type": "string"}, "description": "Adjacent pairs in the causal skeleton (edges remaining after removing conditionally independent pairs). Format: ['A-B', 'C-D', 'A-E']"},
    "non_adjacent": {"type": "array", "items": {"type": "string"}, "description": "Non-adjacent pairs with their separating set. Format: ['A-C|B', 'E-F|A,C,D']"},
    "v_structures": {"type": "array", "items": {"type": "string"}, "description": "Identified v-structures (colliders). X->Z<-Y requires: X,Y non-adjacent; both adjacent to Z; Z NOT in sep(X,Y). Format: ['A->E<-C', 'B->F<-D']"},
    "directed": {"type": "array", "items": {"type": "string"}, "description": "All edges with determined direction from v-structures and Meek's rules. Format: ['A->E', 'C->E', 'E->F']"},
    "undirected": {"type": "array", "items": {"type": "string"}, "description": "Skeleton edges whose direction cannot be determined. Format: ['D-E', 'A-F']"},
}}}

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
SYSTEM_STRUCTURED_V2 = _ALGORITHM + 'End your final answer with exactly "Answer: Yes" or "Answer: No".'
SYSTEM_STRUCTURED_V2_TURN1 = _ALGORITHM + "Your output for this turn MUST be a call to the CausalAnalysis tool recording your complete CPDAG. Do not answer the hypothesis (Yes/No) in this turn — even if the answer seems obvious. The hypothesis will be evaluated against your CPDAG in a subsequent turn. Always call the tool, including on trivial cases."
# src/prompts.py's structured V2 final-answer prompt, named explicitly for this API package.
SYSTEM_STRUCTURED_V2_TURN2 = SYSTEM_STRUCTURED_V2
SYSTEM_BASELINE_TWO_TURN_FREE_ANALYSIS = "You are an expert in causal inference. This is the first turn of a two-turn direct baseline. Explain your reasoning in free text. Do NOT give the final Yes/No answer yet, and do NOT include an 'Answer: Yes' or 'Answer: No' line. The final answer will be requested in the second turn."
SYSTEM_BASELINE_TWO_TURN_FREE_ANSWER = "You are an expert in causal inference. You will receive the original causal problem plus your previous free-text reasoning. Now answer whether the hypothesis can be deduced from the premises.\n\nEnd your response with exactly \"Answer: Yes\" or \"Answer: No\"."

def split_question(question: str) -> tuple[str, str]:
    marker = "\nHypothesis:"
    if marker not in question: raise ValueError("Corr2Cause question lacks Hypothesis marker")
    premise, hypothesis = question.split(marker, 1)
    return premise, hypothesis.strip()
def free_analysis_prompt(premise: str, hypothesis: str) -> str:
    return f"Question: {premise}\nHypothesis to answer later: {hypothesis}\n\nPlease explain your reasoning in free text. Do not give the final Yes/No answer in this turn.\n"
def free_answer_prompt(premise: str, hypothesis: str, reasoning: str) -> str:
    return f"Original problem:\nQuestion: {premise}\nCan we deduce the following: {hypothesis}? Answer \"Yes\" or \"No\".\n\nYour previous free-text reasoning:\n{reasoning.strip()}\n\nNow, based on your previous reasoning, answer the hypothesis. End with exactly \"Answer: Yes\" or \"Answer: No\".\n"
def analysis_to_dot(analysis: dict) -> str:
    lines=["digraph CPDAG {"]
    lines += [f'  "{v}";' for v in analysis["variables"]]
    lines += [f'  "{a.strip()}" -> "{b.strip()}";' for e in analysis["directed"] if len((p:=e.split("->")))==2 for a,b in [p]]
    lines += [f'  "{a.strip()}" -> "{b.strip()}" [dir=none];' for e in analysis["undirected"] if "->" not in e and len((p:=e.split("-")))==2 for a,b in [p]]
    return "\n".join(lines+["}"])
def tool_result_v2(analysis: dict) -> str:
    dot=analysis_to_dot(analysis)
    return "\n".join(["Causal analysis recorded. Your CPDAG summary:\n",f"  Variables: {', '.join(analysis['variables'])}",f"  Skeleton: {', '.join(analysis['skeleton']) or '(none)'}",f"  Non-adjacent: {', '.join(analysis['non_adjacent']) or '(none)'}",f"  V-structures: {', '.join(analysis['v_structures']) or '(none)'}",f"  Directed: {', '.join(analysis['directed']) or '(none)'}",f"  Undirected: {', '.join(analysis['undirected']) or '(none)'}",f"\n{dot}","\nNow evaluate the hypothesis against this CPDAG:","1. Check if the relevant edge exists in the skeleton.","2. Check if its direction is determined in the directed edges.","3. For undetermined edges: enumerate ALL valid DAG completions and verify the hypothesis holds in EVERY one.","4. For indirect causation claims: check if a directed path exists in ALL valid completions.","5. Use systematic case analysis — do NOT simply conclude 'direction is unknown, therefore No'.","6. DO NOT re-run the PC algorithm or call the CausalAnalysis tool again — the CPDAG above is final. Verify the hypothesis against it and respond in plain prose, ending with exactly 'Answer: Yes' or 'Answer: No'."])
def exact_analysis(arguments: str) -> dict:
    value=json.loads(arguments)
    if not isinstance(value,dict) or set(value)!=set(ANALYSIS_FIELDS): raise ValueError("CausalAnalysis fields must exactly match frozen six-field schema")
    if not all(isinstance(value[k],list) for k in ANALYSIS_FIELDS): raise ValueError("all CausalAnalysis fields must be lists")
    if not value["variables"] or not all(isinstance(x,str) for v in value.values() for x in v): raise ValueError("CausalAnalysis must contain nonempty string variables and string lists")
    return value
