"""Inference pipeline: single conversation with built-in KG tool call.

Flow per sample:
1. User prompt + tool schema → model thinks → constrained tool call (KG JSON)
2. Parse KG, convert to DOT
3. Same conversation + tool result (KG JSON + DOT) → model reasons → Answer: Yes/No

The KG generation is NOT a separate step — it's an embedded function call
within one conversation, enforced by regex-constrained decoding.
"""

import json
import logging
from pathlib import Path
from typing import Optional

import pandas as pd
from datasets import load_dataset
from vllm import LLM, SamplingParams

from .config import ExperimentConfig
from .evaluate import extract_answer
from .prompts import (
    SYSTEM,
    SYSTEM_BASELINE,
    SYSTEM_BASELINE_ENHANCED,
    SYSTEM_STRUCTURED_ENHANCED,
    SYSTEM_STRUCTURED_V2,
    SYSTEM_STRUCTURED_V2_NEUTRAL,
    SYSTEM_STRUCTURED_V2_PARAPHRASE,
    make_baseline_prompt,
    make_tool_result,
    make_tool_result_v2,
    make_tool_result_v2_neutral,
    make_user_prompt,
)
from .schema import (
    TOOLS,
    TOOLS_ANALYSIS,
    CausalAnalysis,
    KnowledgeGraph,
    analysis_to_dot,
    build_analysis_regex,
    build_analysis_regex_mistral,
    build_kg_regex,
    kg_to_dot,
    parse_analysis_from_output,
    parse_kg_from_output,
    validate_analysis,
    validate_kg,
)

logger = logging.getLogger(__name__)


def _split_question(text: str) -> tuple[str, str]:
    parts = text.split("Hypothesis:", 1)
    premise = parts[0].replace("Premise:", "").strip()
    hypothesis = parts[1].strip() if len(parts) > 1 else ""
    return premise, hypothesis


def _make_turn2_user(premise: str, hypothesis: str, probe_mode: str) -> str:
    """Build the turn-2 user message, applying probe modifications."""
    if probe_mode == "no_premise":
        return (
            f"Can we deduce the following: {hypothesis}? "
            'Answer "Yes" or "No".\n'
        )
    return make_user_prompt(premise, hypothesis)


def _scramble_analysis(analysis: dict, seed: int, mode: str = "all") -> dict:
    """Shuffle/flip CPDAG edges to produce a structurally invalid version.

    ``mode`` controls which CPDAG components get randomised:
      - "all" (default): the full scramble originally used by scrambled_cpdag.
        Randomises skeleton / directed / undirected; empties v_structures and
        non_adjacent. Everything downstream is noise.
      - "skeleton_only": only randomise `skeleton`; leave v_structures,
        non_adjacent, directed, undirected untouched.
      - "vstruct_only": only randomise `v_structures`; leave everything else
        untouched (pairs of variables sampled per v-structure triple).
      - "directed_only": only randomise `directed`; leave skeleton /
        undirected / v_structures / non_adjacent untouched.
    """
    import random as _random
    rng = _random.Random(seed)
    out = dict(analysis)
    variables = list(analysis.get("variables", []))
    if len(variables) < 2:
        return out

    def _new_edge(arrow: str) -> str:
        a, b = rng.sample(variables, 2)
        return f"{a}{arrow}{b}"

    def _new_triple() -> str:
        # v-structures use "X -> Z <- Y" notation (3 distinct vars)
        if len(variables) < 3:
            return ""
        x, z, y = rng.sample(variables, 3)
        return f"{x} -> {z} <- {y}"

    if mode == "all":
        out["skeleton"]    = [_new_edge("-")  for _ in analysis.get("skeleton", [])]
        out["directed"]    = [_new_edge("->") for _ in analysis.get("directed", [])]
        out["undirected"]  = [_new_edge("-")  for _ in analysis.get("undirected", [])]
        out["v_structures"] = []
        out["non_adjacent"] = []
    elif mode == "skeleton_only":
        out["skeleton"] = [_new_edge("-") for _ in analysis.get("skeleton", [])]
    elif mode == "vstruct_only":
        orig = analysis.get("v_structures", [])
        new = [_new_triple() for _ in orig]
        out["v_structures"] = [t for t in new if t]
    elif mode == "directed_only":
        out["directed"] = [_new_edge("->") for _ in analysis.get("directed", [])]
    else:
        raise ValueError(f"Unknown scramble mode: {mode}")
    return out


