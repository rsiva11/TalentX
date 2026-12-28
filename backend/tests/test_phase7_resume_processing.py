"""Offline tests for candidate-owned resume processing, indexing and cleanup."""
import unittest
from unittest.mock import AsyncMock

from bson import ObjectId
from app.agents.resume_processing import ResumeProcessingAgent, ResumeProfile
from app.agents.resume_processing.agent import searchable_skills
from app.inference.contracts import InvalidModelOutput


class ResumeProcessingTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.repo = AsyncMock()
        self.gateway = AsyncMock()
        self.store = AsyncMock()
        self.owner, self.resume = ObjectId(), ObjectId()
        self.repo.get.return_value = {"extracted_text": "Python developer", "sha256": "hash"}
        self.repo.save_processing.return_value = True
        self.repo.mark_indexed.return_value = True
        self.agent = ResumeProcessingAgent(self.repo, self.gateway, self.store)

    async def test_grounded_profile_indexed_in_private_scope(self):
        profile = ResumeProfile(skills=[{"quote": "Python"}])
        self.gateway.generate_json.return_value = (profile, None)
        self.assertEqual(await self.agent.run(self.owner, self.resume), profile)
        self.repo.get.assert_awaited_once_with(self.owner, self.resume)
        self.repo.save_processing.assert_awaited_once()
        self.store.delete_source.assert_awaited_once_with(str(self.owner), str(self.resume))
        self.store.upsert.assert_awaited_once_with(str(self.owner), str(self.resume), "skills", "Skills: Python")
        self.repo.mark_indexed.assert_awaited_once()

    async def test_hallucination_rejected_before_writes(self):
        self.gateway.generate_json.return_value = (
            ResumeProfile(skills=[{"quote": "Java"}]), None
        )
        with self.assertRaises(InvalidModelOutput):
            await self.agent.run(self.owner, self.resume)
        self.repo.save_processing.assert_not_awaited()
        self.store.upsert.assert_not_awaited()

    async def test_no_skills_removes_stale_index(self):
        self.gateway.generate_json.return_value = (ResumeProfile(), None)
        await self.agent.run(self.owner, self.resume)
        self.store.delete_source.assert_awaited_once()
        self.store.upsert.assert_not_awaited()

    async def test_stale_record_cleans_up_vector(self):
        self.gateway.generate_json.return_value = (
            ResumeProfile(skills=[{"quote": "Python"}]), None
        )
        self.repo.mark_indexed.return_value = False
        with self.assertRaises(Exception):
            await self.agent.run(self.owner, self.resume)
        self.assertEqual(self.store.delete_source.await_count, 2)

    def test_contact_info_not_indexed(self):
        profile = ResumeProfile(skills=[
            {"quote": "Python"}, {"quote": "jane@example.com"},
            {"quote": "+91 9876543210"},
        ])
        self.assertEqual(searchable_skills(profile), "Skills: Python")
