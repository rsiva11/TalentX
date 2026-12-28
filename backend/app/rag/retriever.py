"""Search Chroma, then re-check Mongo source and passage identity."""
from bson import ObjectId
from app.rag.ingestion import PLATFORM_KB_SCOPE

async def retrieve_knowledge(repo, vectors, question: str, *, limit: int = 5):
    hits = await vectors.query(PLATFORM_KB_SCOPE, question, limit=limit)
    valid = [hit for hit in hits
             if ObjectId.is_valid(hit.get("source_id", ""))
             and isinstance(hit.get("chunk_id"), str)
             and hit["chunk_id"].startswith("c")]
    ids = list({ObjectId(hit["source_id"]) for hit in valid})
    ready = {str(d["_id"]): d for d in await repo.ready_many(ids)}
    evidence = []
    seen = set()
    for hit in valid:
        doc = ready.get(hit["source_id"])
        if doc is None:
            continue
        chunk_id = hit["chunk_id"]
        try:
            index = int(chunk_id[1:])
        except ValueError:
            continue
        passages = doc.get("passages") or []
        if not (0 <= index < len(passages)) or hit.get("text") != passages[index]:
            continue
        key = (hit["source_id"], index)
        if key in seen:
            continue
        seen.add(key)
        evidence.append({
            "document_id": str(doc["_id"]), "title": doc["title"],
            "text": passages[index],
        })
    return evidence
