"""Offline source-contract test for real ChromaDB smoke script."""
import ast
import unittest
from pathlib import Path


class ChromaSmokeTests(unittest.TestCase):
    def test_script_uses_temp_db_and_bge_not_production(self):
        source = (Path(__file__).resolve().parents[1] /
                  "scripts" / "check_chromadb.py").read_text(encoding="utf-8")
        ast.parse(source)
        self.assertIn("TemporaryDirectory(", source)
        self.assertIn("BGEEmbeddingProvider(ModelLoader(settings))", source)
        self.assertIn("ChromaVectorStore(options, provider)", source)
        self.assertIn("await reopened.delete_source(TENANT_A, SOURCE_A)", source)
        self.assertIn("assert len(b_after_delete) == 1", source)
        self.assertNotIn("get_vector_store()", source)


if __name__ == "__main__":
    unittest.main()
