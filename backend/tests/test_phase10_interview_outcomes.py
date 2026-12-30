"""Do not treat ambiguous invitation submission as a confirmed failure."""
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from app.core.exceptions import ServiceUnavailableException
from app.services.email_service import EmailSubmissionUnknown, send_interview_invitation


class InvitationOutcomeTests(unittest.IsolatedAsyncioTestCase):
    @patch("app.services.email_service.get_settings",
           return_value=SimpleNamespace(mcp_enabled=True, mcp_email_enabled=True))
    @patch("app.services.email_service.call_email_tool", new_callable=AsyncMock)
    async def test_submission_outcomes(self, call, settings):
        args = {"email": "candidate@example.com", "organization_name": "Test",
                "job_title": "Developer", "scheduled_at": "2027-01-01T09:00:00+00:00",
                "meeting_url": "https://example.com", "expires_at": "2027-01-01T10:00:00+00:00"}
        call.return_value = "sent"
        await send_interview_invitation(**args)
        call.return_value = "failed"
        with self.assertRaises(ServiceUnavailableException) as error:
            await send_interview_invitation(**args)
        self.assertNotIsInstance(error.exception, EmailSubmissionUnknown)
        call.return_value = "unknown"
        with self.assertRaises(EmailSubmissionUnknown):
            await send_interview_invitation(**args)
        call.side_effect = TimeoutError()
        with self.assertRaises(EmailSubmissionUnknown):
            await send_interview_invitation(**args)
