from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class ModelConfig:
    model_id: str = "Qwen/Qwen3.5-27B"
    tensor_parallel_size: int = 2       # 2x A6000
    gpu_memory_utilization: float = 0.88
    max_model_len: int = 32768
    download_dir: str = "./hf_models/"
    enable_thinking: bool = True
    temperature: float = 0.6
    top_p: float = 0.95
    tokenizer_mode: str = "auto"  # "auto" (HF, Qwen/Gemma) or "mistral" (Magistral/Mistral)


@dataclass
class ExperimentConfig:
    model: ModelConfig = field(default_factory=ModelConfig)
    dataset_name: str = "causal-nlp/corr2cause"
    dataset_path: str = ""  # if set, load from local CSV instead of HF Hub
    split: str = "test"
    method: str = "structured_enhanced"  # "baseline", "baseline_enhanced", "structured", or "structured_enhanced"
    constrained_decoding: bool = True   # regex-constrained KG generation
    output_dir: str = "./experiments/"
    name: str = ""
    max_tokens_kg: int = 16384
    max_tokens_answer: int = 16384
    max_samples: int = 0  # 0 means all samples
    label_filter: int = -1  # -1 means no filter, 0=No only, 1=Yes only

    def __post_init__(self):
        if not self.name:
            ts = datetime.now().strftime("%Y%m%d-%H%M")
            model_short = self.model.model_id.split("/")[-1].lower()
            self.name = f"{model_short}-{self.method}-{ts}"
