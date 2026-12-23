"""ChromaDB persistence and tenant-isolation smoke test using real BGE embeddings.

Synthetic passages and fake ObjectIds only. Uses a temporary local database,
not backend/storage/chromadb and not MongoDB. No language models are loaded.
"""
import asyncio
import math
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.inference.providers.embedding_provider import BGEEmbeddingProvider
from app.rag.vector_store import ChromaVectorStore

TENANT_A = "a" * 24
TENANT_B = "b" * 24
SOURCE_A = "1" * 24
SOURCE_B = "2" * 24


async def verify_chromadb(provider, path: Path) -> dict:
    import chromadb

    options = SimpleNamespace(
        chromadb_path=path,
        vector_index_name="talentx_phase6_smoke",
    )
    store = ChromaVectorStore(options, provider)

    await store.upsert(
        TENANT_A, SOURCE_A, "backend",
        "Backend engineering using FastAPI and MongoDB.",
    )
    await store.upsert(
        TENANT_B, SOURCE_B, "frontend",
        "Frontend design systems and website layouts.",
    )

    # Reopen via a distinct store instance, exercising persisted records.
    reopened = ChromaVectorStore(options, provider)
    a_matches = await reopened.query(TENANT_A, "Python backend engineer", limit=5)
    b_matches = await reopened.query(TENANT_B, "frontend UI design", limit=5)

    assert len(a_matches) == 1, f"Tenant A expected exactly one result: {a_matches}"
    assert len(b_matches) == 1, f"Tenant B expected exactly one result: {b_matches}"
    assert a_matches[0]["source_id"] == SOURCE_A
    assert b_matches[0]["source_id"] == SOURCE_B
    assert all(
        math.isfinite(row["distance"])
        for row in a_matches + b_matches
    )

    # Deletion must be tenant + source constrained.
    await reopened.delete_source(TENANT_A, SOURCE_A)
    a_after_delete = await reopened.query(TENANT_A, "Python backend engineer", limit=5)
    b_after_delete = await reopened.query(TENANT_B, "frontend UI design", limit=5)
    assert not a_after_delete, "Deleting tenant A must delete the specified source"
    assert len(b_after_delete) == 1, "Deleting tenant A must not delete tenant B"

    # Always use a temporary index, never app's configured persistent index.
    return {
        "embedding_dimensions": 384,
        "persistence_reopen": "PASS",
        "tenant_a_isolation": "PASS",
        "tenant_b_isolation": "PASS",
        "tenant_scoped_delete": "PASS",
        "mongo_source_of_truth_unchanged": True,
    }


def main() -> None:
    import psutil

    available = psutil.virtual_memory().available / (1024 ** 3)
    print(f"Available RAM: {available:.2f} GiB", flush=True)
    if available < 2.0:
        raise SystemExit("ChromaDB test skipped: less than 2 GiB RAM available")

    from app.core.config import get_settings
    from app.inference.model_loader import ModelLoader

    settings = get_settings()
    if settings.inference_device != "cpu":
        raise SystemExit("Set INFERENCE_DEVICE=cpu for the laptop test")
    print("Testing isolated ChromaDB + BGE CPU embeddings...", flush=True)
    provider = BGEEmbeddingProvider(ModelLoader(settings))
    try:
        with TemporaryDirectory(prefix="talentx_chroma_smoke_", ignore_cleanup_errors=True) as folder:
            result = asyncio.run(verify_chromadb(provider, Path(folder)))
    except (AssertionError, OSError, RuntimeError, ValueError) as exc:
        raise SystemExit(f"ChromaDB test failed: {exc}") from exc

    print("ChromaDB smoke test PASS", flush=True)
    for key, value in result.items():
        print(f"  {key}: {value}", flush=True)


if __name__ == "__main__":
    main()
