"""Deterministic graph does not expose content or invoke the MCP tool twice."""
import unittest
from unittest.mock import AsyncMock

from app.orchestration.workflows.recruitment_email_graph import build_delivery_graph


class DeliveryGraphTests(unittest.IsolatedAsyncioTestCase):
    async def test_only_identifiers_and_lease_reach_the_allowlisted_tool(self):
        for kind, tool in (("assessment_invitation", "submit_assessment_invitation"),
                           ("application_status", "submit_application_status"),
                           ("offer_letter", "submit_approved_offer_letter"),
                           ("interview_reminder", "submit_interview_reminder")):
            caller = AsyncMock(return_value="accepted")
            result = await build_delivery_graph("tenant", "email", "lease", kind=kind, caller=caller).ainvoke({})
            self.assertEqual(result, {"outcome": "accepted"})
            caller.assert_awaited_once_with(tool,
                {"tenant_id": "tenant", "email_id": "email", "lease": "lease"})

    def test_no_arbitrary_tool_names(self):
        with self.assertRaises(KeyError):
            build_delivery_graph("tenant", "email", "lease", kind="send_password_reset")
