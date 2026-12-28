"""Offline tests for evidence grounding and candidate ownership."""
import unittest
from unittest.mock import AsyncMock

from bson import ObjectId
from app.agents.resume_processing import ResumeProcessingAgent, ResumeProfile
from app.inference.contracts import InvalidModelOutput


class ResumeProcessingTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.repo = AsyncMock()
        self.gateway = AsyncMock()
        self.owner, self.resume = ObjectId(), ObjectId()
        self.repo.get.return_value = {"extracted_text": "Python developer", "sha256": "hash"}
        self.repo.save_processing.return_value = True
        self.agent = ResumeProcessingAgent(self.repo, self.gateway)

    async def test_grounded_profile_saved(self):
        profile = ResumeProfile(skills=[{"quote": "Python"}])
        self.gateway.generate_json.return_value = (profile, None)
        self.assertEqual(await self.agent.run(self.owner, self.resume), profile)
        self.repo.get.assert_awaited_once_with(self.owner, self.resume)
        self.repo.save_processing.assert_awaited_once()

    async def test_hallucination_rejected(self):
        self.gateway.generate_json.return_value = (
            ResumeProfile(skills=[{"quote": "Java"}]), None
        )
        with self.assertRaises(InvalidModelOutput):
            await self.agent.run(self.owner, self.resume)
        self.repo.save_processing.assert_not_awaited()
