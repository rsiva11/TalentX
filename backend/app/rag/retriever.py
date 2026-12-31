"""Search only the platform KB and re-check live Mongo passage identity."""
from bson import ObjectId
from app.observability.guardrail_metrics import SecurityEvent, record_security_event

from app.guardrails.input.prompt_injection_guard import inspect_untrusted_text
from app.guardrails.retrieval.document_injection_guard import safe_evidence
from app.guardrails.retrieval.citation_guard import MAX_EVIDENCE, bounded_evidence
from app.guardrails.retrieval.document_access_guard import canonical_evidence, valid_hit
from app.guardrails.retrieval.retrieval_scope_guard import validate_query
from app.rag.ingestion import PLATFORM_KB_SCOPE
from app.security.pii_protection import contains_pii, redact_text


async def retrieve_knowledge(repo, vectors, question: str, *, limit: int = 5):
    validate_query(PLATFORM_KB_SCOPE, question, limit, max_chars=1000, max_results=MAX_EVIDENCE)
    inspect_untrusted_text(question)
    hits = await vectors.query(PLATFORM_KB_SCOPE, redact_text(question), limit=limit)
    if not isinstance(hits, list) or len(hits) > limit:
        record_security_event(SecurityEvent.RETRIEVAL_EXCLUDED)
        return []
    valid = [hit for hit in hits if valid_hit(hit)]
    if len(valid) != len(hits):
        record_security_event(SecurityEvent.RETRIEVAL_EXCLUDED)
    if not valid:
        return []
    ids = list({ObjectId(hit["source_id"]) for hit in valid})
    ready = {str(d["_id"]): d for d in await repo.ready_many(ids)
             if isinstance(d, dict) and isinstance(d.get("_id"), ObjectId)}
    evidence, seen = [], set()
    for hit in valid:
        key = (hit["source_id"], hit["chunk_id"])
        if key in seen:
            continue
        item = canonical_evidence(hit, ready.get(hit["source_id"]))
        if (item is not None and safe_evidence(item)
                and not contains_pii(item["title"]) and not contains_pii(item["text"])):
            seen.add(key)
            evidence.append(item)
        else:
            record_security_event(SecurityEvent.RETRIEVAL_EXCLUDED)
    return bounded_evidence(evidence)
