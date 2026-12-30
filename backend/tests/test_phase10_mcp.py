"""Real MCP stdio handshake and tool discovery; no email or provider calls."""
import sys
import unittest
from datetime import timedelta

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class MCPDiscoveryTests(unittest.IsolatedAsyncioTestCase):
    async def test_local_server_exposes_expected_tools(self):
        params = StdioServerParameters(command=sys.executable,
            args=["-m", "app.mcp.servers.email_server"])
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write, read_timeout_seconds=timedelta(seconds=15)) as session:
                await session.initialize()
                names = {tool.name for tool in (await session.list_tools()).tools}
                self.assertTrue({"send_candidate_verification_code", "send_interview_invitation",
                                 "submit_assessment_invitation", "submit_application_status",
                                 "submit_approved_offer_letter", "submit_interview_reminder",
                                 "recruitment_email_status", "recruitment_email_history"} <= names)
