"""CLadder rung-1 adapter: loader, Pydantic schema, prompts, and parsers.

CLadder (Jin et al. NeurIPS 2023) differs from Corr2Cause in three ways:
  1. The causal DAG is given in natural language, not inferred from
     independencies — so we do NOT run PC skeleton/v-structure discovery.
  2. Rung-1 queries come in three types (correlation / marginal / exp_away)
     and each requires different reasoning over the same given structure.
  3. The answer often hinges on a numeric comparison of probabilities from
     the premise, not only on graph structure.

Accordingly this module defines a task-specific `CausalScenario` schema
(replaces CausalAnalysis for CLadder) and a dedicated system prompt. The
existing constrained-decoding / two-turn pipeline is reused via the
`structured_cladder` method branch in src/pipeline.py.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Optional

import pandas as pd
from pydantic import BaseModel, Field

from .schema import _to_openai_tool


# ─────────────────────── Schema ───────────────────────

class CausalScenario(BaseModel):
    """Structured extraction of a CLadder rung-1 scenario.

    Captures the given DAG, query type, and the numerical facts stated
    in the premise so the second turn can reason with a clean, typed
    representation instead of natural-language probability phrases.
    """

    variables: list[str] = Field(
        ...,
        description=(
            "Variable symbols used in the scenario, e.g. ['X', 'V2', 'Y']. "
            "Use exactly the symbols that appear in the background graph "
            "description."
        ),
    )
    variable_meanings: list[str] = Field(
        ...,
        description=(
            "Natural-language meaning of each variable, in the SAME order "
            "as 'variables'. E.g. ['husband', 'wife', 'alarm clock']."
        ),
    )
    directed_edges: list[str] = Field(
        ...,
        description=(
            "Given directed edges of the causal DAG. Format: 'X->Y'. "
            "e.g. ['X->V2', 'X->Y', 'V2->Y']."
        ),
    )
    query_type: str = Field(
        ...,
        description=(
            "One of: 'correlation' (question compares P(Y|X=1) vs P(Y|X=0)), "
            "'marginal' (asks about P(Y=1) overall), or 'explaining_away' "
            "(collider-conditioning scenario comparing P(Y|X,Z) vs P(Y|Z))."
        ),
    )
    probability_facts: list[str] = Field(
        ...,
        description=(
            "Every probability value stated in the premise, rewritten in "
            "formal notation. E.g. ['P(X=1)=0.77', 'P(Y=1|X=0)=0.26', "
            "'P(Y=1|X=1)=0.76']. Include ALL numbers from the premise."
        ),
    )
    target_quantity: str = Field(
        ...,
        description=(
            "Formal expression of the question's target. "
            "For marginal: 'P(Y=1)'. For correlation: "
            "'compare P(Y=1|X=1) with P(Y=1|X=0)'. For explaining_away: "
            "'P(Y=1|X=1,V3=1) vs P(Y=1|V3=1)'."
        ),
    )


TOOLS_CLADDER = [_to_openai_tool(CausalScenario)]


# ─────────────────────── Constrained decoding regex ───────────────────────

def build_cladder_regex(enable_thinking: bool = True) -> str:
    """Regex forcing <think>...</think><tool_call>{CausalScenario-JSON}</tool_call>."""
    from outlines_core.json_schema import build_regex_from_schema

    schema_str = json.dumps(CausalScenario.model_json_schema())
    args_regex = build_regex_from_schema(schema_str)

    tool_call_body = (
        r'\{"name":\s*"CausalScenario",\s*"arguments":\s*'
        + args_regex
        + r"\}"
    )
    tool_call = r"<tool_call>\s*" + tool_call_body + r"\s*</tool_call>"
    if enable_thinking:
        return r"<think>\s*[\s\S]+?</think>\s*" + tool_call
    return tool_call


# ─────────────────────── Parsing / validation ───────────────────────

_SCENARIO_FIELDS = (
    "variables", "variable_meanings", "directed_edges",
    "query_type", "probability_facts", "target_quantity",
)


def parse_scenario_from_output(text: str) -> Optional[dict]:
    """Extract CausalScenario dict from model output. Robust to several envelopes.

    Handles:
      1. <tool_call>{"name":"CausalScenario","arguments":{...}}</tool_call>  (JSON envelope)
      2. <tool_call><function=CausalScenario><parameter=X>...</parameter>...  (Qwen XML envelope)
      3. Any raw JSON block containing 'variables' and 'directed_edges' fields
    """
    # Strategy 1: JSON tool_call envelope
    match = re.search(r"<tool_call>\s*(.*?)\s*</tool_call>", text, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group(1))
            args = data.get("arguments", data)
            if isinstance(args, str):
                args = json.loads(args)
            if "variables" in args and "directed_edges" in args:
                return args
        except (json.JSONDecodeError, KeyError, TypeError):
            pass

    # Strategy 2: Qwen XML-parameter envelope
    #   <tool_call><function=CausalScenario><parameter=X>...</parameter>...</function></tool_call>
    fields: dict = {}
    for fname in _SCENARIO_FIELDS:
        param = re.search(rf"<parameter={fname}>\s*(.*?)\s*</parameter>", text, re.DOTALL)
        if param:
            content = param.group(1).strip()
            try:
                fields[fname] = json.loads(content)
            except (json.JSONDecodeError, TypeError):
                # Some models emit bare strings instead of JSON strings for
                # scalar fields — keep as-is if that's the case.
                if fname in ("query_type", "target_quantity"):
                    fields[fname] = content.strip('"').strip("'")
    if "variables" in fields and "directed_edges" in fields:
        return fields

    # Strategy 3: raw JSON block somewhere in the text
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
                        if "variables" in data and "directed_edges" in data:
                            return data
                    except json.JSONDecodeError:
                        pass
                    break
    return None


def validate_scenario(scenario: dict) -> bool:
    """Minimal validation: required fields present with correct types."""
    if not scenario.get("variables"):
        return False
    required_lists = ("variables", "variable_meanings", "directed_edges",
                      "probability_facts")
    for f in required_lists:
        if not isinstance(scenario.get(f), list):
            return False
    if not isinstance(scenario.get("query_type"), str):
        return False
    if not isinstance(scenario.get("target_quantity"), str):
        return False
    return True


def scenario_to_summary(scenario: dict) -> str:
    """Render a CausalScenario as human-readable bullet summary for Turn 2."""
    vars_ = scenario.get("variables", [])
    means = scenario.get("variable_meanings", [])
    pairs = [f"{v} ({m})" for v, m in zip(vars_, means)]

    lines = [
        f"  Variables: {', '.join(pairs) or '(none)'}",
        f"  DAG edges: {', '.join(scenario.get('directed_edges', [])) or '(none)'}",
        f"  Query type: {scenario.get('query_type', '?')}",
        f"  Target quantity: {scenario.get('target_quantity', '?')}",
        "  Probability facts:",
    ]
    facts = scenario.get("probability_facts", [])
    if facts:
        lines.extend(f"    - {f}" for f in facts)
    else:
        lines.append("    (none stated)")
    return "\n".join(lines)


# ─────────────────────── Prompts ───────────────────────

# Baseline: direct prompt with light causal framing. No structured intermediate.
SYSTEM_CLADDER_BASELINE = (
    "You are an expert in causal inference and probabilistic reasoning. "
    "You will be given a description of a causal scenario that states:\n"
    "  - Which variables have a direct effect on which others (the causal "
    "DAG).\n"
    "  - Numerical probability values (marginal and conditional "
    "probabilities).\n"
    "  - A yes/no question about correlation, marginal probability, or an "
    "explaining-away effect.\n\n"
    "Reason carefully step by step, then give a final decision.\n"
    'End your response with exactly "Answer: Yes" or "Answer: No".'
)


SYSTEM_CLADDER_STRUCTURED = (
    "You are an expert in causal inference and probabilistic reasoning on "
    "Bayesian networks.\n\n"
    "You will be given a causal scenario that states:\n"
    "  1. A directed acyclic graph (DAG) over a small set of variables, "
    "described in natural language ('X has a direct effect on Y').\n"
    "  2. Numerical probability values (marginal P(X), conditional "
    "P(Y|X), etc.).\n"
    "  3. A yes/no question of one of three types:\n"
    "       - correlation: compare P(Y=1|X=1) with P(Y=1|X=0).\n"
    "       - marginal: reason about the unconditional P(Y=1) using the "
    "law of total probability.\n"
    "       - explaining_away: a collider X -> Z <- Y is conditioned on, "
    "creating a spurious dependence between X and Y given Z.\n\n"
    "## Step 1: Identify variables\n"
    "List every variable symbol (X, Y, V2, V3, ...) and its natural-language "
    "meaning.\n\n"
    "## Step 2: Transcribe the causal DAG\n"
    "Write out every directed edge exactly as stated in the premise "
    "('A has a direct effect on B' -> 'A->B'). Do NOT add or remove "
    "edges.\n\n"
    "## Step 3: Classify the query\n"
    "Decide whether the question is about correlation, marginal, or "
    "explaining_away. Use the wording of the question:\n"
    "  - 'more likely than ... overall' / 'the overall ...' => marginal\n"
    "  - 'when observing', 'smaller when', 'larger when' => correlation\n"
    "  - 'if we look at people who are [collider]' => explaining_away\n\n"
    "## Step 4: Extract probability facts\n"
    "Rewrite every numerical value in the premise in formal notation "
    "(P(X=1), P(Y=1|X=0, V2=1), etc.). Miss NOTHING.\n\n"
    "## Step 5: Name the target quantity\n"
    "State what the question is asking about in formal notation (e.g. "
    "'P(Y=1)' or 'compare P(Y=1|X=1) with P(Y=1|X=0)').\n\n"
    "## Step 6: Record via the CausalScenario tool\n\n"
    "Your output for this turn MUST be a call to the CausalScenario tool. "
    "Do NOT answer the yes/no question in this turn. The question will be "
    "evaluated in a subsequent turn."
)


def make_cladder_user_prompt(background: str, given_info: str, question: str) -> str:
    """Build the user-message body for CLadder rung-1 (both baseline and structured)."""
    return (
        f"{background.strip()}\n\n"
        f"{given_info.strip()}\n\n"
        f"Question: {question.strip()}\n"
        'Answer "Yes" or "No".'
    )


def make_cladder_tool_result(scenario: dict) -> str:
    """Turn-2 tool result — guides the model to the right reasoning routine."""
    summary = scenario_to_summary(scenario)
    qt = scenario.get("query_type", "").lower()
    if "marginal" in qt:
        guidance = (
            "This is a MARGINAL query. Use the law of total probability:\n"
            "  P(Y=1) = sum_{x} P(Y=1|X=x) * P(X=x)\n"
            "(extend over additional parents of Y if the DAG has them). "
            "Compute P(Y=1), compare to 0.5, and answer Yes if the "
            "question's claimed direction agrees with the computed value."
        )
    elif "correl" in qt:
        guidance = (
            "This is a CORRELATION query. Compare the two conditional "
            "probabilities:\n"
            "  P(Y=1|X=1) and P(Y=1|X=0)\n"
            "If they differ, X and Y are correlated (even when causally "
            "unrelated via a confounder/collider). Answer Yes/No to the "
            "question based on whether the stated direction matches the "
            "sign of the difference."
        )
    elif "explain" in qt or "exp_away" in qt:
        guidance = (
            "This is an EXPLAINING-AWAY query. Identify the collider Z "
            "(common effect of X and Y in the DAG) and compute:\n"
            "  P(Y=1|X=1, Z=z) vs P(Y=1|X=0, Z=z)\n"
            "Conditioning on Z opens the path X -> Z <- Y, creating a "
            "spurious dependence. Answer based on whether the stated "
            "direction matches the sign of the difference."
        )
    else:
        guidance = (
            "Use the structured facts above to compute the target quantity "
            "and compare it to what the question asks."
        )
    return (
        "Causal scenario recorded.\n\n"
        f"{summary}\n\n"
        f"{guidance}\n\n"
        'Now provide concise step-by-step reasoning and end with exactly '
        '"Answer: Yes" or "Answer: No".'
    )


# ─────────────────────── Loader ───────────────────────

def load_cladder_rung1(
    data_dir: str | Path,
    query_types: Optional[list[str]] = None,
    max_samples: int = 0,
    question_ids: Optional[list[int]] = None,
    variant: str = "balanced",
    rung: int = 1,
) -> pd.DataFrame:
    """Load CLadder rung-1 questions joined with their DAG description.

    Args:
        data_dir: directory containing cladder-v1-q-balanced.json and
            cladder-v1-meta-models.json (unzipped cladder-v1.zip).
        query_types: optional filter subset of {'correlation', 'marginal',
            'exp_away'}. Default = all.
        max_samples: if >0, take the first N samples after filtering.

    Returns a DataFrame with columns:
      - question_id, desc_id, query_type, graph_id, story_id, difficulty
      - background: NL graph description
      - given_info: NL probabilities
      - question: NL yes/no question
      - input: pre-joined "background + given_info + question" user prompt body
      - label: 1 if answer is 'yes' else 0
      - num_variables: inferred from reasoning.step0
    """
    data_dir = Path(data_dir)
    # Supported variants: 'balanced' (default), 'anticommonsense',
    # 'commonsense', 'nonsense', 'easy', 'hard', 'aggregate'.
    q_file = data_dir / f"cladder-v1-q-{variant}.json"
    questions = json.loads(q_file.read_text())
    meta_models = json.loads((data_dir / "cladder-v1-meta-models.json").read_text())

    lookup = {
        (m["model_id"], m["story_id"], m["graph_id"]): m
        for m in meta_models
    }

    rows = []
    var_re = re.compile(r"\b([VXY]\d?)\s*=")
    id_filter = set(question_ids) if question_ids else None
    for q in questions:
        if q["meta"]["rung"] != rung:
            continue
        if id_filter is not None and q["question_id"] not in id_filter:
            continue
        qt = q["meta"]["query_type"]
        if query_types and qt not in query_types:
            continue
        key = (q["meta"]["model_id"], q["meta"]["story_id"], q["meta"]["graph_id"])
        m = lookup[key]
        prompt_body = make_cladder_user_prompt(
            background=m["background"],
            given_info=q["given_info"],
            question=q["question"],
        )
        # Some rungs (e.g. rung 2 `backadj`) have reasoning=None.  Fall back
        # to counting variables mentioned in the background graph description.
        reasoning = q.get("reasoning") or {}
        step0 = reasoning.get("step0", "") if isinstance(reasoning, dict) else ""
        n_vars = len({v for v in var_re.findall(step0)})
        if n_vars == 0:
            n_vars = len({v for v in var_re.findall(m.get("structure", ""))})
        rows.append({
            "question_id": q["question_id"],
            "desc_id": q["desc_id"],
            "query_type": qt,
            "graph_id": q["meta"]["graph_id"],
            "story_id": q["meta"]["story_id"],
            "difficulty": m.get("difficulty", ""),
            "background": m["background"],
            "given_info": q["given_info"],
            "question_text": q["question"],
            "input": prompt_body,
            "label": 1 if q["answer"].strip().lower() == "yes" else 0,
            "num_variables": n_vars,
        })

    df = pd.DataFrame(rows)
    if max_samples > 0:
        df = df.head(max_samples).reset_index(drop=True)
    return df
