"""Focused offline tests: chunking, stale vectors, abstention and authorization."""
import unittest
from unittest.mock import AsyncMock, MagicMock, patch
from bson import ObjectId

from app.agents.knowledge_assistant.agent import KnowledgeAssistantAgent
from app.rag.chunking import chunks
from app.rag.retriever import retrieve_knowledge
from app.services.knowledge_service import KnowledgeService

class KnowledgeTests(unittest.IsolatedAsyncioTestCase):
    def test_bounded_chunks(self):
        passages = chunks("knowledge " * 180)
        self.assertGreater(len(passages), 1)
        self.assertTrue(all(len(part) <= 1000 for part in passages))

    async def test_no_evidence_abstains_without_model_call(self):
        gateway = MagicMock()
        gateway.generate_json = AsyncMock()
        result = await KnowledgeAssistantAgent(gateway).answer("What is TalentX?", [])
        self.assertFalse(result.supported)
        gateway.generate_json.assert_not_awaited()

    async def test_retriever_checks_live_mongo_passage(self):
        doc_id = ObjectId()
        repo, vector = MagicMock(), MagicMock()
        vector.query = AsyncMock(return_value=[{
            "source_id": str(doc_id), "chunk_id": "c000", "text": "Tampered vector text",
        }])
        repo.ready_many = AsyncMock(return_value=[{
            "_id": doc_id, "title": "Trusted", "passages": ["Canonical text"],
        }])
        result = await retrieve_knowledge(repo, vector, "question")
        self.assertEqual(result, [])

    async def test_authorization_before_retrieval(self):
        svc = KnowledgeService.__new__(KnowledgeService)
        svc.db, svc.repo = MagicMock(), MagicMock()
        with (
            patch("app.services.knowledge_service.require_platform_admin",
                  new_callable=AsyncMock, side_effect=PermissionError),
            patch("app.services.knowledge_service.get_vector_store") as vectors,
        ):
            with self.assertRaises(PermissionError):
                await svc.ask("unauthorized", MagicMock(question="test question"))
            vectors.assert_not_called()
