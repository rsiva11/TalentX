"""Embedding-token-based RAG chunking; never exceed the BGE context budget.

Use the exact tokenizer used by the local embedding provider. Chunk parameters
are TOKEN counts, not characters. The final chunk may be shorter than half
the context window when the source is short.
"""
from app.inference.model_registry import model_registry


def validate_chunk_settings(size: int, overlap: int, context_window: int) -> None:
    if not isinstance(context_window, int) or context_window < 4:
        raise ValueError("Invalid embedding context window")
    if not isinstance(size, int) or not 0.50 <= size / context_window <= 0.80:
        raise ValueError("RAG chunk size must be 50-80% of embedding context window")
    if not isinstance(overlap, int) or not 0.10 <= overlap / size <= 0.20:
        raise ValueError("RAG chunk overlap must be 10-20% of chunk size")


def chunks(
    text: str, *, tokenizer, size: int = 384, overlap: int = 64,
    context_window: int | None = None,
) -> list[str]:
    """Chunk raw text with tokenizer boundaries; 384/64 by default for BGE-512."""
    if context_window is None:
        context_window = model_registry()["bge"].max_input_tokens
    validate_chunk_settings(size, overlap, context_window)
    if not isinstance(text, str):
        raise ValueError("Knowledge content must be text")
    normalized = " ".join(text.split())
    if not normalized or len(normalized) > 6000:
        raise ValueError("Invalid knowledge content")
    token_ids = tokenizer.encode(normalized, add_special_tokens=False)
    if not token_ids:
        raise ValueError("Knowledge text contains no embedding tokens")
    result = []
    stride = size - overlap
    for start in range(0, len(token_ids), stride):
        passage = tokenizer.decode(
            token_ids[start:start + size], skip_special_tokens=True,
            clean_up_tokenization_spaces=False,
        ).strip()
        if passage:
            result.append(passage)
        if start + size >= len(token_ids):
            break
    return result
