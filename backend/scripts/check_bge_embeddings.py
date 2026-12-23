"""Local BGE smoke test: CPU-only, no LLM inference, no tenant data.

Run from backend: python scripts/check_bge_embeddings.py
Outputs an actual vector dimension, normalization and a simple retrieval check.
"""
import math
import sys
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.inference.model_registry import model_registry
from app.inference.providers.embedding_provider import BGEEmbeddingProvider


def verify_vectors(provider: BGEEmbeddingProvider) -> dict:
    documents = [
        "Python backend developer using FastAPI and MongoDB.",
        "Graphic designer creating user interfaces and brand assets.",
    ]
    query = "Find a Python backend engineering role"
    started = perf_counter()
    vectors = provider.encode(documents, is_query=False)
    query_vector = provider.encode([query], is_query=True)[0]
    expected = model_registry()["bge"].dimensions
    assert len(vectors) == len(documents)
    assert all(len(vec) == expected for vec in vectors)
    assert len(query_vector) == expected

    def norm(vec):
        return math.sqrt(sum(value * value for value in vec))

    norms = [norm(vec) for vec in [*vectors, query_vector]]
    assert all(math.isfinite(n) and abs(n - 1.0) < 0.01 for n in norms), (
        f"Vectors must be finite and L2-normalized: {norms}"
    )
    # BGE's normalized embeddings permit cosine similarity as dot product.
    scores = [sum(a * b for a, b in zip(query_vector, doc)) for doc in vectors]
    assert all(math.isfinite(s) for s in scores)
    assert scores[0] > scores[1], (
        "Illustrative Python query did not rank the Python passage first"
    )
    return {
        "dimensions": expected,
        "vectors_checked": len(vectors) + 1,
        "normalized": True,
        "python_score": round(scores[0], 4),
        "design_score": round(scores[1], 4),
        "elapsed_seconds": round(perf_counter() - started, 3),
    }


def main() -> None:
    # A laptop may have limited free RAM after working with Ollama.
    # The check is conservative, and it avoids importing Torch before checking.
    import psutil
    available = psutil.virtual_memory().available / (1024 ** 3)
    print(f"Available RAM: {available:.2f} GiB", flush=True)
    if available < 2:
        raise SystemExit(
            "BGE test skipped: less than 2 GiB RAM available. "
            "Close memory-intensive applications and try again."
        )

    from app.core.config import get_settings
    from app.inference.model_loader import ModelLoader

    settings = get_settings()
    if settings.inference_device != "cpu":
        raise SystemExit("Set INFERENCE_DEVICE=cpu for the laptop BGE test")
    print("Loading BAAI/bge-small-en-v1.5 on CPU (no Ollama model loaded)...", flush=True)
    provider = BGEEmbeddingProvider(ModelLoader(settings))
    try:
        result = verify_vectors(provider)
    except (OSError, RuntimeError) as exc:
        raise SystemExit(
            f"BGE load or inference failed: {exc}. "
            "Run: python scripts/download_models.py --models bge"
        ) from exc
    print("BGE embeddings PASS", flush=True)
    for name, value in result.items():
        print(f"  {name}: {value}", flush=True)


if __name__ == "__main__":
    main()
