"""Tenant-filtered local Chroma retrieval; MongoDB is the source of truth.

Only store searchable derived passages from MongoDB; never use Chroma as the
authoritative store for profiles, applications, interviews or decisions.
"""
import asyncio
import re

from app.inference.model_registry import model_registry

OID = re.compile(r"^[a-f0-9]{24}$")


def _oid(value: str) -> str:
    if not OID.fullmatch(value):
        raise ValueError("A valid MongoDB ObjectId is required")
    return value


class ChromaVectorStore:
    def __init__(self, settings, embeddings, *, client=None):
        self.settings = settings
        self.embeddings = embeddings
        self._client = client
        self._collection = None

    def _get_collection(self):
        if self._collection is None:
            if self._client is None:
                try:
                    import chromadb
                except ImportError as exc:
                    raise RuntimeError("Install requirements-inference.txt for ChromaDB") from exc
                path = self.settings.chromadb_path.resolve()
                path.mkdir(parents=True, exist_ok=True)
                self._client = chromadb.PersistentClient(path=str(path))
            # Embeddings are passed explicitly, so Chroma never uses a default
            # embedding model or calls an external embedding provider.
            self._collection = self._client.get_or_create_collection(
                name=self.settings.vector_index_name,
                metadata={"hnsw:space": "cosine", "embedding_model": model_registry()["bge"].model_id},
            )
            if (self._collection.metadata or {}).get("embedding_model") != model_registry()["bge"].model_id:
                raise ValueError("Existing vector index uses an incompatible embedding model")
        return self._collection

    async def upsert(self, tenant_id: str, source_id: str, chunk_id: str, text: str) -> None:
        tenant_id, source_id = _oid(tenant_id), _oid(source_id)
        if not chunk_id or len(chunk_id) > 100 or not re.fullmatch(r"[A-Za-z0-9_-]+", chunk_id):
            raise ValueError("Invalid chunk identifier")
        if not text.strip() or len(text) > 16000:
            raise ValueError("Invalid vector passage")
        vector = (await asyncio.to_thread(self.embeddings.encode, [text]))[0]
        await asyncio.to_thread(
            self._get_collection().upsert,
            ids=[f"{tenant_id}:{source_id}:{chunk_id}"],
            embeddings=[vector], documents=[text],
            metadatas=[{"tenant_id": tenant_id, "source_id": source_id, "chunk_id": chunk_id}],
        )

    async def query(self, tenant_id: str, text: str, limit: int = 5) -> list[dict]:
        tenant_id = _oid(tenant_id)
        if not 1 <= limit <= 20 or not text.strip() or len(text) > 4000:
            raise ValueError("Invalid vector search request")
        vector = (await asyncio.to_thread(
            lambda: self.embeddings.encode([text], is_query=True)
        ))[0]
        results = await asyncio.to_thread(
            self._get_collection().query,
            query_embeddings=[vector], n_results=limit,
            where={"tenant_id": tenant_id},
            include=["documents", "metadatas", "distances"],
        )
        items = []
        for doc, meta, distance in zip(
            results["documents"][0], results["metadatas"][0], results["distances"][0],
        ):
            # In addition to Chroma's where-filter, verify tenant metadata.
            if meta["tenant_id"] == tenant_id:
                items.append({
                    "source_id": meta["source_id"], "chunk_id": meta["chunk_id"],
                    "text": doc, "distance": float(distance),
                })
        return items

    async def delete_source(self, tenant_id: str, source_id: str) -> None:
        tenant_id, source_id = _oid(tenant_id), _oid(source_id)
        await asyncio.to_thread(
            self._get_collection().delete,
            where={"$and": [{"tenant_id": tenant_id}, {"source_id": source_id}]},
        )
