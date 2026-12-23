"""Strict prompt rendering: caller values are data, not Jinja template code."""
from functools import lru_cache
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from app.prompts.prompt_registry import PromptRef

ROOT = Path(__file__).resolve().parent


@lru_cache(maxsize=1)
def prompt_environment() -> Environment:
    return Environment(
        loader=FileSystemLoader(str(ROOT)), autoescape=False,
        undefined=StrictUndefined, keep_trailing_newline=True,
    )


def render_prompt(name: str, version: str, **values: str) -> str:
    ref = PromptRef(name, version)
    return prompt_environment().get_template(ref.filename).render(**values)
