"""CLI entry point for structured causal reasoning experiments.

Two backends:

  vllm (default) — local GPU inference with regex-constrained decoding.
    Example:
        python run.py --backend vllm --model Qwen/Qwen3.5-27B --method structured_enhanced

  api — OpenAI-compatible HTTP endpoint (proxy, OpenAI, Azure, etc.).
        Reads credentials from .env (LLM_PROXY_BASE_URL / LLM_PROXY_API_KEY).
    Example:
        python run.py --backend api --model gpt-5.4-mini --method structured_enhanced

Evaluate only (any backend):
    python run.py --evaluate-only ./experiments/<dir>
"""

import argparse
import logging
import os
from pathlib import Path


def _load_dotenv() -> None:
    """Minimal .env loader (no python-dotenv dependency)."""
    env_path = Path(__file__).resolve().parent / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())


def _run_vllm(args) -> str:
    from src.config import ExperimentConfig, ModelConfig
    from src.pipeline import Pipeline

    model_cfg = ModelConfig(
        model_id=args.model,
        model_revision=args.model_revision,
        tokenizer_revision=args.tokenizer_revision or args.model_revision,
        tensor_parallel_size=args.tp,
        gpu_memory_utilization=args.gpu_util,
        max_model_len=args.max_model_len,
        download_dir=args.download_dir,
        temperature=args.temperature,
        top_p=args.top_p,
        top_k=args.top_k,
        min_p=args.min_p,
        enable_thinking=not args.no_thinking,
        tokenizer_mode=args.tokenizer_mode,
        trust_remote_code=args.trust_remote_code,
        language_model_only=args.language_model_only,
    )
    config = ExperimentConfig(
        model=model_cfg,
        dataset_name=args.dataset,
        dataset_path=args.dataset_path,
        method=args.method,
        constrained_decoding=not args.no_constrained,
        split=args.split,
        output_dir=args.output_dir,
        name=args.name,
        max_samples=args.max_samples,
        label_filter=args.label_filter,
        max_tokens_kg=args.max_tokens_kg,
        max_tokens_answer=args.max_tokens_answer,
        probe_mode=args.probe_mode,
        drop_fields=args.drop_fields,
        oracle_cpdag_path=args.oracle_cpdag_path,
        baseline_prompt_variant=args.baseline_prompt_variant,
        neutral_prompt=args.neutral_prompt,
        paraphrase_prompt=args.paraphrase_prompt,
        batch_size=args.batch_size,
        seed=args.seed,
    )
    pipeline = Pipeline(config)
    pipeline.run()
    return str(pipeline.out)


def _run_api(args) -> str:
    from src.config import APIExperimentConfig, APIModelConfig
    from src.pipeline_api import PipelineAPI

    if args.method not in ("baseline_enhanced", "structured_enhanced"):
        raise SystemExit(
            f"--backend api only supports 'baseline_enhanced' or "
            f"'structured_enhanced'; got --method={args.method}"
        )

    model_cfg = APIModelConfig(
        model_id=args.model,
        base_url_env=args.api_base_url_env,
        api_key_env=args.api_key_env,
        temperature=args.temperature,
        max_completion_tokens_kg=args.max_tokens_kg,
        max_completion_tokens_answer=args.max_tokens_answer,
        max_concurrency=args.max_concurrency,
        request_timeout_s=args.request_timeout,
        reasoning_effort=args.reasoning_effort,
        tool_choice=args.tool_choice,
    )
    config = APIExperimentConfig(
        model=model_cfg,
        dataset_name=args.dataset,
        dataset_path=args.dataset_path,
        method=args.method,
        split=args.split,
        output_dir=args.output_dir,
        name=args.name,
        max_samples=args.max_samples,
        label_filter=args.label_filter,
    )
    pipeline = PipelineAPI(config)
    pipeline.run()
    return str(pipeline.out)


