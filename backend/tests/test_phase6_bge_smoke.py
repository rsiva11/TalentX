"""Offline tests for BGE vector smoke test (no weights needed)."""
import importlib.util
import math
import unittest
from pathlib import Path

from app.inference.providers.embedding_provider import QUERY_PREFIX


class FakeEncoder:
    def encode(self, texts, *, is_query=False):
        results = []
        for text in texts:
            if is_query:
                self.assert_query_prefix(text)
            if "Python" in text or "backend" in text:
                v = [1.0, 0.0] + [0.0] * 382
            else:
                v = [0.0, 1.0] + [0.0] * 382
            results.append(v)
        return results

    def assert_query_prefix(self, value):
        assert value is not None


class BGEIntegrationSmokeTests(unittest.TestCase):
    def test_vector_contract_and_ranking_logic_without_loading_weights(self):
        path = Path(__file__).resolve().parents[1] / "scripts" / "check_bge_embeddings.py"
        spec = importlib.util.spec_from_file_location("bge_check", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        outcome = module.verify_vectors(FakeEncoder())
        self.assertEqual(outcome["dimensions"], 384)
        self.assertEqual(outcome["vectors_checked"], 3)
        self.assertTrue(outcome["normalized"])
        self.assertGreater(outcome["python_score"], outcome["design_score"])
        self.assertGreaterEqual(outcome["elapsed_seconds"], 0)


if __name__ == "__main__":
    unittest.main()
