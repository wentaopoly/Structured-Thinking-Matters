"""CLI entry point for structured causal reasoning experiments.

Usage:
    # Structured reasoning (single conversation with KG tool call)
    python run.py --model Qwen/Qwen3.5-27B --method structured

    # Baseline (direct prompting)
    python run.py --model Qwen/Qwen3.5-27B --method baseline

    # Evaluate existing experiment
    python run.py --evaluate-only ./experiments/qwen3.5-27b-structured-20260404-1200

    # Custom settings
    python run.py --model Qwen/Qwen3.5-27B --method structured \\
        --tp 2 --max-model-len 16384 --name my-experiment
"""

import argparse
import logging

from src.config import ExperimentConfig, ModelConfig
from src.evaluate import evaluate_experiment
from src.pipeline import Pipeline


def main():
    parser = argparse.ArgumentParser(
        description="Structured Thinking: Causal Inference with KG-Augmented LLMs",
    )

    # Model
    parser.add_argument("--model", default="Qwen/Qwen3.5-27B", help="HuggingFace model ID")
    parser.add_argument("--tp", type=int, default=2, help="Tensor parallel size (2 for dual A6000)")
    parser.add_argument("--max-model-len", type=int, default=32768)
    parser.add_argument("--gpu-util", type=float, default=0.88, help="GPU memory utilization")
    parser.add_argument("--temperature", type=float, default=0.6)
    parser.add_argument("--no-thinking", action="store_true", help="Disable thinking mode")
    parser.add_argument("--tokenizer-mode", default="auto", choices=["auto", "mistral"],
                        help="Tokenizer backend: 'auto' (HF, Qwen/Gemma) or 'mistral' (Magistral)")

    # Experiment
    parser.add_argument(
        "--method",
        choices=["baseline", "baseline_enhanced", "structured", "structured_enhanced"],
        default="structured_enhanced",
    )
    parser.add_argument("--no-constrained", action="store_true", help="Disable regex-constrained KG decoding")
    parser.add_argument("--name", default="", help="Experiment name (auto-generated if empty)")
    parser.add_argument("--dataset", default="causal-nlp/corr2cause", help="HuggingFace dataset name")
    parser.add_argument("--dataset-path", default="", help="Local CSV path (overrides --dataset)")
    parser.add_argument("--split", default="test", choices=["test", "validation"])
    parser.add_argument("--output-dir", default="./experiments/")
    parser.add_argument("--max-samples", type=int, default=0, help="Max samples to process (0=all)")
    parser.add_argument("--label-filter", type=int, default=-1, choices=[-1, 0, 1],
                        help="Filter by label: -1=all, 0=No only, 1=Yes only")
    parser.add_argument("--max-tokens-kg", type=int, default=16384,
                        help="Max tokens for KG/analysis generation (first turn)")
    parser.add_argument("--max-tokens-answer", type=int, default=16384,
                        help="Max tokens for final answer (second turn)")

    # Evaluate only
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
        evaluate_experiment(args.evaluate_only)
        return

    model_cfg = ModelConfig(
        model_id=args.model,
        tensor_parallel_size=args.tp,
        gpu_memory_utilization=args.gpu_util,
        max_model_len=args.max_model_len,
        temperature=args.temperature,
        enable_thinking=not args.no_thinking,
        tokenizer_mode=args.tokenizer_mode,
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
    )

    pipeline = Pipeline(config)
    pipeline.run()
    evaluate_experiment(str(pipeline.out))


if __name__ == "__main__":
    main()
