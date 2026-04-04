from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class ModelConfig:
    model_id: str = "Qwen/Qwen3.5-27B"
    tensor_parallel_size: int = 2       # 2x A6000
    gpu_memory_utilization: float = 0.88
    max_model_len: int = 16384
    download_dir: str = "./hf_models/"
    enable_thinking: bool = True
    temperature: float = 0.6
    top_p: float = 0.95


@dataclass
class ExperimentConfig:
    model: ModelConfig = field(default_factory=ModelConfig)
    dataset_name: str = "causal-nlp/corr2cause"
    split: str = "test"
    method: str = "structured"          # "structured" or "baseline"
    constrained_decoding: bool = True   # regex-constrained KG generation
    output_dir: str = "./experiments/"
    name: str = ""
    max_tokens_kg: int = 4096
    max_tokens_answer: int = 2048

    def __post_init__(self):
        if not self.name:
            ts = datetime.now().strftime("%Y%m%d-%H%M")
            model_short = self.model.model_id.split("/")[-1].lower()
            self.name = f"{model_short}-{self.method}-{ts}"
