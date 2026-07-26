from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class ModelConfig:
    model_id: str = "Qwen/Qwen3.5-27B"
    # Immutable Hugging Face revision used for both model and tokenizer.
    # Empty preserves the historical behavior for legacy runs.
    model_revision: str = ""
    tokenizer_revision: str = ""
    tensor_parallel_size: int = 2       # 2x A6000
    gpu_memory_utilization: float = 0.88
    max_model_len: int = 32768
    download_dir: str = "./hf_models/"
    enable_thinking: bool = True
    temperature: float = 0.6
    top_p: float = 0.95
    top_k: int = 0          # vllm default; Qwen3 thinking-mode recommends 20
    min_p: float = 0.0       # vllm default; Qwen3 thinking-mode recommends 0.0
    tokenizer_mode: str = "auto"  # "auto" (HF, Qwen/Gemma) or "mistral" (Magistral/Mistral)
    trust_remote_code: bool = False
    language_model_only: bool = False


@dataclass
class APIModelConfig:
    """Config for OpenAI-compatible HTTP API backends (proxy, Azure, OpenAI, etc.).

    Separate from ModelConfig because the two serving modes share almost no
    parameters: API side has no GPU/TP/thinking-flag concerns; vllm side has
    no concurrency/endpoint concerns.
    """
    model_id: str = "gpt-5.4-mini"
    base_url_env: str = "LLM_PROXY_BASE_URL"
    api_key_env: str = "LLM_PROXY_API_KEY"
    temperature: float = 0.6
    top_p: float = 0.95
    # GPT-5-class reasoning models use max_completion_tokens, not max_tokens.
    max_completion_tokens_kg: int = 8192
    max_completion_tokens_answer: int = 4096
    max_concurrency: int = 20
    max_retries: int = 4
    request_timeout_s: float = 120.0
    # Optional reasoning_effort override (None = provider default).
    # GPT-5 series accepts "minimal" | "low" | "medium" | "high".
    reasoning_effort: Optional[str] = None
    # Turn-1 tool_choice: "required" (name-forced, default) or "auto" (model decides).
    # "auto" tests whether strict tool_choice suppresses server-side reasoning.
    tool_choice: str = "required"


@dataclass
class ExperimentConfig:
    model: ModelConfig = field(default_factory=ModelConfig)
    dataset_name: str = "causal-nlp/corr2cause"
    dataset_path: str = ""  # if set, load from local CSV instead of HF Hub
    split: str = "test"
    # "baseline_two_turn" is an algorithm-aware no-tool baseline: free-form
    # causal/CPDAG analysis in Turn 1, final Yes/No in Turn 2.
    # "baseline_two_turn_free" is the generic two-turn control: free-text
    # reasoning in Turn 1, final Yes/No in Turn 2, with no explicit PC/CPDAG
    # scaffold.
    method: str = "structured_enhanced"
    constrained_decoding: bool = True   # regex-constrained KG generation
    output_dir: str = "./experiments/"
    name: str = ""
    max_tokens_kg: int = 16384
    max_tokens_answer: int = 16384
    max_samples: int = 0  # 0 means all samples
    label_filter: int = -1  # -1 means no filter, 0=No only, 1=Yes only
    # Turn-2 grounding probe: "none" (default) | "no_premise" (drop premise from
    # turn-2 user message) | "scrambled_cpdag" (randomize CPDAG before turn-2)
    probe_mode: str = "none"
    # Schema-field ablation: comma-separated field names to drop from CPDAG
    # tool result before turn-2. e.g. "non_adjacent,undirected".
    drop_fields: str = ""
    # E5 oracle-CPDAG upper bound: path to a JSON list of reference CausalAnalysis
    # dicts (one per instance, in dataset order). When probe_mode == "oracle_cpdag",
    # the emitted turn-1 graph is replaced with the oracle before turn-2.
    oracle_cpdag_path: str = ""
    # Baseline prompt variant: "enhanced" (default — SYSTEM_BASELINE_ENHANCED)
    # or "struct" (SYSTEM_STRUCTURED_V2 — for instruction-matched baseline,
    # see REVIEWER_REPORT.md W1).
    baseline_prompt_variant: str = "enhanced"
    # Clean --PC-prompt ablation: swap SYSTEM_STRUCTURED_V2 for a neutral
    # prompt and make_tool_result_v2 for a neutral Turn-2 template. Isolates
    # the PC-prompt contribution from Turn-2 vocabulary alignment (see
    # REVIEWER_REPORT.md W2).
    neutral_prompt: bool = False
    # Prompt-sensitivity ablation: use SYSTEM_STRUCTURED_V2_PARAPHRASE
    # instead of SYSTEM_STRUCTURED_V2 (same operational semantics, different
    # wording). Tests whether F1 depends on the exact phrasing of the PC
    # algorithm or on its reasoning content (REVIEWER_REPORT P1-13).
    paraphrase_prompt: bool = False
    # Checkpoint batch granularity. 0 = pipeline default (BATCH_SIZE=100).
    # Set smaller (e.g. 20) when you expect to pause/kill often: less work
    # is lost on kill at the cost of slightly lower GPU throughput.
    batch_size: int = 0
    # Sampling seed forwarded to vllm SamplingParams. Different seeds with
    # temperature>0 produce different samples; used for multi-seed variance
    # estimation. -1 means do not pin (vllm default).
    seed: int = -1

    def __post_init__(self):
        if not self.name:
            ts = datetime.now().strftime("%Y%m%d-%H%M")
            model_short = self.model.model_id.split("/")[-1].lower()
            self.name = f"{model_short}-{self.method}-{ts}"


@dataclass
class APIExperimentConfig:
    """Experiment config for API backend. Mirrors ExperimentConfig but drops
    vllm-specific fields (constrained_decoding, max_model_len) and uses
    APIModelConfig.
    """
    model: APIModelConfig = field(default_factory=APIModelConfig)
    dataset_name: str = "causal-nlp/corr2cause"
    dataset_path: str = ""
    split: str = "test"
    method: str = "structured_enhanced"  # baseline_enhanced or structured_enhanced
    output_dir: str = "./experiments/"
    name: str = ""
    max_samples: int = 0
    label_filter: int = -1

    def __post_init__(self):
        if not self.name:
            ts = datetime.now().strftime("%Y%m%d-%H%M")
            model_short = self.model.model_id.replace("/", "-").lower()
            self.name = f"{model_short}-{self.method}-api-{ts}"
