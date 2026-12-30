"""Offline contracts: no real email delivery."""
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError

from app.schemas.email_schema import EmailApproval, EmailKind
from app.services.recruitment_email_service import delivery_key
from app.mcp.servers.recruitment_email_server import render, smtp_submit


def test_approval_contract_rejects_arbitrary_recipient():
    with pytest.raises(ValidationError):
        EmailApproval(kind="application_status", application_id="a" * 24,
                      approved=True, email="untrusted@example.com")


def test_event_key_is_tenant_and_revision_bound():
    key = delivery_key("tenant-a", "application_status", "app", None, "submitted")
    assert key == delivery_key("tenant-a", "application_status", "app", None, "submitted")
    assert key != delivery_key("tenant-b", "application_status", "app", None, "submitted")
    assert key != delivery_key("tenant-a", "application_status", "app", None, "rejected")


def test_offer_template_preserves_human_terms():
    output = render(EmailKind.OFFER, {"organization": "Example", "job": "Engineer",
                    "letter": "Human approved terms: salary $100.", "status": "shortlisted"})
    assert "Human approved terms: salary $100." in output


@pytest.mark.asyncio
async def test_smtp_ambiguous_submission_not_retried(monkeypatch):
    import app.mcp.servers.recruitment_email_server as server
    fake = SimpleNamespace(connect=AsyncMock(), login=AsyncMock(),
                           send_message=AsyncMock(side_effect=TimeoutError()), close=lambda: None)
    monkeypatch.setattr(server.aiosmtplib, "SMTP", lambda **kw: fake)
    config = SimpleNamespace(smtp_host="example.test", smtp_port=587,
                             smtp_username="user", smtp_password=SimpleNamespace(get_secret_value=lambda: "secret"))
    assert await smtp_submit(object(), config) == ("unknown", "SMTP_SUBMISSION_UNCERTAIN")


@pytest.mark.asyncio
async def test_smtp_connection_retry(monkeypatch):
    import app.mcp.servers.recruitment_email_server as server
    fake = SimpleNamespace(connect=AsyncMock(side_effect=OSError()),
                           login=AsyncMock(), send_message=AsyncMock(), close=lambda: None)
    monkeypatch.setattr(server.aiosmtplib, "SMTP", lambda **kw: fake)
    config = SimpleNamespace(smtp_host="example.test", smtp_port=587,
                             smtp_username="user", smtp_password=None)
    assert await smtp_submit(object(), config) == ("retry", "SMTP_CONNECTION")
    fake.send_message.assert_not_awaited()
