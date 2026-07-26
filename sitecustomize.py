"""Runtime compatibility hooks for cluster images.

Python imports ``sitecustomize`` automatically when it is importable on
``PYTHONPATH``.  The petko Ray image has vLLM 0.9.1, which can be paired with a
newer Transformers runtime env for Qwen3.5 support.  Newer Transformers already
defines the ``aimv2`` config that vLLM 0.9.1 tries to register at import time,
including in vLLM's model-inspection subprocess.  Make that one registration
idempotent.
"""

try:
    from transformers.models.auto.configuration_auto import AutoConfig
except Exception:
    AutoConfig = None

if AutoConfig is not None:
    _register = AutoConfig.register
    if not getattr(_register, "_structured_thinking_safe_register", False):

        def _safe_register(model_type, config, exist_ok=False):
            if model_type == "aimv2":
                exist_ok = True
            return _register(model_type, config, exist_ok=exist_ok)

        _safe_register._structured_thinking_safe_register = True
        AutoConfig.register = _safe_register

try:
    from transformers import PreTrainedTokenizerBase
except Exception:
    PreTrainedTokenizerBase = None

if (
    PreTrainedTokenizerBase is not None
    and not hasattr(PreTrainedTokenizerBase, "all_special_tokens_extended")
):

    @property
    def _all_special_tokens_extended(self):
        return self.all_special_tokens

    PreTrainedTokenizerBase.all_special_tokens_extended = _all_special_tokens_extended
