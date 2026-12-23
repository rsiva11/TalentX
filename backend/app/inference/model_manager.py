"""Shared in-process inference resources, loaded only when requested."""
from functools import lru_cache

from app.core.config import get_settings
from app.inference.execution_policy import ExecutionPolicy
from app.inference.model_loader import ModelLoader


class ModelManager:
    def __init__(self, settings):
        self.settings = settings
        self.loader = ModelLoader(settings)
        self.policy = ExecutionPolicy(
            # A single quantized CPU model can handle one generation at a time.
            max_concurrency=(
                1 if settings.inference_runtime in ("gguf", "ollama")
                else settings.inference_max_concurrency
            ),
            timeout_seconds=settings.inference_timeout_seconds,
        )


@lru_cache(maxsize=1)
def get_model_manager() -> ModelManager:
    return ModelManager(get_settings())
