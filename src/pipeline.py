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
    make_baseline_prompt,
    make_tool_result,
    make_user_prompt,
)
from .schema import (
    TOOLS,
    build_kg_regex,
    kg_to_dot,
    parse_kg_from_output,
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

        logger.info("Loading %s (tp=%d)", config.model.model_id, config.model.tensor_parallel_size)
        self.llm = LLM(
            model=config.model.model_id,
            download_dir=config.model.download_dir,
            tensor_parallel_size=config.model.tensor_parallel_size,
            gpu_memory_utilization=config.model.gpu_memory_utilization,
            max_model_len=config.model.max_model_len,
        )
        self.tok = self.llm.get_tokenizer()

        # Build regex for constrained KG decoding
        self._kg_regex: Optional[str] = None
        if config.constrained_decoding:
            try:
                self._kg_regex = build_kg_regex(config.model.enable_thinking)
                logger.info("Constrained decoding: regex built successfully")
            except Exception as e:
                logger.warning("Constrained decoding unavailable, falling back to free: %s", e)

    # ── helpers ──────────────────────────────────────

    def _apply_template(self, messages: list[dict], tools: Optional[list] = None) -> str:
        kwargs: dict = {"tokenize": False, "add_generation_prompt": True}
        if tools:
            kwargs["tools"] = tools
        if self.config.model.enable_thinking:
            kwargs["enable_thinking"] = True
        return self.tok.apply_chat_template(messages, **kwargs)

    def _make_params(self, max_tokens: int, use_kg_regex: bool = False) -> SamplingParams:
        params = SamplingParams(
            max_tokens=max_tokens,
            temperature=self.config.model.temperature,
            top_p=self.config.model.top_p,
        )
        if use_kg_regex and self._kg_regex:
            try:
                from vllm.sampling_params import GuidedDecodingParams
                params.guided_decoding = GuidedDecodingParams(regex=self._kg_regex)
            except ImportError:
                logger.warning("GuidedDecodingParams not available in this vLLM version")
        return params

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
        questions = df["question"].tolist()
        labels = df["label"].tolist()
        logger.info("Loaded %d samples (split=%s)", len(questions), self.config.split)

        if self.config.method == "baseline":
            predictions = self._run_baseline(questions)
        else:
            predictions = self._run_structured(questions)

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

        # --- Turn 1: generate KG via constrained tool call ---
        logger.info("Generating knowledge graphs (%d samples, constrained=%s)…",
                     len(questions), self._kg_regex is not None)

        initial_prompts = []
        for premise, hypothesis in parsed:
            msgs = [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": make_user_prompt(premise, hypothesis)},
            ]
            initial_prompts.append(self._apply_template(msgs, tools=TOOLS))

        kg_params = self._make_params(self.config.max_tokens_kg, use_kg_regex=True)
        kg_outputs = self.llm.generate(initial_prompts, kg_params)

        # Parse KGs
        kgs: list[Optional[dict]] = []
        kg_dir = self.out / "kg_generation"
        kg_dir.mkdir(exist_ok=True)

        for i, out in enumerate(kg_outputs):
            raw = out.outputs[0].text
            kg = parse_kg_from_output(raw)
            valid = kg is not None and validate_kg(kg)
            kgs.append(kg if valid else None)
            with open(kg_dir / f"sample_{i}.json", "w") as f:
                json.dump({"raw": raw, "parsed": kg, "valid": valid},
                          f, indent=2, ensure_ascii=False)

        valid_n = sum(1 for kg in kgs if kg is not None)
        logger.info("KG: %d/%d valid (%.1f%%)", valid_n, len(kgs), 100 * valid_n / len(kgs))

        # --- Turn 2: continue same conversation with tool result → answer ---
        logger.info("Generating final answers (with KG context)…")

        cont_prompts = []
        for i, ((premise, hypothesis), kg) in enumerate(zip(parsed, kgs)):
            if kg:
                kg_dot = kg_to_dot(kg)
                tool_content = make_tool_result(kg, kg_dot)
                kg_args = kg       # dict — template uses tojson
            else:
                tool_content = (
                    "Failed to construct knowledge graph. "
                    "Answer based on the premises alone."
                )
                kg_args = {}

            msgs = [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": make_user_prompt(premise, hypothesis)},
                # Assistant's tool call (reconstructed from Turn 1)
                {
                    "role": "assistant",
                    "tool_calls": [{
                        "type": "function",
                        "function": {
                            "name": "KnowledgeGraph",
                            "arguments": kg_args,
                        },
                    }],
                },
                # Tool result: KG JSON + DOT fed back
                {
                    "role": "tool",
                    "name": "KnowledgeGraph",
                    "content": tool_content,
                },
            ]
            cont_prompts.append(self._apply_template(msgs, tools=TOOLS))

        ans_params = self._make_params(self.config.max_tokens_answer)
        ans_outputs = self.llm.generate(cont_prompts, ans_params)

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

    def _run_baseline(self, questions: list[str]) -> list[int]:
        logger.info("Baseline: direct prompting (%d samples)…", len(questions))
        prompts = []
        for q in questions:
            premise, hypothesis = _split_question(q)
            msgs = [
                {"role": "system", "content": SYSTEM_BASELINE},
                {"role": "user", "content": make_baseline_prompt(premise, hypothesis)},
            ]
            prompts.append(self._apply_template(msgs))

        outputs = self.llm.generate(prompts, self._make_params(self.config.max_tokens_answer))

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
