"""Typed provider interface; no provider owns authorization or persistence."""
from typing import Protocol

from app.inference.contracts import GenerationResult


class LanguageModelProvider(Protocol):
    def generate(self, prompt: str, *, max_new_tokens: int | None = None) -> GenerationResult:
        ...
