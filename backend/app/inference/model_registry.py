"""Immutable, allowlisted model metadata loaded from backend/configs/models.yaml."""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]

APPROVED_GGUF = {
    "smollm": (
        "HuggingFaceTB/SmolLM2-1.7B-Instruct-GGUF",
        "smollm2-1.7b-instruct-q4_k_m.gguf",
    ),
    "phi": (
        "tensorblock/Phi-3.5-mini-instruct-GGUF",
        "Phi-3.5-mini-instruct-Q4_K_M.gguf",
    ),
}
EXPECTED = {
    "smollm": ("HuggingFaceTB/SmolLM2-1.7B-Instruct", "causal_lm"),
    "phi": ("microsoft/Phi-3.5-mini-instruct", "causal_lm"),
    "whisper": ("base", "speech_to_text"),
    "piper": ("en_US-lessac-medium", "text_to_speech"),
    "bge": ("BAAI/bge-small-en-v1.5", "embedding"),
}


@dataclass(frozen=True)
class ModelSpec:
    key: str
    model_id: str
    kind: str
    tier: str = ""
    max_input_tokens: int = 2048
    max_new_tokens: int = 256
    dimensions: int = 0
    gguf_repo: str = ""
    gguf_filename: str = ""


@lru_cache(maxsize=1)
def model_registry() -> dict[str, ModelSpec]:
    data = yaml.safe_load((ROOT / "configs" / "models.yaml").read_text(encoding="utf-8"))
    models = data["models"]
    if set(models) != set(EXPECTED):
        raise ValueError("Model registry must list only approved local models")
    registry = {}
    for key, info in models.items():
        model_id, kind = EXPECTED[key]
        if info["id"] != model_id or info["kind"] != kind:
            raise ValueError(f"Unapproved model configuration for {key}")
        gguf = APPROVED_GGUF.get(key, ("", ""))
        if (info.get("gguf_repo", ""), info.get("gguf_filename", "")) != gguf:
            raise ValueError(f"Unapproved quantized checkpoint for {key}")
        registry[key] = ModelSpec(
            key=key, model_id=model_id, kind=kind, tier=info.get("tier", ""),
            max_input_tokens=int(info.get("max_input_tokens", 2048)),
            max_new_tokens=int(info.get("max_new_tokens", 256)),
            dimensions=int(info.get("dimensions", 0)),
            gguf_repo=gguf[0], gguf_filename=gguf[1],
        )
    if registry["bge"].dimensions != 384:
        raise ValueError("BGE embedding dimension must be 384")
    if any(item.max_input_tokens <= 0 or item.max_new_tokens <= 0 for item in registry.values()):
        raise ValueError("Invalid model token limits")
    return registry
