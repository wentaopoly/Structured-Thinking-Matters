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
    make_baseline_prompt,
    make_tool_result,
    make_tool_result_v2,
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
        if self.config.model.enable_thinking and not self._is_mistral_tok:
            kwargs["chat_template_kwargs"] = {"enable_thinking": True}
        return kwargs

    def _batched_chat(
        self,
        messages_list: list[list[dict]],
        params: SamplingParams,
        tools: Optional[list] = None,
    ) -> list:
        """Batched multi-turn chat. Returns flat list of RequestOutput."""
        chat_kwargs = self._chat_kwargs(tools)
        results = []
        for start in range(0, len(messages_list), self.BATCH_SIZE):
            batch = messages_list[start : start + self.BATCH_SIZE]
            logger.info("Generating batch %d–%d / %d",
                        start + 1, start + len(batch), len(messages_list))
            results.extend(self.llm.chat(batch, sampling_params=params, **chat_kwargs))
        return results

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

        # --- Turn 1: generate causal analysis / KG ---
        logger.info("Generating %s (%d samples, constrained=%s)…",
                     "causal analysis" if is_v2 else "knowledge graphs",
                     len(questions), self._kg_regex is not None)

        initial_messages = [
            [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": make_user_prompt(premise, hypothesis) + user_suffix},
            ]
            for premise, hypothesis in parsed
        ]

        kg_params = self._make_params(self.config.max_tokens_kg, use_kg_regex=True)
        kg_outputs = self._batched_chat(initial_messages, kg_params, tools=tools)

        # Parse results
        kgs: list[Optional[dict]] = []
        kg_dir = self.out / "kg_generation"
        kg_dir.mkdir(exist_ok=True)

        for i, out in enumerate(kg_outputs):
            raw = out.outputs[0].text
            if is_v2:
                result = parse_analysis_from_output(raw)
                valid = result is not None and validate_analysis(result)
            else:
                result = parse_kg_from_output(raw)
                valid = result is not None and validate_kg(result)
            kgs.append(result if valid else None)
            with open(kg_dir / f"sample_{i}.json", "w") as f:
                json.dump({"raw": raw, "parsed": result, "valid": valid},
                          f, indent=2, ensure_ascii=False)

        valid_n = sum(1 for kg in kgs if kg is not None)
        logger.info("Analysis: %d/%d valid (%.1f%%)", valid_n, len(kgs), 100 * valid_n / len(kgs))

        # --- Turn 2: continue conversation → answer ---
        logger.info("Generating final answers…")

        cont_messages: list[list[dict]] = []
        fallback_count = 0
        for i, ((premise, hypothesis), kg) in enumerate(zip(parsed, kgs)):
            if kg:
                # Valid analysis/KG — build tool-call continuation
                if is_v2:
                    dot = analysis_to_dot(kg)
                    tool_content = make_tool_result_v2(kg, dot)
                else:
                    dot = kg_to_dot(kg)
                    tool_content = make_tool_result(kg, dot, enhanced=False)

                tc_id = f"call{i:05d}"  # 9 chars, alphanumeric (Mistral constraint)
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
                                "arguments": json.dumps(kg),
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
        ans_outputs = self._batched_chat(cont_messages, ans_params, tools=tools)

        ans_dir = self.out / "final_answers"
        ans_dir.mkdir(exist_ok=True)
        predictions = []
        for i, out in enumerate(ans_outputs):
            raw = out.outputs[0].text
            pred = extract_answer(raw)
            predictions.append(pred)
            with open(ans_dir / f"sample_{i}.txt", "w") as f:
                f.write(raw)

        return predictions

    # ── baseline: direct prompting ───────────────────

    def _run_baseline_enhanced(self, questions: list[str]) -> list[int]:
        logger.info("Baseline (enhanced): direct prompting (%d samples)…", len(questions))
        messages_list = []
        for q in questions:
            premise, hypothesis = _split_question(q)
            messages_list.append([
                {"role": "system", "content": SYSTEM_BASELINE_ENHANCED},
                {"role": "user", "content": make_baseline_prompt(premise, hypothesis)},
            ])

        outputs = self._batched_chat(
            messages_list, self._make_params(self.config.max_tokens_answer)
        )

        ans_dir = self.out / "final_answers"
        ans_dir.mkdir(exist_ok=True)
        predictions = []
        for i, out in enumerate(outputs):
            raw = out.outputs[0].text
            pred = extract_answer(raw)
            predictions.append(pred)
            with open(ans_dir / f"sample_{i}.txt", "w") as f:
                f.write(raw)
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

        outputs = self._batched_chat(
            messages_list, self._make_params(self.config.max_tokens_answer)
        )

        ans_dir = self.out / "final_answers"
        ans_dir.mkdir(exist_ok=True)
        predictions = []
        for i, out in enumerate(outputs):
            raw = out.outputs[0].text
            pred = extract_answer(raw)
            predictions.append(pred)
            with open(ans_dir / f"sample_{i}.txt", "w") as f:
                f.write(raw)
        return predictions
