"""Offline MCP boundary checks; no SMTP or database access."""
import json
import unittest
from unittest.mock import AsyncMock, patch
from types import SimpleNamespace

from app.guardrails.tools.tool_argument_guard import validate_arguments
from app.guardrails.tools.tool_result_guard import validate_result
from app.mcp.client import call_email_tool
from app.mcp.servers.email_server import submit_approved_offer_letter

ARGS = {"tenant_id": "1" * 24, "email_id": "2" * 24, "lease": "a" * 32}
SETTINGS = SimpleNamespace(mcp_enabled=True, mcp_email_enabled=True,
                           mcp_tool_timeout_seconds=30)


class MCPGuardrailTests(unittest.IsolatedAsyncioTestCase):
    def test_exact_contract(self):
        self.assertEqual(validate_arguments("submit_approved_offer_letter", ARGS), ARGS)
        for args in ({**ARGS, "recipient": "a@example.com"}, {**ARGS, "lease": "x" * 32},
                     {"tenant_id": "1" * 24}):
            with self.assertRaises(ValueError):
                validate_arguments("submit_approved_offer_letter", args)
        with self.assertRaises(ValueError):
            validate_arguments("send_password_reset",
                {"email": "a@example.com\nBcc: b@example.com", "token": "a"*43,
                 "expires_minutes": 30})

    async def test_client_blocks_before_transport(self):
        with patch("app.mcp.client.get_settings", return_value=SETTINGS), \
             patch("app.mcp.client.stdio_client") as transport:
            with self.assertRaises(ValueError):
                await call_email_tool("submit_approved_offer_letter", {**ARGS, "body": "injected"})
            transport.assert_not_called()

    async def test_server_blocks_before_submission(self):
        with patch("app.mcp.servers.email_server.get_settings", return_value=SETTINGS), \
             patch("app.mcp.servers.email_server.submit_approved", new_callable=AsyncMock) as submit:
            with self.assertRaises(ValueError):
                await submit_approved_offer_letter("bad", ARGS["email_id"], ARGS["lease"])
            submit.assert_not_awaited()

    def test_result_rejects_unexpected_content(self):
        with self.assertRaises(RuntimeError):
            validate_result("submit_approved_offer_letter", "sent", ARGS)
        self.assertEqual(validate_result("submit_approved_offer_letter", "unknown", ARGS), "unknown")
        with self.assertRaises(RuntimeError):
            validate_result("recruitment_email_status", json.dumps({"recipient": "a@example.com"}), ARGS)
