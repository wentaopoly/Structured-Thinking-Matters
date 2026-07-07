"""Inference pipeline: OpenAI-compatible HTTP API backend (async).

Mirrors src/pipeline.py but talks to a remote OpenAI-compatible API (proxy,
Azure, OpenAI, etc.) instead of running vllm locally. Preserves:

- The two supported methods we care about here: baseline_enhanced,
  structured_enhanced.
- Per-sample checkpoint layout (kg_generation/sample_{i}.json and
  final_answers/sample_{i}.txt).
- Output contract (results.json, metadata.json) so src/evaluate.py works
  unmodified.

Differences vs. Pipeline:

- Structural validity of the CausalAnalysis tool call comes from forced
  tool_choice + JSON schema, not from regex-constrained decoding.
- Reasoning/thinking is owned by the server (reasoning_effort param). We do
  NOT inject <think> wrappers.
- Concurrency via asyncio + Semaphore, not vllm batching.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any, Optional

import pandas as pd
from datasets import load_dataset
from openai import APIError, APITimeoutError, AsyncOpenAI, RateLimitError

from .config import APIExperimentConfig
from .evaluate import extract_answer
from .prompts import (
    SYSTEM_BASELINE_ENHANCED,
    SYSTEM_STRUCTURED_V2,
    SYSTEM_STRUCTURED_V2_TURN1,
    make_baseline_prompt,
    make_tool_result_v2,
    make_user_prompt,
)
from .schema import (
    TOOLS_ANALYSIS,
    analysis_to_dot,
    parse_analysis_from_output,
    validate_analysis,
)

logger = logging.getLogger(__name__)

# Transient errors that justify a backoff-retry.
_RETRYABLE_EXC = (APITimeoutError, RateLimitError, APIError, asyncio.TimeoutError)


def _split_question(text: str) -> tuple[str, str]:
    parts = text.split("Hypothesis:", 1)
    premise = parts[0].replace("Premise:", "").strip()
    hypothesis = parts[1].strip() if len(parts) > 1 else ""
    return premise, hypothesis


def _extract_usage(response: Any, duration_s: float) -> dict:
    """Pull prompt/completion/reasoning token counts + latency from a Responses-API response.

    Field names in the Responses API differ from chat.completions:
        input_tokens  ~ prompt_tokens
        output_tokens ~ completion_tokens
        output_tokens_details.reasoning_tokens
        input_tokens_details.cached_tokens
    We normalise to the chat-completions-style keys the rest of the code
    (and downstream analysis scripts) already expect.
    """
    u = getattr(response, "usage", None)
    if u is None:
        return {"duration_s": round(duration_s, 3)}
    # Responses API fields
    prompt = getattr(u, "input_tokens", None)
    completion = getattr(u, "output_tokens", None)
    # Fall back to chat.completions names if someone points this at the
    # legacy endpoint (for backward compatibility during migration).
    if prompt is None:
        prompt = getattr(u, "prompt_tokens", 0) or 0
    if completion is None:
        completion = getattr(u, "completion_tokens", 0) or 0
    reasoning = 0
    odetails = getattr(u, "output_tokens_details", None) or getattr(u, "completion_tokens_details", None)
    if odetails is not None:
        reasoning = getattr(odetails, "reasoning_tokens", 0) or 0
    cached = 0
    idetails = getattr(u, "input_tokens_details", None) or getattr(u, "prompt_tokens_details", None)
    if idetails is not None:
        cached = getattr(idetails, "cached_tokens", 0) or 0
    return {
        "prompt_tokens": prompt,
        "completion_tokens": completion,
        "reasoning_tokens": reasoning,
        "cached_tokens": cached,
        "total_tokens": getattr(u, "total_tokens", 0) or (prompt + completion),
        "duration_s": round(duration_s, 3),
    }


def _to_responses_tools(chat_tools: list) -> list:
    """Convert chat.completions tools format to Responses-API format.

    chat.completions: [{"type":"function", "function":{"name":..., "description":..., "parameters":...}}]
    responses:        [{"type":"function", "name":...,       "description":...,       "parameters":...}]
    """
    out = []
    for t in chat_tools:
        if t.get("type") == "function" and "function" in t:
            f = t["function"]
            out.append({
                "type": "function",
                "name": f.get("name"),
                "description": f.get("description", ""),
                "parameters": f.get("parameters", {}),
            })
        else:
            out.append(t)  # already in responses format
    return out


def _responses_get_tool_call(response: Any, name: str) -> Optional[dict]:
    """Extract a single named function_call from a Responses-API response.

    Returns {"call_id": ..., "name": ..., "arguments": ...} or None.
    """
    for item in getattr(response, "output", []) or []:
        if getattr(item, "type", None) == "function_call":
            if getattr(item, "name", None) == name:
                return {
                    "call_id": getattr(item, "call_id", ""),
                    "name": item.name,
                    "arguments": getattr(item, "arguments", "") or "",
                }
    return None


def _responses_get_text(response: Any) -> str:
    """Extract the final output text from a Responses-API response."""
    # Prefer the convenience accessor when available.
    text = getattr(response, "output_text", None)
    if text:
        return text
    # Otherwise walk message items manually.
    parts = []
    for item in getattr(response, "output", []) or []:
        if getattr(item, "type", None) == "message":
            for c in getattr(item, "content", []) or []:
                if getattr(c, "type", None) in ("output_text", "text"):
                    parts.append(getattr(c, "text", "") or "")
    return "".join(parts)


class _Progress:
    """Coarse progress printer. Logs every `every` increments (atomic under lock)."""

    def __init__(self, total: int, label: str, every: int = 50):
        self.total = total
        self.label = label
        self.every = every
        self.done = 0
        self.failed = 0
        self._lock = asyncio.Lock()

    async def tick(self, failed: bool = False) -> None:
        async with self._lock:
            self.done += 1
            if failed:
                self.failed += 1
            if self.done % self.every == 0 or self.done == self.total:
                logger.info(
                    "%s: %d/%d (%.1f%%)  failed=%d",
                    self.label, self.done, self.total,
                    100 * self.done / self.total, self.failed,
                )


class PipelineAPI:
    def __init__(self, config: APIExperimentConfig):
        self.config = config
        self.out = Path(config.output_dir) / config.name
        self.out.mkdir(parents=True, exist_ok=True)

        base_url = os.environ.get(config.model.base_url_env)
        api_key = os.environ.get(config.model.api_key_env)
        if not base_url:
            raise RuntimeError(f"Env var {config.model.base_url_env} is unset.")
        if not api_key:
            raise RuntimeError(f"Env var {config.model.api_key_env} is unset.")
        base_url = base_url.rstrip("/")
        if not base_url.endswith("/v1"):
            base_url = base_url + "/v1"

        self.client = AsyncOpenAI(
            base_url=base_url,
            api_key=api_key,
            timeout=config.model.request_timeout_s,
        )
        self.semaphore = asyncio.Semaphore(config.model.max_concurrency)
        logger.info(
            "PipelineAPI: model=%s base=%s concurrency=%d reasoning_effort=%s",
            config.model.model_id, base_url, config.model.max_concurrency,
            config.model.reasoning_effort,
        )

    # ── data loading (kept local; imports no vllm) ───────────────────

    def load_data(self) -> pd.DataFrame:
        if self.config.dataset_path:
            import re as _re
            df = pd.read_csv(self.config.dataset_path)
            df = df.rename(columns={"input": "question"})
            if df["label"].max() > 1:
                n_before = df["label"].value_counts().to_dict()
                df["label"] = (df["label"] == 1).astype(int)
                logger.info("Binarized labels: %s → {0: %d, 1: %d}",
                            n_before, (df["label"] == 0).sum(),
                            (df["label"] == 1).sum())
            if "num_variables" not in df.columns:
                def _parse(t):
                    m = _re.search(r"(\d+) variables?", t)
                    return int(m.group(1)) if m else 0
                df["num_variables"] = df["question"].apply(_parse)
            logger.info("Loaded %d samples from %s", len(df), self.config.dataset_path)
            return df[["question", "label", "num_variables"]]
        ds = load_dataset(self.config.dataset_name)
        return pd.DataFrame({
            "question": ds[self.config.split]["input"],
            "label": ds[self.config.split]["label"],
            "num_variables": ds[self.config.split]["num_variables"],
        })

    # ── core async helper with retry ─────────────────────────────────

    def _base_kwargs(self, **override) -> dict:
        """Build common kwargs for a Responses-API call.

        We migrated from chat.completions → responses (2026-04-22) because
        gpt-5.4-mini with tools + reasoning_effort is only supported on
        the Responses endpoint.  Field mapping:
            messages                -> input
            max_completion_tokens   -> max_output_tokens
            reasoning_effort="high" -> reasoning={"effort":"high"}
            tools (chat format)     -> tools (responses format, flattened)
        """
        k: dict = {"model": self.config.model.model_id}
        # gpt-5-series reasoning models reject temperature/top_p on the
        # Responses endpoint.  We still accept them in APIModelConfig for
        # backward compatibility but only pass them through when reasoning
        # is disabled (i.e. non-reasoning models like gpt-4o).
        if not self.config.model.reasoning_effort:
            k["temperature"] = self.config.model.temperature
            k["top_p"] = self.config.model.top_p
        else:
            k["reasoning"] = {"effort": self.config.model.reasoning_effort}
        # Map caller-supplied chat.completions-style keys to Responses-API ones.
        for src, dst in (
            ("messages", "input"),
            ("max_completion_tokens", "max_output_tokens"),
        ):
            if src in override:
                override[dst] = override.pop(src)
        if "tools" in override:
            override["tools"] = _to_responses_tools(override["tools"])
        k.update(override)
        return k

    async def _chat_once(self, **kwargs) -> tuple[Any, float]:
        """Make a Responses-API call with retry.

        Returns (response, total_duration_s) where duration_s is wall-clock
        across all retry attempts — matters for per-sample cost/latency
        accounting.  Kept the name `_chat_once` to minimise diff; the
        underlying endpoint is /v1/responses now.
        """
        max_retries = self.config.model.max_retries
        last_exc: Optional[Exception] = None
        t_start = time.time()
        for attempt in range(max_retries + 1):
            try:
                async with self.semaphore:
                    resp = await self.client.responses.create(**kwargs)
                return resp, time.time() - t_start
            except _RETRYABLE_EXC as e:
                last_exc = e
                if attempt == max_retries:
                    break
                delay = 2 ** attempt + 0.2 * attempt
                await asyncio.sleep(delay)
        assert last_exc is not None
        raise last_exc

    # ── main entry point ─────────────────────────────────────────────

    def run(self) -> dict:
        return asyncio.run(self._run_async())

    async def _run_async(self) -> dict:
        df = self.load_data()
        if self.config.label_filter >= 0:
            df = df[df["label"] == self.config.label_filter].reset_index(drop=True)
        if self.config.max_samples > 0:
            df = df.head(self.config.max_samples)
        questions = df["question"].tolist()
        labels = df["label"].tolist()
        logger.info("Running %d samples (method=%s)", len(questions), self.config.method)

        if self.config.method == "baseline_enhanced":
            predictions = await self._run_baseline_enhanced(questions)
        elif self.config.method == "structured_enhanced":
            predictions = await self._run_structured_enhanced(questions)
        else:
            raise ValueError(
                f"PipelineAPI only supports 'baseline_enhanced' or "
                f"'structured_enhanced'; got method={self.config.method!r}"
            )

        results = {
            "predictions": predictions,
            "labels": labels,
            "num_variables": df["num_variables"].tolist(),
        }
        with open(self.out / "results.json", "w") as f:
            json.dump(results, f, indent=2)

        metadata = {
            "backend": "api",
            "model": asdict(self.config.model),
            "dataset": self.config.dataset_name,
            "dataset_path": self.config.dataset_path,
            "split": self.config.split,
            "method": self.config.method,
            "n_samples": len(questions),
        }
        with open(self.out / "metadata.json", "w") as f:
            json.dump(metadata, f, indent=2)

        usage_summary = self._aggregate_usage(df["num_variables"].tolist())
        with open(self.out / "usage.json", "w") as f:
            json.dump(usage_summary, f, indent=2)
        t = usage_summary.get("totals", {})
        logger.info(
            "Usage: prompt=%s, completion=%s (reasoning=%s, cached=%s), "
            "cumulative call time=%.1fs across %d calls",
            f"{t.get('prompt_tokens', 0):,}",
            f"{t.get('completion_tokens', 0):,}",
            f"{t.get('reasoning_tokens', 0):,}",
            f"{t.get('cached_tokens', 0):,}",
            t.get("cumulative_call_time_s", 0.0),
            usage_summary.get("n_calls", 0),
        )

        logger.info("Results saved to %s", self.out)
        return results

    # ── usage aggregation ────────────────────────────────────────────

    def _aggregate_usage(self, num_variables: list[int]) -> dict:
        """Read per-sample usage checkpoints and aggregate.

        Structured runs have both turn1 (kg_generation/*.json) and
        turn2 (final_answers/*.usage.json). Baseline has only the latter.
        """
        n = len(num_variables)
        kg_dir = self.out / "kg_generation"
        ans_dir = self.out / "final_answers"

        def _read_turn1(i: int) -> Optional[dict]:
            p = kg_dir / f"sample_{i}.json"
            if not p.exists():
                return None
            d = json.load(open(p))
            return d.get("usage")

        def _read_turn2(i: int) -> Optional[dict]:
            p = ans_dir / f"sample_{i}.usage.json"
            if not p.exists():
                return None
            d = json.load(open(p))
            # Strip non-usage bookkeeping
            return {k: v for k, v in d.items()
                    if k not in ("failed", "fallback")}

        per_sample: list[dict] = []
        for i in range(n):
            rec: dict = {"idx": i, "num_variables": num_variables[i]}
            if self.config.method == "structured_enhanced":
                t1 = _read_turn1(i)
                t2 = _read_turn2(i)
                if t1:
                    rec["turn1"] = t1
                if t2:
                    rec["turn2"] = t2
            else:
                base = _read_turn2(i)
                if base:
                    rec["call"] = base
            per_sample.append(rec)

        # Aggregate totals and per-complexity means.
        fields = ("prompt_tokens", "completion_tokens", "reasoning_tokens",
                  "cached_tokens", "total_tokens", "duration_s")

        def _sum_call_records(records: list[dict]) -> dict:
            totals = {f: 0 for f in fields}
            for r in records:
                for f in fields:
                    totals[f] += r.get(f, 0) or 0
            return totals

        # Flatten all call records (turn1, turn2, baseline) into one list
        # for aggregation purposes.
        all_calls: list[dict] = []
        for rec in per_sample:
            for key in ("turn1", "turn2", "call"):
                if key in rec:
                    all_calls.append(rec[key])

        totals = _sum_call_records(all_calls)
        # Wall-clock duration isn't additive in async world (many calls run
        # in parallel). The sum is still useful as "model time spent" but
        # rename to avoid confusion with true wall clock.
        totals["cumulative_call_time_s"] = round(totals.pop("duration_s"), 2)

        mean_per_sample = {
            f: round(totals[f] / n, 2) if n > 0 else 0
            for f in ("prompt_tokens", "completion_tokens", "reasoning_tokens",
                      "cached_tokens", "total_tokens")
        }

        # Per-complexity breakdown
        by_complexity: dict = {}
        for nv in sorted(set(num_variables)):
            idxs = [i for i, v in enumerate(num_variables) if v == nv]
            sub_calls: list[dict] = []
            for i in idxs:
                rec = per_sample[i]
                for key in ("turn1", "turn2", "call"):
                    if key in rec:
                        sub_calls.append(rec[key])
            sub_totals = _sum_call_records(sub_calls)
            sub_mean = {
                f: round(sub_totals[f] / len(idxs), 2) if idxs else 0
                for f in ("prompt_tokens", "completion_tokens",
                          "reasoning_tokens", "total_tokens")
            }
            by_complexity[str(nv)] = {
                "n_samples": len(idxs),
                "mean_per_sample": sub_mean,
            }

        return {
            "method": self.config.method,
            "model": self.config.model.model_id,
            "n_samples": n,
            "n_calls": len(all_calls),
            "totals": {
                "prompt_tokens": totals["prompt_tokens"],
                "completion_tokens": totals["completion_tokens"],
                "reasoning_tokens": totals["reasoning_tokens"],
                "cached_tokens": totals["cached_tokens"],
                "total_tokens": totals["total_tokens"],
                "cumulative_call_time_s": totals["cumulative_call_time_s"],
            },
            "mean_per_sample": mean_per_sample,
            "by_complexity": by_complexity,
            "per_sample": per_sample,
        }

    # ── structured_enhanced: forced CausalAnalysis + 2-turn ──────────

    async def _run_structured_enhanced(self, questions: list[str]) -> list[int]:
        parsed = [_split_question(q) for q in questions]
        kg_dir = self.out / "kg_generation"
        kg_dir.mkdir(parents=True, exist_ok=True)
        ans_dir = self.out / "final_answers"
        ans_dir.mkdir(parents=True, exist_ok=True)

        # ── Turn 1 ──
        n_cached_turn1 = sum(
            1 for i in range(len(questions)) if (kg_dir / f"sample_{i}.json").exists()
        )
        if n_cached_turn1:
            logger.info("Turn 1 checkpoint: %d/%d already complete",
                        n_cached_turn1, len(questions))

        turn1_prog = _Progress(len(questions) - n_cached_turn1,
                               "Turn 1 (CausalAnalysis)")
        if turn1_prog.total > 0:
            await asyncio.gather(*[
                self._turn1_one(i, p, h, kg_dir, turn1_prog)
                for i, (p, h) in enumerate(parsed)
            ])

        # ── Collect Turn 1 results ──
        # NB: when Turn-1 call exhausts retries we intentionally do NOT write
        # a checkpoint file (so resume can retry cleanly).  Missing file →
        # treat as kg=None and let Turn-2 use the baseline-fallback branch.
        kgs: list[Optional[dict]] = []
        missing_t1 = 0
        for i in range(len(questions)):
            path = kg_dir / f"sample_{i}.json"
            if not path.exists():
                kgs.append(None)
                missing_t1 += 1
                continue
            d = json.load(open(path))
            kgs.append(d["parsed"] if d["valid"] else None)
        valid_n = sum(1 for k in kgs if k is not None)
        logger.info("Turn 1: %d/%d valid (%.1f%%); %d missing (will use baseline fallback in Turn 2)",
                    valid_n, len(kgs), 100 * valid_n / len(kgs), missing_t1)

        # ── Turn 2 ──
        n_cached_turn2 = sum(
            1 for i in range(len(questions)) if (ans_dir / f"sample_{i}.txt").exists()
        )
        if n_cached_turn2:
            logger.info("Turn 2 checkpoint: %d/%d already complete",
                        n_cached_turn2, len(questions))

        turn2_prog = _Progress(len(questions) - n_cached_turn2, "Turn 2 (answer)")
        if turn2_prog.total > 0:
            await asyncio.gather(*[
                self._turn2_one(i, p, h, kg, ans_dir, turn2_prog)
                for i, ((p, h), kg) in enumerate(zip(parsed, kgs))
            ])

        # ── Extract answers ──
        # Same robustness: if a Turn-2 call exhausted retries we have no file;
        # extract_answer("") returns 0 (No), which is the benchmark's majority
        # class — better than crashing.
        predictions: list[int] = []
        missing_t2 = 0
        for i in range(len(questions)):
            path = ans_dir / f"sample_{i}.txt"
            if not path.exists():
                predictions.append(extract_answer(""))
                missing_t2 += 1
                continue
            predictions.append(extract_answer(path.read_text()))
        if missing_t2:
            logger.warning("Turn 2: %d/%d samples missing (answered as default 'No')",
                           missing_t2, len(questions))
        return predictions

    async def _turn1_one(
        self, idx: int, premise: str, hypothesis: str,
        kg_dir: Path, prog: _Progress,
    ) -> None:
        target = kg_dir / f"sample_{idx}.json"
        if target.exists():
            return

        messages = [
            {"role": "system", "content": SYSTEM_STRUCTURED_V2_TURN1},
            {"role": "user", "content": make_user_prompt(premise, hypothesis)},
        ]

        raw = ""
        parsed: Optional[dict] = None
        error: Optional[str] = None
        usage: Optional[dict] = None
        # Responses API tool_choice shape:
        #   "auto" / "required" / "none" stay as strings
        #   {"type":"function","name":"X"} for name-forced (no nested "function")
        if self.config.model.tool_choice == "auto":
            tc: Any = "auto"
        else:
            tc = {"type": "function", "name": "CausalAnalysis"}
        try:
            r, dt = await self._chat_once(**self._base_kwargs(
                messages=messages,
                tools=TOOLS_ANALYSIS,
                tool_choice=tc,
                max_completion_tokens=self.config.model.max_completion_tokens_kg,
            ))
            usage = _extract_usage(r, dt)
            tc_item = _responses_get_tool_call(r, "CausalAnalysis")
            if tc_item:
                raw = tc_item["arguments"] or ""
                try:
                    parsed = json.loads(raw)
                except json.JSONDecodeError:
                    parsed = parse_analysis_from_output(raw)
            else:
                raw = _responses_get_text(r)
                parsed = parse_analysis_from_output(raw)
        except Exception as e:
            error = f"{type(e).__name__}: {e}"
            logger.warning("Turn 1 sample %d exhausted retries: %s", idx, error)

        valid = parsed is not None and validate_analysis(parsed)
        # If the call itself failed (e.g. proxy 503, exhausted retries) we must
        # NOT write a checkpoint — otherwise resume would skip this sample and
        # treat the failure as canonical.  Only persist real responses.
        if error is None:
            record = {"raw": raw, "parsed": parsed, "valid": valid}
            if usage is not None:
                record["usage"] = usage
            with open(target, "w") as f:
                json.dump(record, f, indent=2, ensure_ascii=False)
        await prog.tick(failed=not valid)

    async def _turn2_one(
        self, idx: int, premise: str, hypothesis: str,
        kg: Optional[dict], ans_dir: Path, prog: _Progress,
    ) -> None:
        target = ans_dir / f"sample_{idx}.txt"
        if target.exists():
            return

        if kg is not None:
            dot = analysis_to_dot(kg)
            tool_content = make_tool_result_v2(kg, dot)
            tc_id = f"call{idx:05d}"
            # Responses-API input shape: plain messages + function_call /
            # function_call_output items.  Unlike chat.completions, the prior
            # tool_call is NOT attached to an assistant message; it's a
            # separate item with type "function_call".
            messages = [
                {"role": "system", "content": SYSTEM_STRUCTURED_V2},
                {"role": "user", "content": make_user_prompt(premise, hypothesis)},
                {
                    "type": "function_call",
                    "call_id": tc_id,
                    "name": "CausalAnalysis",
                    "arguments": json.dumps(kg),
                },
                {
                    "type": "function_call_output",
                    "call_id": tc_id,
                    "output": tool_content,
                },
            ]
            tools: Optional[list] = TOOLS_ANALYSIS
        else:
            # Invalid Turn 1 → clean baseline_enhanced conversation (no tool noise).
            messages = [
                {"role": "system", "content": SYSTEM_BASELINE_ENHANCED},
                {"role": "user", "content": make_baseline_prompt(premise, hypothesis)},
            ]
            tools = None

        call_kwargs: dict = dict(
            messages=messages,
            max_completion_tokens=self.config.model.max_completion_tokens_answer,
        )
        if tools is not None:
            call_kwargs["tools"] = tools

        text = ""
        failed = False
        usage: Optional[dict] = None
        try:
            r, dt = await self._chat_once(**self._base_kwargs(**call_kwargs))
            usage = _extract_usage(r, dt)
            text = _responses_get_text(r)
        except Exception as e:
            failed = True
            logger.warning("Turn 2 sample %d exhausted retries: %s", idx, e)

        # Only checkpoint real responses.  Failed calls must not create files,
        # so resume can retry them rather than treating them as done.
        if not failed:
            with open(target, "w") as f:
                f.write(text)
            usage_target = ans_dir / f"sample_{idx}.usage.json"
            record = {"fallback": kg is None, "failed": failed}
            if usage is not None:
                record.update(usage)
            with open(usage_target, "w") as f:
                json.dump(record, f)
        await prog.tick(failed=failed)

    # ── baseline_enhanced: single turn ──────────────────────────────

    async def _run_baseline_enhanced(self, questions: list[str]) -> list[int]:
        parsed = [_split_question(q) for q in questions]
        ans_dir = self.out / "final_answers"
        ans_dir.mkdir(parents=True, exist_ok=True)

        n_cached = sum(
            1 for i in range(len(questions)) if (ans_dir / f"sample_{i}.txt").exists()
        )
        if n_cached:
            logger.info("Baseline checkpoint: %d/%d already complete",
                        n_cached, len(questions))

        prog = _Progress(len(questions) - n_cached, "Baseline")
        if prog.total > 0:
            await asyncio.gather(*[
                self._baseline_one(i, p, h, ans_dir, prog)
                for i, (p, h) in enumerate(parsed)
            ])

        # Same robustness as Turn 2: a sample that exhausted retries has no
        # file; extract_answer("") returns 0 (No) instead of crashing.
        predictions: list[int] = []
        missing = 0
        for i in range(len(questions)):
            path = ans_dir / f"sample_{i}.txt"
            if not path.exists():
                predictions.append(extract_answer(""))
                missing += 1
                continue
            predictions.append(extract_answer(path.read_text()))
        if missing:
            logger.warning("Baseline: %d/%d samples missing (answered as default 'No')",
                           missing, len(questions))
        return predictions

    async def _baseline_one(
        self, idx: int, premise: str, hypothesis: str,
        ans_dir: Path, prog: _Progress,
    ) -> None:
        target = ans_dir / f"sample_{idx}.txt"
        if target.exists():
            return
        messages = [
            {"role": "system", "content": SYSTEM_BASELINE_ENHANCED},
            {"role": "user", "content": make_baseline_prompt(premise, hypothesis)},
        ]
        text = ""
        failed = False
        usage: Optional[dict] = None
        try:
            r, dt = await self._chat_once(**self._base_kwargs(
                messages=messages,
                max_completion_tokens=self.config.model.max_completion_tokens_answer,
            ))
            usage = _extract_usage(r, dt)
            text = _responses_get_text(r)
        except Exception as e:
            failed = True
            logger.warning("Baseline sample %d exhausted retries: %s", idx, e)
        # Only checkpoint real responses — don't let transient failures
        # masquerade as completed samples on resume.
        if not failed:
            with open(target, "w") as f:
                f.write(text)
            usage_target = ans_dir / f"sample_{idx}.usage.json"
            record = {"failed": failed}
            if usage is not None:
                record.update(usage)
            with open(usage_target, "w") as f:
                json.dump(record, f)
        await prog.tick(failed=failed)
