"""Index immutable derived chunks; Mongo controls their visibility."""
from app.rag.chunking import chunks

PLATFORM_KB_SCOPE = "000000000000000000000080"

async def ingest_knowledge(repo, vectors, actor_id, title: str, content: str):
    passages = chunks(content)
    doc = await repo.create_pending(actor_id, title, content, passages)
    # Pending state is never visible to the retriever.
    for index, passage in enumerate(passages):
        await vectors.upsert(PLATFORM_KB_SCOPE, str(doc["_id"]),
                             f"c{index:03d}", passage)
    updated = await repo.activate(doc["_id"])
    if updated.matched_count != 1:
        raise RuntimeError("Knowledge document could not be activated")
    return doc
