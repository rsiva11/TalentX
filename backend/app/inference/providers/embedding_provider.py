"""BGE-small-en-v1.5 normalized local embeddings; 384 dimensions."""
from app.inference.model_registry import model_registry

QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


class BGEEmbeddingProvider:
    def __init__(self, loader):
        self.loader = loader

    def tokenizer_and_window(self):
        """Load the same local BGE tokenizer used for passage embeddings."""
        model = self.loader.load("bge")
        configured = model_registry()["bge"].max_input_tokens
        effective = min(configured, int(model.max_seq_length))
        return model.tokenizer, effective

    def encode(self, texts: list[str], *, is_query: bool = False) -> list[list[float]]:
        if not texts or len(texts) > 128 or any(not t.strip() or len(t) > 16000 for t in texts):
            raise ValueError("Embedding input must contain 1-128 nonempty bounded passages")
        model = self.loader.load("bge")
        inputs = [QUERY_PREFIX + text if is_query else text for text in texts]
        vectors = model.encode(inputs, normalize_embeddings=True, convert_to_numpy=True)
        result = vectors.tolist()
        expected = model_registry()["bge"].dimensions
        if any(len(row) != expected for row in result):
            raise ValueError("Embedding dimensions do not match configured vector index")
        return result
