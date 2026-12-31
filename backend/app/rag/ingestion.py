"""Index immutable derived chunks; Mongo controls their visibility."""
import asyncio
from app.core.config import get_settings
from app.guardrails.input.prompt_injection_guard import inspect_untrusted_text
from app.guardrails.input.pii_input_guard import require_minimized_text
from app.rag.chunking import chunks

PLATFORM_KB_SCOPE = "000000000000000000000080"

async def ingest_knowledge(repo, vectors, actor_id, title: str, content: str):
    inspect_untrusted_text(title)
    inspect_untrusted_text(content)
    require_minimized_text(title)
    require_minimized_text(content)
    settings = get_settings()
    tokenizer, window = await asyncio.to_thread(
        vectors.embeddings.tokenizer_and_window,
    )
    passages = chunks(
        content, tokenizer=tokenizer, context_window=window,
        size=settings.rag_chunk_size, overlap=settings.rag_chunk_overlap,
    )
    doc = await repo.create_pending(actor_id, title, content, passages)
    # Pending state is never visible to the retriever.
    for index, passage in enumerate(passages):
        await vectors.upsert(PLATFORM_KB_SCOPE, str(doc["_id"]),
                             f"c{index:03d}", passage)
    updated = await repo.activate(doc["_id"])
    if updated.matched_count != 1:
        raise RuntimeError("Knowledge document could not be activated")
    return doc
