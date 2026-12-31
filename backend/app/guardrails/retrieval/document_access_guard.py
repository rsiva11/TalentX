"""Only live platform knowledge records may supply canonical evidence."""
import re

from bson import ObjectId

from app.guardrails.retrieval.retrieval_scope_guard import valid_id, valid_passage
from app.guardrails.input.input_validator import validate_text
from app.guardrails.exceptions import InputGuardrailViolation

_KB_CHUNK = re.compile(r"c[0-9]{3,6}")


def valid_hit(hit):
    return (isinstance(hit, dict) and valid_id(hit.get("source_id"))
            and isinstance(hit.get("chunk_id"), str)
            and _KB_CHUNK.fullmatch(hit["chunk_id"]) is not None
            and valid_passage(hit.get("text")))


def canonical_evidence(hit, document):
    if not isinstance(document, dict) or document.get("kind") != "platform_kb" or document.get("status") != "ready":
        return None
    identifier = document.get("_id")
    if not isinstance(identifier, ObjectId) or str(identifier) != hit["source_id"]:
        return None
    title = document.get("title")
    try:
        validate_text(title, max_chars=160)
    except InputGuardrailViolation:
        return None
    index = int(hit["chunk_id"][1:])
    if hit["chunk_id"] != f"c{index:03d}":
        return None
    passages = document.get("passages")
    if not isinstance(passages, list) or not 0 <= index < len(passages):
        return None
    text = passages[index]
    if not valid_passage(text) or text != hit["text"]:
        return None
    return {"document_id": str(identifier), "title": title, "text": text}
