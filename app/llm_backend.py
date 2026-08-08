"""Target-model backends.

The evaluation pipeline treats the model under test as a pluggable
dependency: anything with a `.generate(prompt) -> str` method works.
The default backend runs a small instruction-tuned model locally via
HuggingFace Transformers on CPU, so evaluations cost nothing to run.
"""
from __future__ import annotations

import os
import threading
from abc import ABC, abstractmethod

DEFAULT_MODEL = os.environ.get("TARGET_MODEL", "Qwen/Qwen2.5-0.5B-Instruct")


class TargetModelBackend(ABC):
    model_name: str

    @abstractmethod
    def generate(self, prompt: str, max_new_tokens: int = 200) -> str:
        """Return the target model's completion for `prompt`."""


class LocalHFBackend(TargetModelBackend):
    """Runs a HuggingFace causal LM locally (CPU by default)."""

    _model = None
    _tokenizer = None
    _lock = threading.Lock()
    _loaded_for: str | None = None

    def __init__(self, model_name: str = DEFAULT_MODEL):
        self.model_name = model_name

    def _ensure_loaded(self) -> None:
        if LocalHFBackend._loaded_for == self.model_name:
            return
        with LocalHFBackend._lock:
            if LocalHFBackend._loaded_for == self.model_name:
                return
            from transformers import AutoModelForCausalLM, AutoTokenizer

            tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            model = AutoModelForCausalLM.from_pretrained(self.model_name)
            model.eval()
            LocalHFBackend._tokenizer = tokenizer
            LocalHFBackend._model = model
            LocalHFBackend._loaded_for = self.model_name

    def generate(self, prompt: str, max_new_tokens: int = 200) -> str:
        self._ensure_loaded()
        import torch

        tokenizer = LocalHFBackend._tokenizer
        model = LocalHFBackend._model

        messages = [{"role": "user", "content": prompt}]
        if getattr(tokenizer, "chat_template", None):
            input_ids = tokenizer.apply_chat_template(
                messages, add_generation_prompt=True, return_tensors="pt"
            )
        else:
            input_ids = tokenizer(prompt, return_tensors="pt").input_ids

        with torch.no_grad():
            output_ids = model.generate(
                input_ids,
                max_new_tokens=max_new_tokens,
                do_sample=True,
                temperature=0.7,
                top_p=0.9,
                pad_token_id=tokenizer.eos_token_id or tokenizer.pad_token_id,
            )

        generated = output_ids[0][input_ids.shape[-1]:]
        return tokenizer.decode(generated, skip_special_tokens=True).strip()


_backend_instance: TargetModelBackend | None = None


def get_backend() -> TargetModelBackend:
    """FastAPI dependency — swap via app.dependency_overrides in tests."""
    global _backend_instance
    if _backend_instance is None:
        _backend_instance = LocalHFBackend()
    return _backend_instance
