"""Strict structured JSON generation helpers (fail closed; no regex 'JSON repair')."""
import json
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from app.inference.contracts import InvalidModelOutput
from app.guardrails.output.schema_guard import unique_object, reject_constant, validate_json_tree
from app.guardrails.output.text_guard import sanitize_generated_text

T = TypeVar("T", bound=BaseModel)


def parse_json_response(text: str, schema: type[T]) -> T:
    candidate = sanitize_generated_text(text)
    if candidate.startswith("```"):
        parts = candidate.splitlines()
        if (len(parts) >= 3 and parts[0].strip().lower() in {"```", "```json"}
                and parts[-1].strip() == "```"):
            candidate = "\n".join(parts[1:-1]).strip()
    try:
        value = json.loads(candidate, object_pairs_hook=unique_object, parse_constant=reject_constant)
    except InvalidModelOutput:
        raise
    except (ValueError, TypeError, RecursionError):
        raise InvalidModelOutput("Model did not return valid JSON") from None
    if not isinstance(value, dict):
        raise InvalidModelOutput("Model JSON must be an object")
    validate_json_tree(value)
    try:
        result = schema.model_validate(value, strict=True)
    except ValidationError:
        raise InvalidModelOutput("Model JSON does not match the required schema") from None
    validate_json_tree(result.model_dump(mode="json"))
    return result


def json_instruction(schema: type[BaseModel]) -> str:
    # Server-owned schema only, not arbitrary schema supplied by an API caller.
    return ("Return ONLY one valid JSON object, without code fences or commentary. "
            "The JSON must satisfy this schema: "
            + json.dumps(schema.model_json_schema(), separators=(",", ":"), ensure_ascii=True))