def _drop_analysis_fields(analysis: dict, fields_csv: str) -> dict:
    """Drop named CPDAG fields before passing to turn-2 (schema ablation)."""
    if not fields_csv:
        return analysis
    drop = {f.strip() for f in fields_csv.split(",") if f.strip()}
    return {k: ([] if k in drop else v) for k, v in analysis.items()}


class Pipeline:
    def __init__(self, config: ExperimentConfig):
        self.config = config
        self.out = Path(config.output_dir) / config.name
        self.out.mkdir(parents=True, exist_ok=True)

        logger.info("Loading %s (tp=%d, tokenizer_mode=%s)",
                    config.model.model_id, config.model.tensor_parallel_size,
                    config.model.tokenizer_mode)
        llm_kwargs = dict(
            model=config.model.model_id,
            download_dir=config.model.download_dir,
            tensor_parallel_size=config.model.tensor_parallel_size,
            gpu_memory_utilization=config.model.gpu_memory_utilization,
            max_model_len=config.model.max_model_len,
            tokenizer_mode=config.model.tokenizer_mode,
        )
        # xgrammar (vllm default) has compatibility issues with non-Qwen
        # tokenizers: Mistral (FSM traversal >12min), Gemma 4 (regex not
        # enforced correctly). Outlines handles all regex patterns reliably.
        # Keep xgrammar only for Qwen where it's proven fast and correct.
        is_qwen = "qwen" in config.model.model_id.lower()
        if config.constrained_decoding and not is_qwen:
            from vllm.config import StructuredOutputsConfig
            llm_kwargs["structured_outputs_config"] = StructuredOutputsConfig(backend="outlines")
            logger.info("Non-Qwen model detected — using outlines backend for structured outputs")
        self.llm = LLM(**llm_kwargs)
        self.tok = self.llm.get_tokenizer()
        # Mistral tokenizer uses a different chat-template backend that doesn't
        # accept Qwen-specific kwargs (enable_thinking) and emits [TOOL_CALLS]
        # envelopes instead of <tool_call>.  We detect it and adjust accordingly.
        self._is_mistral_tok = "Mistral" in type(self.tok).__name__

        # Build constrained-decoding regex. Both Qwen and Mistral are forced to
        # emit a required thinking block before the structured causal analysis:
        #   - Qwen: <think>...</think><tool_call>{KG-JSON}</tool_call>
        #   - Mistral: [THINK]...[/THINK]<raw CausalAnalysis JSON>
        # Without a thinking prefix, Magistral collapses PC reasoning and emits
        # trivial CPDAGs (observed 2026-04-12 smoke).
        self._kg_regex: Optional[str] = None
        if config.constrained_decoding:
            try:
                if self._is_mistral_tok:
                    if config.method == "structured_enhanced":
                        self._kg_regex = build_analysis_regex_mistral(config.model.enable_thinking)
                        logger.info("Mistral regex built: [THINK]...[/THINK] + CausalAnalysis JSON")
                    else:
                        logger.warning("Mistral + legacy KG method not implemented; running unconstrained")
                else:
                    if config.method == "structured_enhanced":
                        self._kg_regex = build_analysis_regex(config.model.enable_thinking)
                    else:
                        self._kg_regex = build_kg_regex(config.model.enable_thinking)
                    logger.info("Qwen-style regex built: <think>...</think><tool_call>{...}</tool_call>")
            except Exception as e:
                logger.warning("Constrained decoding unavailable, falling back to free: %s", e)

    # ── helpers ──────────────────────────────────────

    BATCH_SIZE = 100  # avoid constrained-decoding slowdown on large batches

    def _chat_kwargs(self, tools: Optional[list]) -> dict:
        """Build kwargs for llm.chat() that work on both Qwen (HF) and Mistral backends."""
        kwargs: dict = {}
        if tools:
            kwargs["tools"] = tools
        # Qwen's chat template reads enable_thinking from chat_template_kwargs.
        # Mistral's template doesn't understand it and will error, so skip.
        # Must pass explicitly for False too: Qwen3 template defaults to True,
        # so omitting the kwarg leaves thinking on, which conflicts with a
        # constrained-decoding regex built for no-thinking (deadlocks xgrammar).
        if not self._is_mistral_tok:
            kwargs["chat_template_kwargs"] = {"enable_thinking": self.config.model.enable_thinking}
        return kwargs

    def _batched_chat_with_checkpoint(
        self,
        messages_list: list[list[dict]],
        indices: list[int],
        params: SamplingParams,
        output_dir: Path,
        suffix: str = ".txt",
        tools: Optional[list] = None,
    ) -> dict[int, str]:
        """Batched chat with per-batch checkpoint.

        Generates only for samples whose output file doesn't exist yet.
        Writes each sample's raw text to ``output_dir/sample_{idx}{suffix}``
        immediately after its batch completes.

        Returns {sample_index: raw_text} for ALL indices (cached + new).
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        chat_kwargs = self._chat_kwargs(tools)

        # ── detect already-completed samples ──
        cached: dict[int, str] = {}
        todo_idx: list[int] = []
        todo_msgs: list[list[dict]] = []
        for idx, msgs in zip(indices, messages_list):
            fpath = output_dir / f"sample_{idx}{suffix}"
            if fpath.exists():
                cached[idx] = fpath.read_text()
            else:
                todo_idx.append(idx)
                todo_msgs.append(msgs)

        if cached:
            logger.info("Checkpoint: %d/%d already complete, %d remaining",
                        len(cached), len(indices), len(todo_idx))
        if not todo_idx:
            logger.info("All samples cached — skipping generation")
            return cached

        # ── generate in batches, write per-batch ──
        for start in range(0, len(todo_msgs), self.BATCH_SIZE):
            batch_msgs = todo_msgs[start : start + self.BATCH_SIZE]
            batch_idx = todo_idx[start : start + self.BATCH_SIZE]
            logger.info("Generating batch %d–%d / %d",
                        batch_idx[0] + 1, batch_idx[-1] + 1, len(indices))
            outputs = self.llm.chat(batch_msgs, sampling_params=params, **chat_kwargs)
            for idx, out in zip(batch_idx, outputs):
                raw = out.outputs[0].text
                cached[idx] = raw
                with open(output_dir / f"sample_{idx}{suffix}", "w") as f:
                    f.write(raw)

        return cached

    def _make_params(self, max_tokens: int, use_kg_regex: bool = False) -> SamplingParams:
        kwargs = dict(
            max_tokens=max_tokens,
            temperature=self.config.model.temperature,
            top_p=self.config.model.top_p,
        )
        if use_kg_regex and self._kg_regex:
            from vllm.sampling_params import StructuredOutputsParams
            kwargs["structured_outputs"] = StructuredOutputsParams(regex=self._kg_regex)
        return SamplingParams(**kwargs)

    def load_data(self) -> pd.DataFrame:
        if self.config.dataset_path:
            # Load from local CSV (e.g. refactorization / paraphrasing OOD test)
            import re as _re
            df = pd.read_csv(self.config.dataset_path)
            df = df.rename(columns={"input": "question"})
            # Binarize labels: v1 paraphrasing uses 3-class (0=neutral, 1=entailment, 2=contradiction)
            # Map to binary: 1 stays 1 (deducible), everything else → 0 (not deducible)
            if df["label"].max() > 1:
                n_before = df["label"].value_counts().to_dict()
                df["label"] = (df["label"] == 1).astype(int)
                logger.info("Binarized labels: %s → {0: %d, 1: %d}",
                            n_before, (df["label"] == 0).sum(), (df["label"] == 1).sum())
            # Parse num_variables from input text if column missing
            if "num_variables" not in df.columns:
                def _parse_nvars(text):
                    m = _re.search(r"(\d+) variables?", text)
                    return int(m.group(1)) if m else 0
                df["num_variables"] = df["question"].apply(_parse_nvars)
            logger.info("Loaded %d samples from %s", len(df), self.config.dataset_path)
            return df[["question", "label", "num_variables"]]
        ds = load_dataset(self.config.dataset_name)
        split = self.config.split
        return pd.DataFrame({
            "question": ds[split]["input"],
            "label": ds[split]["label"],
            "num_variables": ds[split]["num_variables"],
        })

    # ── main entry ───────────────────────────────────

    def run(self) -> dict:
        df = self.load_data()
        if self.config.label_filter >= 0:
            df = df[df["label"] == self.config.label_filter].reset_index(drop=True)
        if self.config.max_samples > 0:
            df = df.head(self.config.max_samples)
        questions = df["question"].tolist()
        labels = df["label"].tolist()
        logger.info("Loaded %d samples (split=%s)", len(questions), self.config.split)

        if self.config.method == "baseline":
            predictions = self._run_baseline(questions)
        elif self.config.method == "baseline_enhanced":
            predictions = self._run_baseline_enhanced(questions)
        elif self.config.method in ("structured", "structured_enhanced"):
            predictions = self._run_structured(questions)
        else:
            raise ValueError(f"Unknown method: {self.config.method}")

        results = {
            "predictions": predictions,
            "labels": labels,
            "num_variables": df["num_variables"].tolist(),
        }
        with open(self.out / "results.json", "w") as f:
            json.dump(results, f, indent=2)

        # Save experiment metadata for reproducibility
        from dataclasses import asdict
        metadata = {
            "model": asdict(self.config.model),
            "dataset": self.config.dataset_name,
            "split": self.config.split,
            "method": self.config.method,
            "constrained_decoding": self.config.constrained_decoding,
            "n_samples": len(questions),
        }
        with open(self.out / "metadata.json", "w") as f:
            json.dump(metadata, f, indent=2)

        logger.info("Results saved to %s", self.out)
        return results

    # ── structured: single conversation with tool call ─

    def _run_structured(self, questions: list[str]) -> list[int]:
        parsed = [_split_question(q) for q in questions]
        is_v2 = self.config.method == "structured_enhanced"

        # Select components based on version
        if is_v2:
            if self.config.neutral_prompt:
                sys_prompt = SYSTEM_STRUCTURED_V2_NEUTRAL
            elif self.config.paraphrase_prompt:
                sys_prompt = SYSTEM_STRUCTURED_V2_PARAPHRASE
            else:
                sys_prompt = SYSTEM_STRUCTURED_V2
            tools = TOOLS_ANALYSIS
            tool_name = "CausalAnalysis"
        else:
            sys_prompt = SYSTEM
            tools = TOOLS
            tool_name = "KnowledgeGraph"

        # No prompt-level nudge needed: Mistral-family models are constrained
        # via JSON-schema structured outputs (see __init__); Qwen uses the
        # <think>/<tool_call> regex. Both force the model to emit a valid
        # structured representation without any prose manipulation.
        user_suffix = ""

        # --- Turn 1: generate causal analysis / KG (with checkpoint) ---
        logger.info("Generating %s (%d samples, constrained=%s)…",
                     "causal analysis" if is_v2 else "knowledge graphs",
                     len(questions), self._kg_regex is not None)

        kg_dir = self.out / "kg_generation"
        kg_dir.mkdir(parents=True, exist_ok=True)

        # Detect already-completed Turn 1 samples
        initial_messages: list[list[dict]] = []
        todo_kg_idx: list[int] = []
        for i, (premise, hypothesis) in enumerate(parsed):
            if (kg_dir / f"sample_{i}.json").exists():
                continue
            todo_kg_idx.append(i)
            initial_messages.append([
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": make_user_prompt(premise, hypothesis) + user_suffix},
            ])

        if len(todo_kg_idx) < len(questions):
            logger.info("Turn 1 checkpoint: %d/%d already complete, %d remaining",
                        len(questions) - len(todo_kg_idx), len(questions), len(todo_kg_idx))

        if todo_kg_idx:
            kg_params = self._make_params(self.config.max_tokens_kg, use_kg_regex=True)
            chat_kwargs = self._chat_kwargs(tools)
            for start in range(0, len(initial_messages), self.BATCH_SIZE):
                batch_msgs = initial_messages[start : start + self.BATCH_SIZE]
                batch_idx = todo_kg_idx[start : start + self.BATCH_SIZE]
                logger.info("Generating batch %d–%d / %d",
                            batch_idx[0] + 1, batch_idx[-1] + 1, len(questions))
                outputs = self.llm.chat(batch_msgs, sampling_params=kg_params, **chat_kwargs)
                for idx, out in zip(batch_idx, outputs):
                    raw = out.outputs[0].text
                    if is_v2:
                        result = parse_analysis_from_output(raw)
                        valid = result is not None and validate_analysis(result)
                    else:
                        result = parse_kg_from_output(raw)
                        valid = result is not None and validate_kg(result)
                    with open(kg_dir / f"sample_{idx}.json", "w") as f:
                        json.dump({"raw": raw, "parsed": result, "valid": valid},
                                  f, indent=2, ensure_ascii=False)

        # Load all KG results from disk (cached + newly generated)
        kgs: list[Optional[dict]] = []
        for i in range(len(questions)):
            d = json.load(open(kg_dir / f"sample_{i}.json"))
            kgs.append(d["parsed"] if d["valid"] else None)

        valid_n = sum(1 for kg in kgs if kg is not None)
        logger.info("Analysis: %d/%d valid (%.1f%%)", valid_n, len(kgs), 100 * valid_n / len(kgs))

        # --- Turn 2: continue conversation → answer ---
        logger.info("Generating final answers…")

        cont_messages: list[list[dict]] = []
        fallback_count = 0
        probe_mode = self.config.probe_mode
        drop_fields = self.config.drop_fields
        if probe_mode != "none":
            logger.info("Turn-2 probe enabled: %s", probe_mode)
        if drop_fields:
            logger.info("Turn-2 schema ablation: dropping fields {%s}", drop_fields)
        _scramble_mode_map = {
            "scrambled_cpdag":          "all",
            "scrambled_skeleton_only":  "skeleton_only",
            "scrambled_vstruct_only":   "vstruct_only",
            "scrambled_directed_only":  "directed_only",
        }
        for i, ((premise, hypothesis), kg) in enumerate(zip(parsed, kgs)):
            if kg:
                # Apply probe / ablation modifications to the analysis dict
                kg_for_turn2 = kg
                if is_v2:
                    if probe_mode in _scramble_mode_map:
                        kg_for_turn2 = _scramble_analysis(
                            kg_for_turn2, seed=i,
                            mode=_scramble_mode_map[probe_mode],
                        )
                    if drop_fields:
                        kg_for_turn2 = _drop_analysis_fields(kg_for_turn2, drop_fields)
                    dot = analysis_to_dot(kg_for_turn2)
                    if self.config.neutral_prompt:
                        tool_content = make_tool_result_v2_neutral(kg_for_turn2, dot)
                    else:
                        tool_content = make_tool_result_v2(kg_for_turn2, dot)
                else:
                    dot = kg_to_dot(kg_for_turn2)
                    tool_content = make_tool_result(kg_for_turn2, dot, enhanced=False)

                tc_id = f"call{i:05d}"  # 9 chars, alphanumeric (Mistral constraint)
                msgs = [
                    {"role": "system", "content": sys_prompt},
                    {"role": "user", "content": _make_turn2_user(premise, hypothesis, probe_mode)},
                    {
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [{
                            "id": tc_id,
                            "type": "function",
                            "function": {
                                "name": tool_name,
                                "arguments": json.dumps(kg_for_turn2),
                            },
                        }],
                    },
                    {
                        "role": "tool",
                        "name": tool_name,
                        "tool_call_id": tc_id,
                        "content": tool_content,
                    },
                ]
                cont_messages.append(msgs)
            elif is_v2:
                # V2 fallback: clean baseline_enhanced prompt (no tool noise)
                fallback_count += 1
                msgs = [
                    {"role": "system", "content": SYSTEM_BASELINE_ENHANCED},
                    {"role": "user", "content": make_baseline_prompt(premise, hypothesis)},
                ]
                cont_messages.append(msgs)
            else:
                # V1 fallback: tool context with failure message
                fallback_count += 1
                tc_id = f"call{i:05d}"
                msgs = [
                    {"role": "system", "content": sys_prompt},
                    {"role": "user", "content": make_user_prompt(premise, hypothesis)},
                    {
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [{
                            "id": tc_id,
                            "type": "function",
                            "function": {
                                "name": tool_name,
                                "arguments": "{}",
                            },
                        }],
                    },
                    {
                        "role": "tool",
                        "name": tool_name,
                        "tool_call_id": tc_id,
                        "content": (
                            "Failed to construct knowledge graph. "
                            "Answer based on the premises alone."
                        ),
                    },
                ]
                cont_messages.append(msgs)

        if fallback_count:
            logger.info("Fallback to baseline for %d/%d failed analyses",
                        fallback_count, len(kgs))

        ans_params = self._make_params(self.config.max_tokens_answer)
        ans_dir = self.out / "final_answers"
        raw_map = self._batched_chat_with_checkpoint(
            cont_messages,
            indices=list(range(len(questions))),
            params=ans_params,
            output_dir=ans_dir,
            tools=tools,
        )

        predictions = []
        for i in range(len(questions)):
            predictions.append(extract_answer(raw_map[i]))

        return predictions

    # ── baseline: direct prompting ───────────────────

    def _run_baseline_enhanced(self, questions: list[str]) -> list[int]:
        # W1 fix: allow the baseline to use SYSTEM_STRUCTURED_V2 so the
        # baseline and structured arms share the exact same Turn-1 system
        # prompt (instruction-matched baseline).
        if self.config.baseline_prompt_variant == "struct":
            sys_prompt = SYSTEM_STRUCTURED_V2
            logger.info("Baseline (enhanced, struct prompt): direct prompting (%d samples)…",
                        len(questions))
        else:
            sys_prompt = SYSTEM_BASELINE_ENHANCED
            logger.info("Baseline (enhanced): direct prompting (%d samples)…",
                        len(questions))
        messages_list = []
        for q in questions:
            premise, hypothesis = _split_question(q)
            messages_list.append([
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": make_baseline_prompt(premise, hypothesis)},
            ])

        ans_dir = self.out / "final_answers"
        raw_map = self._batched_chat_with_checkpoint(
            messages_list,
            indices=list(range(len(questions))),
            params=self._make_params(self.config.max_tokens_answer),
            output_dir=ans_dir,
        )

        predictions = []
        for i in range(len(questions)):
            predictions.append(extract_answer(raw_map[i]))
        return predictions

    def _run_baseline(self, questions: list[str]) -> list[int]:
        logger.info("Baseline: direct prompting (%d samples)…", len(questions))
        messages_list = []
        for q in questions:
            premise, hypothesis = _split_question(q)
            messages_list.append([
                {"role": "system", "content": SYSTEM_BASELINE},
                {"role": "user", "content": make_baseline_prompt(premise, hypothesis)},
            ])

        ans_dir = self.out / "final_answers"
        raw_map = self._batched_chat_with_checkpoint(
            messages_list,
            indices=list(range(len(questions))),
            params=self._make_params(self.config.max_tokens_answer),
            output_dir=ans_dir,
        )

        predictions = []
        for i in range(len(questions)):
            predictions.append(extract_answer(raw_map[i]))
        return predictions
