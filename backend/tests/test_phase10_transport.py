import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from pydantic import SecretStr

from app.mcp.smtp_transport import build_message, send_message


def settings():
    return SimpleNamespace(smtp_from_name="TalentX", smtp_from_email="sender@example.com",
                           smtp_username="sender@example.com", smtp_password=SecretStr("test"),
                           smtp_use_tls=True, smtp_host="smtp.example.com", smtp_port=587)


class TransportTests(unittest.IsolatedAsyncioTestCase):
    def test_rejects_header_injection_and_multiple_recipients(self):
        with self.assertRaises(ValueError):
            build_message(settings(), "one@example.com", "a\nb", "hello")
        with self.assertRaises(ValueError):
            build_message(settings(), "one@example.com,two@example.com", "a", "hello")

    @patch("app.mcp.smtp_transport.aiosmtplib.SMTP")
    async def test_acceptance_and_ambiguous_failure(self, factory):
        smtp = factory.return_value
        smtp.connect = AsyncMock()
        smtp.login = AsyncMock()
        smtp.send_message = AsyncMock(return_value=({}, "OK"))
        self.assertEqual(await send_message(settings(), "one@example.com", "hello", "body"), "accepted")
        self.assertTrue(factory.call_args.kwargs["validate_certs"])
        smtp.send_message.side_effect = TimeoutError()
        self.assertEqual(await send_message(settings(), "one@example.com", "hello", "body"), "unknown")
        smtp.connect.side_effect = TimeoutError()
        self.assertEqual(await send_message(settings(), "one@example.com", "hello", "body"), "retryable")
