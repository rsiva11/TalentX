"""Factory for the optional derived Chroma index (never a second system of record)."""
from app.core.config import get_settings
from app.rag.embeddings import embedding_provider
from app.rag.vector_store import ChromaVectorStore


def get_vector_store() -> ChromaVectorStore:
    return ChromaVectorStore(get_settings(), embedding_provider())
