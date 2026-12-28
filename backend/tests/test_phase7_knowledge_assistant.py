"""Focused offline tests: chunking, stale vectors, abstention and authorization."""
import unittest
from unittest.mock import AsyncMock, MagicMock, patch
from bson import ObjectId

from app.agents.knowledge_assistant.agent import KnowledgeAssistantAgent
from app.rag.chunking import chunks, validate_chunk_settings
from app.inference.model_registry import model_registry
from app.rag.retriever import retrieve_knowledge
from app.services.knowledge_service import KnowledgeService

class KnowledgeTests(unittest.IsolatedAsyncioTestCase):
    def test_bounded_chunks(self):
        class FakeTokenizer:
            def __init__(self):
                self.words = {}

            def encode(self, text, *, add_special_tokens=False):
                words = text.split()
                self.words = {i: word for i, word in enumerate(words)}
                return list(range(len(words)))

            def decode(self, ids, *, skip_special_tokens=True,
                       clean_up_tokenization_spaces=False):
                return " ".join(self.words[i] for i in ids)

        tokenizer = FakeTokenizer()
        passages = chunks(" ".join(f"word{i}" for i in range(1000)),
                          tokenizer=tokenizer)
        self.assertGreater(len(passages), 1)
        self.assertEqual(len(passages[0].split()), 384)
        self.assertEqual(passages[0].split()[-64:], passages[1].split()[:64])
        self.assertTrue(all(len(part.split()) <= 384 for part in passages))
        self.assertEqual(model_registry()["bge"].max_input_tokens, 512)

    def test_chunk_budget_limits(self):
        validate_chunk_settings(384, 64, 512)
        for size, overlap in [(250, 40), (420, 64), (384, 30),
                              (384, 90), (512, 64)]:
            with self.subTest(size=size, overlap=overlap):
                with self.assertRaises(ValueError):
                    validate_chunk_settings(size, overlap, 512)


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
