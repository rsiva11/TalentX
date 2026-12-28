"""Controller response contracts must remain stable after API boundary refactoring."""
import unittest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId

from app.controllers.assessment_controller import AssessmentController
from app.controllers.ats_controller import ATSController
from app.controllers.resume_builder_controller import ResumeBuilderController
from app.controllers.support_controller import SupportController
from app.schemas.response import SuccessResponse


class ControllerResponseTests(unittest.IsolatedAsyncioTestCase):
    async def test_assessment_response_wrapped_exactly_once(self):
        service = MagicMock()
        payload = {"assessment": "draft"}
        service.create = AsyncMock(return_value=payload)
        result = await AssessmentController(service).create(
            "token", ObjectId(), MagicMock(),
        )
        self.assertIsInstance(result, SuccessResponse)
        self.assertEqual(result.data, payload)
        self.assertEqual(result.message, "Assessment draft created")

    async def test_ats_score_response_uses_controller_envelope(self):
        service = MagicMock()
        service.check = AsyncMock(return_value={"score": 75})
        result = await ATSController(service).check("token", ObjectId())
        self.assertIsInstance(result, SuccessResponse)
        self.assertEqual(result.data["score"], 75)

    async def test_resume_builder_distinguishes_creation_and_update(self):
        service = MagicMock()
        service.save = AsyncMock(return_value={"draft": True})
        controller = ResumeBuilderController(service)
        created = await controller.save("token", MagicMock())
        updated = await controller.save("token", MagicMock(), ObjectId())
        self.assertEqual(created.message, "Resume draft created")
        self.assertEqual(updated.message, "Resume draft saved")

    async def test_support_invite_response_is_controller_owned(self):
        service = MagicMock()
        service.invite = AsyncMock(return_value=None)
        result = await SupportController(service).invite(
            "token", "test@example.com", "Example",
        )
        self.assertIsInstance(result, SuccessResponse)
        self.assertEqual(result.message, "Supporter invitation sent")
