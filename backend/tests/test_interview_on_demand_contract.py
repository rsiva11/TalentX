"""Contracts for self-paced interview invitations (24 hours, no scheduled slot)."""
import inspect
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

from bson import ObjectId

from app.schemas.interview_schema import InterviewScheduleRequest, InterviewResponse
from app.services.interview_service import InterviewService
from app.services.recruitment_email_policy import snapshot
from app.schemas.recruitment_email_schema import EmailKind


class OnDemandInterviewTests(unittest.IsolatedAsyncioTestCase):
    def test_request_requires_no_scheduled_at(self):
        body = InterviewScheduleRequest(
            application_id="507f1f77bcf86cd799439011",
            meeting_url="https://example.com/interview",
        )
        self.assertFalse(hasattr(body, "scheduled_at"))
        self.assertNotIn("scheduled_at", InterviewScheduleRequest.model_fields)
        self.assertNotIn("scheduled_at", InterviewResponse.model_fields)

    def test_invitation_response_without_scheduled_time(self):
        now = datetime.now(timezone.utc)
        identifier = ObjectId()
        response = InterviewService.view({
            "_id": identifier, "tenant_id": identifier,
            "application_id": identifier, "job_id": identifier,
            "candidate_id": identifier, "scheduled_by": identifier,
            "sent_at": now, "expires_at": now + timedelta(hours=24),
            "status": "invited", "meeting_url": "https://example.com/interview",
            "instructions": "",
        })
        self.assertEqual(response.status, "invited")
        self.assertNotIn("scheduled_at", response.model_dump())

    def test_invitation_email_window_is_defined(self):
        from app.services.interview_service import WINDOW
        self.assertEqual(WINDOW, timedelta(hours=24))

    def test_attendance_does_not_wait_for_scheduled_start(self):
        source = inspect.getsource(InterviewService.check_in)
        self.assertNotIn('doc["scheduled_at"]', source)
        self.assertIn('doc["expires_at"]', source)

    async def test_reminder_uses_available_window(self):
        tenant = "tenant"
        candidate = "candidate"
        application = "application"
        interview = "interview"
        now = datetime.now(timezone.utc)
        repo = SimpleNamespace(
            resource=AsyncMock(side_effect=[
                {"candidate_id": candidate, "job_title": "Engineer", "job_id": "job"},
                {"application_id": application, "candidate_id": candidate,
                 "status": "invited", "sent_at": now - timedelta(minutes=5),
                 "expires_at": now + timedelta(hours=23, minutes=55)},
            ]),
            organization=AsyncMock(return_value={"name": "Example Inc"}),
            user=AsyncMock(return_value={"email": "test@example.com", "account_type": "candidate",
                                         "is_active": True, "email_verified": True}),
        )
        settings = SimpleNamespace(email_public_base_url="https://example.com")
        result = await snapshot(repo, settings, tenant, application, EmailKind.INTERVIEW, interview)
        self.assertIn("Available from", result["body"])
        self.assertNotIn("Scheduled start", result["body"])
        self.assertIn("No scheduled time", result["body"])


if __name__ == "__main__":
    unittest.main()
