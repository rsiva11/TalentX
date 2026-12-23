"""Deterministic lightweight/complex routing based on task, not applicant identity."""
from functools import lru_cache
from pathlib import Path

import yaml

from app.inference.contracts import Complexity
from app.inference.model_registry import ROOT, model_registry


@lru_cache(maxsize=1)
def routing_config() -> dict:
    data = yaml.safe_load((ROOT / "configs" / "inference.yaml").read_text(encoding="utf-8"))
    if data["lightweight_model"] != "smollm" or data["complex_model"] != "phi":
        raise ValueError("Only allowlisted text models may be routed")
    if not 10 <= data["complex_request_min_chars"] <= 20000:
        raise ValueError("Invalid complexity threshold")
    if not isinstance(data["complex_keywords"], list) or not all(
        isinstance(item, str) and 1 <= len(item) <= 80 for item in data["complex_keywords"]
    ):
        raise ValueError("Invalid routing rules")
    return data


class ModelRouter:
    def select(self, prompt: str, *, complexity: Complexity | None = None) -> str:
        if not prompt.strip():
            raise ValueError("Prompt cannot be empty")
        config = routing_config()
        if complexity is None:
            complex_prompt = len(prompt) >= config["complex_request_min_chars"]
            lowered = prompt.casefold()
            complex_prompt |= any(word.casefold() in lowered for word in config["complex_keywords"])
            complexity = Complexity.COMPLEX if complex_prompt else Complexity.LIGHTWEIGHT
        choice = config["complex_model"] if complexity == Complexity.COMPLEX else config["lightweight_model"]
        if model_registry()[choice].kind != "causal_lm":
            raise ValueError("Router selected an unsupported model")
        return choice
