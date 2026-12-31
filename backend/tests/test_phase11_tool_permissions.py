"""Offline permission checks; no real SMTP, Redis or MongoDB calls."""
import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from pydantic import SecretStr

from app.guardrails.tools.tool_permission_guard import ToolOrigin, require_tool_permission
from app.mcp.client import call_email_tool
from app.mcp.security.tool_guard import PERMIT_ENV, issue_permit, consume_permit
from app.mcp.servers.email_server import submit_approved_offer_letter

ARGS = {"tenant_id": "1"*24, "email_id": "2"*24, "lease": "a"*32}
TOOL = "submit_approved_offer_letter"
SETTINGS = SimpleNamespace(mcp_enabled=True, mcp_email_enabled=True,
    mcp_tool_timeout_seconds=30, jwt_secret_key=SecretStr("synthetic-key-"*4))


class PermissionTests(unittest.IsolatedAsyncioTestCase):
    def test_role_matrix_and_exact_single_use_permit(self):
        for origin in (None, "outbox_worker", ToolOrigin.ACCOUNT_SERVICE,
                       ToolOrigin.INTERVIEW_SERVICE, ToolOrigin.HUMAN_QUERY):
            with self.assertRaises(PermissionError):
                require_tool_permission(origin, TOOL)
        permit = issue_permit(SETTINGS, ToolOrigin.OUTBOX_WORKER, TOOL, ARGS, 30)
        with patch.dict(os.environ, {PERMIT_ENV: permit}):
            with self.assertRaises(PermissionError):
                consume_permit(SETTINGS, TOOL, {**ARGS, "email_id": "3"*24})
            with self.assertRaises(PermissionError):
                consume_permit(SETTINGS, TOOL, ARGS)
        with patch.dict(os.environ, {PERMIT_ENV: permit}):
            consume_permit(SETTINGS, TOOL, ARGS)
            with self.assertRaises(PermissionError):
                consume_permit(SETTINGS, TOOL, ARGS)

    async def test_untrusted_origin_cannot_start_transport(self):
        with patch("app.mcp.client.get_settings", return_value=SETTINGS), \
             patch("app.mcp.client.stdio_client") as transport:
            with self.assertRaises(PermissionError):
                await call_email_tool(TOOL, ARGS)
            transport.assert_not_called()

    async def test_server_denies_missing_permit_before_database(self):
        with patch.dict(os.environ, {}, clear=True), \
             patch("app.mcp.servers.email_server.get_settings", return_value=SETTINGS), \
             patch("app.mcp.servers.email_server.submit_approved", new_callable=AsyncMock) as submit:
            with self.assertRaises(PermissionError):
                await submit_approved_offer_letter(**ARGS)
            submit.assert_not_awaited()
            permit = issue_permit(SETTINGS, ToolOrigin.OUTBOX_WORKER, TOOL, ARGS, 30)
            with patch.dict(os.environ, {PERMIT_ENV: permit}):
                await submit_approved_offer_letter(**ARGS)
            submit.assert_awaited_once_with(ARGS["tenant_id"], ARGS["email_id"],
                                           ARGS["lease"], expected_kind="offer_letter")
