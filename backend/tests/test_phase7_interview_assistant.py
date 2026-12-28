"""Focused offline tests for turn progression, transcript privacy and race safety."""
import unittest
from unittest.mock import AsyncMock
from bson import ObjectId
from app.agents.interview_assistant.agent import InterviewAssistantAgent
from app.agents.interview_assistant.schemas import MockInterviewQuestions
from app.core.exceptions import ConflictException
from app.services.mock_interview_service import MockInterviewService

class InterviewAssistantTests(unittest.IsolatedAsyncioTestCase):
    async def test_question_count_rejected(self):
        gateway = AsyncMock()
        gateway.generate_json.return_value = (
            MockInterviewQuestions(questions=[
                "Explain how you would design an API endpoint.",
                "Describe one debugging technique you commonly use.",
            ]), None)
        with self.assertRaises(Exception):
            await InterviewAssistantAgent(gateway).prepare(
                {"title": "Engineer", "description": "APIs", "required_skills": ["HTTP"]}, 3)

    async def test_turn_uses_authenticated_candidate_and_cas(self):
        owner, session = ObjectId(), ObjectId()
        service = MockInterviewService.__new__(MockInterviewService)
        service.auth, service.sessions = AsyncMock(), AsyncMock()
        service.auth._candidate.return_value = owner
        service.sessions.get.return_value = {
            "status": "active", "current_index": 0,
            "questions": ["What are REST APIs?", "What is idempotency?"],
        }
        service.sessions.advance.return_value = {
            "_id": session, "job_id": ObjectId(), "job_title": "API engineer",
            "status": "active", "current_index": 1,
            "questions": ["What are REST APIs?", "What is idempotency?"],
            "turns": [{"number": 0, "question": "What are REST APIs?",
                       "answer": "They are HTTP services."}],
        }
        view = await service.answer("token", session, "  They are HTTP services.  ")
        service.sessions.get.assert_awaited_once_with(owner, session)
        service.sessions.advance.assert_awaited_once_with(
            owner, session, 0, "They are HTTP services.", "What are REST APIs?", 2)
        self.assertEqual(view.current_question, 1)

    async def test_stale_turn_rejected(self):
        owner, session = ObjectId(), ObjectId()
        service = MockInterviewService.__new__(MockInterviewService)
        service.auth, service.sessions = AsyncMock(), AsyncMock()
        service.auth._candidate.return_value = owner
        service.sessions.get.return_value = {
            "status": "active", "current_index": 0,
            "questions": ["Question A", "Question B"],
        }
        service.sessions.advance.return_value = None
        with self.assertRaises(ConflictException):
            await service.answer("token", session, "A response")
