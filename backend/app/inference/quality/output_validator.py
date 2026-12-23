"""Strict structured JSON generation helpers (fail closed; no regex 'JSON repair')."""
import json
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from app.inference.contracts import InvalidModelOutput

T = TypeVar("T", bound=BaseModel)


def parse_json_response(text: str, schema: type[T]) -> T:
    candidate = text.strip()
    if candidate.startswith("```"):
        parts = candidate.splitlines()
        if len(parts) >= 3 and parts[-1].strip() == "```":
            candidate = "\n".join(parts[1:-1]).strip()
    try:
        value = json.loads(candidate)
    except (ValueError, TypeError) as exc:
        raise InvalidModelOutput("Model did not return valid JSON") from exc
    if not isinstance(value, dict):
        raise InvalidModelOutput("Model JSON must be an object")
    try:
        return schema.model_validate(value, strict=True)
    except ValidationError as exc:
        raise InvalidModelOutput("Model JSON does not match the required schema") from exc


def json_instruction(schema: type[BaseModel]) -> str:
    # Server-owned schema only, not arbitrary schema supplied by an API caller.
    return ("Return ONLY one valid JSON object, without code fences or commentary. "
            "The JSON must satisfy this schema: "
            + json.dumps(schema.model_json_schema(), separators=(",", ":"), ensure_ascii=True))
