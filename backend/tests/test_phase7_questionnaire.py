"""Minimal offline validation tests for AI-generated MCQs."""
import unittest
from unittest.mock import AsyncMock
from pydantic import ValidationError
from app.agents.questionnaire_preparation.agent import QuestionnairePreparationAgent
from app.agents.questionnaire_preparation.schemas import GeneratedMCQ, GeneratedQuestionSet
from app.inference.contracts import InvalidModelOutput

def mcq():
    return GeneratedMCQ(
        prompt="Which HTTP method is idempotent by definition?",
        options=["POST", "PUT", "CONNECT", "PATCH"], correct_index=1,
        explanation="PUT is defined to have idempotent method semantics.",
    )

class QuestionnaireTests(unittest.IsolatedAsyncioTestCase):
    def test_duplicate_options_rejected(self):
        with self.assertRaises(ValidationError):
            GeneratedMCQ(prompt="Which answer is correct for this item?",
                         options=["same", "same", "other", "fourth"],
                         correct_index=0, explanation="This choice is duplicated.")

    async def test_expected_count(self):
        gateway = AsyncMock()
        gateway.generate_json.return_value = (GeneratedQuestionSet(questions=[mcq()]), None)
        job = {"title": "API Engineer", "description": "Design HTTP APIs",
               "required_skills": ["HTTP"]}
        result = await QuestionnairePreparationAgent(gateway).generate(
            job, count=1, difficulty="intermediate")
        self.assertEqual(result.questions[0].correct_index, 1)

    async def test_wrong_count_rejected(self):
        gateway = AsyncMock()
        gateway.generate_json.return_value = (GeneratedQuestionSet(questions=[mcq()]), None)
        with self.assertRaises(InvalidModelOutput):
            await QuestionnairePreparationAgent(gateway).generate(
                {"title": "Engineer", "description": "APIs", "required_skills": ["HTTP"]},
                count=2, difficulty="beginner")

class ReviewGateTests(unittest.IsolatedAsyncioTestCase):
    async def test_generated_draft_cannot_publish_without_recruiter_review(self):
        from bson import ObjectId
        from unittest.mock import MagicMock
        from app.services.assessment_service import AssessmentService
        from app.core.exceptions import ConflictException

        service = AssessmentService.__new__(AssessmentService)
        service._recruiter = AsyncMock(return_value=MagicMock())
        service.repo = MagicMock()
        service.repo.get = AsyncMock(return_value={
            "ai_generated": True, "answer_key_reviewed": False, "status": "draft",
        })
        service.repo.transition = AsyncMock()
        with self.assertRaises(ConflictException):
            await service.publish("token", ObjectId(), ObjectId())
        service.repo.transition.assert_not_awaited()
