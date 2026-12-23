"""Version, stable content digest and supported prompt catalog."""
import hashlib

from app.prompts.prompt_loader import prompt_environment, render_prompt
from app.prompts.prompt_registry import PROMPTS, PromptRef


def available_prompts() -> dict[str, list[str]]:
    return {name: sorted(versions) for name, versions in PROMPTS.items()}


def prompt_digest(name: str, version: str) -> str:
    ref = PromptRef(name, version)
    source, _, _ = prompt_environment().loader.get_source(
        prompt_environment(), ref.filename,
    )
    return hashlib.sha256(source.encode("utf-8")).hexdigest()


__all__ = ["available_prompts", "prompt_digest", "render_prompt"]
