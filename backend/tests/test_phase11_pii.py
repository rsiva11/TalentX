"""Offline privacy regressions for candidate data and knowledge evidence."""
import unittest
from unittest.mock import AsyncMock, Mock

from bson import ObjectId

from app.agents.resume_processing.agent import ResumeProcessingAgent
from app.agents.resume_processing.schemas import ResumeProfile
from app.guardrails.output.pii_output_guard import require_minimized_output
from app.inference.contracts import InvalidModelOutput
from app.rag.retriever import retrieve_knowledge
from app.security.pii_protection import redact_text


class PIITests(unittest.IsolatedAsyncioTestCase):
    def test_redaction_preserves_skills(self):
        text = "தமிழ் Python C++ Jane Example jane@example.com +91 9876543210 ABCDE1234F"
        value = redact_text(text, known_names=("Jane Example",))
        self.assertIn("தமிழ் Python C++", value)
        for private in ("Jane Example", "jane@example.com", "9876543210", "ABCDE1234F"):
            self.assertNotIn(private, value)
        with self.assertRaises(InvalidModelOutput):
            require_minimized_output({"answer": "jane@example.com"})

    async def test_resume_minimization_and_local_evidence(self):
        repo, gateway, vectors = AsyncMock(), AsyncMock(), AsyncMock()
        repo.get.return_value = {"sha256": "hash",
            "extracted_text": "Jane Example\njane@example.com\nPython developer"}
        repo.save_processing.return_value = True
        repo.mark_indexed.return_value = True
        gateway.generate_json.return_value = (ResumeProfile(skills=[{"quote": "Python"}]), None)
        result = await ResumeProcessingAgent(repo, gateway, vectors).run(
            ObjectId(), ObjectId(), known_name="Jane Example")
        prompt = gateway.generate_json.await_args.args[0]
        self.assertNotIn("Jane Example", prompt)
        self.assertNotIn("jane@example.com", prompt)
        self.assertEqual(result.name.quote, "Jane Example")
        self.assertEqual(result.email.quote, "jane@example.com")
        self.assertEqual(vectors.upsert.await_args.args[-1], "Skills: Python")

    async def test_existing_knowledge_pii_is_excluded(self):
        oid = ObjectId()
        repo, vectors = Mock(), Mock()
        text = "Contact jane@example.com for details."
        vectors.query = AsyncMock(return_value=[{"source_id": str(oid),
            "chunk_id": "c000", "text": text}])
        repo.ready_many = AsyncMock(return_value=[{"_id": oid, "kind": "platform_kb",
            "status": "ready", "title": "Policy", "passages": [text]}])
        self.assertEqual(await retrieve_knowledge(repo, vectors, "question"), [])
