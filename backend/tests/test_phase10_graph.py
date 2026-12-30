"""Deterministic graph does not expose content or invoke the MCP tool twice."""
import unittest
from unittest.mock import AsyncMock

from app.orchestration.workflows.recruitment_email_graph import build_delivery_graph


class DeliveryGraphTests(unittest.IsolatedAsyncioTestCase):
    async def test_only_identifiers_and_lease_reach_the_allowlisted_tool(self):
        caller = AsyncMock(return_value="accepted")
        result = await build_delivery_graph("tenant", "email", "lease", caller=caller).ainvoke({})
        self.assertEqual(result, {"outcome": "accepted"})
        caller.assert_awaited_once_with("submit_approved_recruitment_email",
            {"tenant_id": "tenant", "email_id": "email", "lease": "lease"})
