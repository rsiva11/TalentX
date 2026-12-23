"""Embedding boundary that delegates to local BGE; no network inference calls."""
from app.inference.model_manager import get_model_manager
from app.inference.providers.embedding_provider import BGEEmbeddingProvider


def embedding_provider() -> BGEEmbeddingProvider:
    return BGEEmbeddingProvider(get_model_manager().loader)
