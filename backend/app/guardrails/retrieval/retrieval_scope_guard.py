"""Validate retrieval scope and untrusted vector response metadata."""
import math
import re

from app.guardrails.input.input_validator import validate_text
from app.guardrails.exceptions import InputGuardrailViolation

OID = re.compile(r"[a-f0-9]{24}")
CHUNK = re.compile(r"[A-Za-z0-9_-]{1,100}")
MAX_RESULTS = 20
MAX_PASSAGE_CHARS = 16000


def valid_id(value):
    return isinstance(value, str) and OID.fullmatch(value) is not None


def validate_scope(value):
    if not valid_id(value):
        raise ValueError("A valid MongoDB ObjectId is required")
    return value


def validate_query(scope, text, limit, *, max_chars=4000, max_results=MAX_RESULTS):
    validate_scope(scope)
    if type(limit) is not int or not 1 <= limit <= max_results:
        raise ValueError("Invalid retrieval result limit")
    validate_text(text, max_chars=max_chars)


def valid_passage(text):
    try:
        validate_text(text, max_chars=MAX_PASSAGE_CHARS)
        return True
    except InputGuardrailViolation:
        return False


def filter_vector_results(result, scope, limit):
    """Discard malformed/foreign rows; reject ambiguous response structure."""
    if not isinstance(result, dict):
        return []
    columns = []
    for key in ("documents", "metadatas", "distances"):
        outer = result.get(key)
        if not isinstance(outer, list) or len(outer) != 1 or not isinstance(outer[0], list):
            return []
        columns.append(outer[0])
    if len({len(column) for column in columns}) != 1 or len(columns[0]) > limit:
        return []
    output, seen = [], set()
    for text, meta, distance in zip(*columns):
        if not isinstance(meta, dict) or meta.get("tenant_id") != scope:
            continue
        source, chunk = meta.get("source_id"), meta.get("chunk_id")
        if not valid_id(source) or not isinstance(chunk, str) or not CHUNK.fullmatch(chunk):
            continue
        if type(distance) not in (int, float) or not -1e-6 <= distance <= 2.000001:
            continue
        if not math.isfinite(distance) or not valid_passage(text):
            continue
        key = (source, chunk)
        if key in seen:
            continue
        seen.add(key)
        output.append({"source_id": source, "chunk_id": chunk,
                       "text": text, "distance": float(distance)})
    return output
