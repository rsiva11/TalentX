"""Bound structured output and reject ambiguous JSON before schema validation."""
import math

from app.guardrails.output.text_guard import MAX_FIELD_BYTES, validate_output_text
from app.inference.contracts import InvalidModelOutput

MAX_DEPTH = 16
MAX_NODES = 12000


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InvalidModelOutput("Model JSON contains duplicate fields")
        result[key] = value
    return result


def reject_constant(_):
    raise InvalidModelOutput("Model JSON contains a non-finite number")


def validate_json_tree(value):
    stack = [(value, 0)]
    nodes = 0
    while stack:
        item, depth = stack.pop()
        nodes += 1
        if depth > MAX_DEPTH or nodes > MAX_NODES:
            raise InvalidModelOutput("Model JSON exceeds structure limits")
        if isinstance(item, dict):
            if len(item) > MAX_NODES:
                raise InvalidModelOutput("Model JSON exceeds structure limits")
            for key, child in item.items():
                validate_output_text(key, max_bytes=256)
                stack.append((child, depth + 1))
        elif isinstance(item, list):
            if len(item) > MAX_NODES:
                raise InvalidModelOutput("Model JSON exceeds structure limits")
            stack.extend((child, depth + 1) for child in item)
        elif isinstance(item, str):
            validate_output_text(item, max_bytes=MAX_FIELD_BYTES, allow_blank=True)
        elif type(item) is float:
            if not math.isfinite(item):
                raise InvalidModelOutput("Model JSON contains a non-finite number")
        elif type(item) is int:
            if item.bit_length() > 128:
                raise InvalidModelOutput("Model JSON number exceeds limit")
        elif item is not None and type(item) is not bool:
            raise InvalidModelOutput("Model JSON contains an invalid value")
