"""Typed inference contracts; output is advisory, never an automated hiring verdict."""
from dataclasses import dataclass
from enum import StrEnum


class Complexity(StrEnum):
    LIGHTWEIGHT = "lightweight"
    COMPLEX = "complex"


@dataclass(frozen=True)
class GenerationResult:
    text: str
    model_key: str
    model_id: str
    prompt_tokens: int
    completion_tokens: int
    latency_seconds: float
    attempts: int
    used_fallback: bool = False


class InferenceUnavailable(RuntimeError):
    """Local inference cannot be safely completed."""


class InvalidModelOutput(ValueError):
    """Generated output violates the requested JSON contract."""
