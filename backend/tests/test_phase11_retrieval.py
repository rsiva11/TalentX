"""Focused offline checks of scope, canonical evidence and abstention."""
import unittest
from unittest.mock import AsyncMock, Mock, patch

from bson import ObjectId

from app.guardrails.retrieval.retrieval_scope_guard import filter_vector_results
from app.rag.ingestion import PLATFORM_KB_SCOPE
from app.rag.pipeline import answer_knowledge
from app.rag.retriever import retrieve_knowledge


class RetrievalTests(unittest.IsolatedAsyncioTestCase):
    def test_vector_metadata_is_filtered(self):
        scope = "1" * 24
        meta = {"tenant_id": scope, "source_id": "2" * 24, "chunk_id": "c000"}
        result = {"documents": [["safe", "foreign", "bad", "duplicate"]],
                  "metadatas": [[meta, {**meta, "tenant_id": "3" * 24},
                                 {**meta, "chunk_id": "c001"}, meta]],
                  "distances": [[0.2, 0.1, float("nan"), 0.3]]}
        self.assertEqual([row["text"] for row in filter_vector_results(result, scope, 5)], ["safe"])
        self.assertEqual(filter_vector_results({**result, "distances": [[0.1]]}, scope, 5), [])

    async def test_scope_and_canonical_evidence(self):
        oid = ObjectId()
        repo, vectors = Mock(), Mock()
        hit = {"source_id": str(oid), "chunk_id": "c000", "text": "a" * 1400}
        vectors.query = AsyncMock(return_value=[hit, hit])
        doc = {"_id": oid, "kind": "platform_kb", "status": "ready",
               "title": "Policy", "passages": [hit["text"]]}
        repo.ready_many = AsyncMock(return_value=[doc])
        result = await retrieve_knowledge(repo, vectors, "question")
        vectors.query.assert_awaited_once_with(PLATFORM_KB_SCOPE, "question", limit=5)
        self.assertEqual(len(result), 1)
        self.assertEqual(len(result[0]["text"]), 1200)
        for changed in ({"status": "deleted"}, {"kind": "candidate"},
                        {"passages": ["tampered"]}):
            repo.ready_many.return_value = [{**doc, **changed}]
            self.assertEqual(await retrieve_knowledge(repo, vectors, "question"), [])

    async def test_invalid_query_stops_before_vector_search(self):
        repo, vectors = Mock(), Mock()
        vectors.query = AsyncMock()
        for question, limit in ((" ", 5), ("question", 6), ("question", True)):
            with self.assertRaises(ValueError):
                await retrieve_knowledge(repo, vectors, question, limit=limit)
        vectors.query.assert_not_awaited()

    async def test_no_verified_evidence_abstains(self):
        repo, vectors = Mock(), Mock()
        vectors.query = AsyncMock(return_value=[])
        with patch("app.rag.pipeline.local_inference") as gateway:
            gateway.return_value.generate_json = AsyncMock()
            result = await answer_knowledge(repo, vectors, "question")
            self.assertFalse(result.grounded)
            self.assertEqual(result.citations, [])
            gateway.return_value.generate_json.assert_not_awaited()
