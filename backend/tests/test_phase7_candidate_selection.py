"""Focused offline scoring and authorization-boundary tests."""
import unittest
from unittest.mock import AsyncMock

from bson import ObjectId

from app.agents.candidate_selection.agent import CandidateSelectionAgent
from app.engines.matching_engine import score_match


class CandidateSelectionTests(unittest.IsolatedAsyncioTestCase):
    def test_direct_related_missing_skill_weights(self):
        result = score_match("job", "resume", ["Python", "Django", "Rust"],
                             ["Python"], 0.8)
        self.assertAlmostEqual(result.graph_score, (0.7 + 0.3) / 3, places=4)
        self.assertAlmostEqual(result.combined_score, 0.6 * 0.8 + 0.4 / 3, places=4)
        self.assertEqual(result.missing_skills, ["Rust"])
        self.assertTrue(result.advisory_only)

    async def test_private_scope_and_resume_id_filter(self):
        owner, resume, job = ObjectId(), ObjectId(), ObjectId()
        resumes, jobs, vectors = AsyncMock(), AsyncMock(), AsyncMock()
        resumes.get.return_value = {
            "processing": {"index_status": "indexed",
                           "profile": {"skills": [{"quote": "Python"}]}}
        }
        jobs.get_published.return_value = {"required_skills": ["Python"]}
        vectors.query.return_value = [
            {"source_id": str(ObjectId()), "chunk_id": "skills", "distance": 0.0},
            {"source_id": str(resume), "chunk_id": "skills", "distance": 0.2},
        ]
        result = await CandidateSelectionAgent(resumes, jobs, vectors).preview(
            owner, resume, job
        )
        vectors.query.assert_awaited_once_with(str(owner), "Python", limit=5)
        self.assertAlmostEqual(result.semantic_score, 0.8)

    async def test_unprocessed_resume_has_no_vector_lookup(self):
        owner, resume, job = ObjectId(), ObjectId(), ObjectId()
        resumes, jobs, vectors = AsyncMock(), AsyncMock(), AsyncMock()
        resumes.get.return_value = {"processing": {"index_status": "pending"}}
        with self.assertRaises(Exception):
            await CandidateSelectionAgent(resumes, jobs, vectors).preview(
                owner, resume, job
            )
        vectors.query.assert_not_awaited()