def main():
    parser = argparse.ArgumentParser(
        description="Structured Thinking: Causal Inference with KG-Augmented LLMs",
    )

    # ── Backend selector ─────────────────────────────────────
    parser.add_argument(
        "--backend", choices=["vllm", "api"], default="vllm",
        help="Inference backend: local vllm (default) or OpenAI-compatible HTTP API",
    )

    # ── Shared ──────────────────────────────────────────────
    parser.add_argument("--model", default="Qwen/Qwen3.5-27B",
                        help="vllm backend: HF model id. api backend: API model name (e.g. gpt-5.4-mini).")
    parser.add_argument(
        "--model-revision",
        default="",
        help="[vllm] Immutable Hugging Face model revision/commit.",
    )
    parser.add_argument(
        "--tokenizer-revision",
        default="",
        help="[vllm] Immutable tokenizer revision; defaults to --model-revision.",
    )
    parser.add_argument("--temperature", type=float, default=0.6)
    parser.add_argument("--top-p", type=float, default=0.95,
                        help="vllm top_p (Qwen3 thinking-mode default 0.95)")
    parser.add_argument("--top-k", type=int, default=0,
                        help="vllm top_k. 0 = vllm default. Qwen3 thinking-mode recommends 20.")
    parser.add_argument("--min-p", type=float, default=0.0,
                        help="vllm min_p (Qwen3 thinking-mode recommends 0.0)")
    parser.add_argument(
        "--method",
        choices=["baseline", "baseline_enhanced", "baseline_two_turn",
                 "baseline_two_turn_free",
                 "structured", "structured_enhanced",
                 "baseline_cladder", "structured_cladder"],
        default="structured_enhanced",
    )
    parser.add_argument("--name", default="", help="Experiment name (auto-generated if empty)")
    parser.add_argument("--dataset", default="causal-nlp/corr2cause",
                        help="HuggingFace dataset name")
    parser.add_argument("--dataset-path", default="",
                        help="Local CSV path (overrides --dataset)")
    parser.add_argument("--split", default="test", choices=["test", "validation"])
    parser.add_argument("--output-dir", default="./experiments/")
    parser.add_argument("--max-samples", type=int, default=0,
                        help="Max samples to process (0=all)")
    parser.add_argument("--label-filter", type=int, default=-1, choices=[-1, 0, 1],
                        help="Filter by label: -1=all, 0=No only, 1=Yes only")
    parser.add_argument("--max-tokens-kg", type=int, default=16384,
                        help="Max tokens for KG/analysis generation (first turn)")
    parser.add_argument("--max-tokens-answer", type=int, default=16384,
                        help="Max tokens for final answer (second turn)")
    parser.add_argument("--batch-size", type=int, default=0,
                        help="Checkpoint/batch size. 0 = default (100). Smaller "
                             "= less work lost on mid-run kill, slightly lower "
                             "throughput. Atomic per-sample writes make resume "
                             "safe at any granularity.")
    parser.add_argument("--seed", type=int, default=-1,
                        help="Sampling seed forwarded to vllm SamplingParams. "
                             "-1 = unspecified. Use with the same --name pattern "
                             "but different seed values for multi-seed runs.")

    # ── vllm-only ────────────────────────────────────────────
    parser.add_argument("--tp", type=int, default=2,
                        help="[vllm] Tensor parallel size")
    parser.add_argument("--max-model-len", type=int, default=32768,
                        help="[vllm] Model context window")
    parser.add_argument("--gpu-util", type=float, default=0.88,
                        help="[vllm] GPU memory utilization")
    parser.add_argument("--download-dir", default="./hf_models/",
                        help="[vllm] Directory for model weight downloads")
    parser.add_argument("--no-thinking", action="store_true",
                        help="[vllm] Disable thinking mode (Qwen enable_thinking=False)")
    parser.add_argument("--tokenizer-mode", default="auto",
                        choices=["auto", "mistral"],
                        help="[vllm] Tokenizer backend")
    parser.add_argument("--trust-remote-code", action="store_true",
                        help="[vllm] Trust model code from the HF repository. "
                             "Needed for model architectures not yet supported "
                             "by the installed Transformers release.")
    parser.add_argument("--language-model-only", action="store_true",
                        help="[vllm] Load only the language-model component for "
                             "multimodal checkpoints when supported by the "
                             "installed vLLM version.")
    parser.add_argument("--no-constrained", action="store_true",
                        help="[vllm] Disable regex-constrained KG decoding")
    parser.add_argument("--probe-mode", default="none",
                        choices=["none", "no_premise", "scrambled_cpdag",
                                 "scrambled_skeleton_only",
                                 "scrambled_vstruct_only",
                                 "scrambled_directed_only",
                                 "oracle_cpdag"],
                        help="[vllm] Turn-2 ablation: 'no_premise' drops premise "
                             "from turn-2 user msg; 'scrambled_cpdag' randomizes "
                             "the full CPDAG before turn-2 to test grounding; "
                             "'scrambled_{skeleton,vstruct,directed}_only' "
                             "randomises only that component (partial-scramble, "
                             "REVIEWER_REPORT P1-10); 'oracle_cpdag' replaces the "
                             "turn-1 graph with the reference CPDAG (E5 upper bound, "
                             "needs --oracle-cpdag-path).")
    parser.add_argument("--oracle-cpdag-path", default="",
                        help="[vllm] Path to JSON list of oracle CausalAnalysis "
                             "dicts (one per instance) for --probe-mode oracle_cpdag.")
    parser.add_argument("--drop-fields", default="",
                        help="[vllm] Comma-separated CPDAG fields to drop from "
                             "turn-2 tool result (e.g. 'non_adjacent,undirected'). "
                             "Schema ablation.")
    parser.add_argument("--baseline-prompt-variant", default="enhanced",
                        choices=["enhanced", "struct"],
                        help="[vllm] Baseline Turn-1 system prompt: 'enhanced' "
                             "(default, SYSTEM_BASELINE_ENHANCED) vs 'struct' "
                             "(SYSTEM_STRUCTURED_V2, for instruction-matched "
                             "baseline, REVIEWER_REPORT P0-1). Only effective "
                             "with --method baseline_enhanced.")
    parser.add_argument("--neutral-prompt", action="store_true",
                        help="[vllm] Replace SYSTEM_STRUCTURED_V2 + "
                             "make_tool_result_v2 with their neutral (PC-free) "
                             "counterparts. Used for the clean --PC-prompt "
                             "ablation (REVIEWER_REPORT P0-3). Only effective "
                             "with --method structured_enhanced.")
    parser.add_argument("--paraphrase-prompt", action="store_true",
                        help="[vllm] Use SYSTEM_STRUCTURED_V2_PARAPHRASE (same "
                             "operational semantics, different wording). "
                             "Prompt-sensitivity ablation (REVIEWER_REPORT "
                             "P1-13). Only effective with --method "
                             "structured_enhanced.")

    # ── api-only ─────────────────────────────────────────────
    parser.add_argument("--api-base-url-env", default="LLM_PROXY_BASE_URL",
                        help="[api] Env var name for base URL (default: LLM_PROXY_BASE_URL)")
    parser.add_argument("--api-key-env", default="LLM_PROXY_API_KEY",
                        help="[api] Env var name for API key (default: LLM_PROXY_API_KEY)")
    parser.add_argument("--request-timeout", type=float, default=120.0,
                        help="[api] Per-request timeout in seconds. Raise for "
                             "reasoning_effort=high on larger graphs (n>=7).")
    parser.add_argument("--max-concurrency", type=int, default=20,
                        help="[api] Max concurrent HTTP requests")
    parser.add_argument("--reasoning-effort", default=None,
                        choices=["minimal", "low", "medium", "high"],
                        help="[api] GPT-5 reasoning_effort (omit for server default)")
    parser.add_argument("--tool-choice", default="required",
                        choices=["required", "auto"],
                        help="[api] Turn-1 tool_choice: 'required' (name-forced CausalAnalysis) "
                             "or 'auto' (model decides). 'auto' tests whether strict "
                             "tool_choice suppresses server-side reasoning.")

    # ── Evaluate only ────────────────────────────────────────
    parser.add_argument(
        "--evaluate-only", type=str, default=None,
        help="Path to experiment dir — skip inference, just evaluate",
    )
    parser.add_argument("-v", "--verbose", action="store_true")

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
    )

    if args.evaluate_only:
        from src.evaluate import evaluate_experiment
        evaluate_experiment(args.evaluate_only)
        return

    if args.backend == "api":
        _load_dotenv()
        out = _run_api(args)
    else:
        out = _run_vllm(args)

    from src.evaluate import evaluate_experiment
    evaluate_experiment(out)


if __name__ == "__main__":
    main()
